#include "serial_cmd.h"
#include <stdio.h>
#include <string.h>
#include "ascon_aead.h"
#include "ascon_perm.h"
#include "platform.h"

static uint8_t s_key[AEAD_KEY_BYTES];
static uint8_t s_npub[AEAD_NONCE_BYTES];
static uint8_t s_ad[SC_MAX_AD];
static uint8_t s_in[SC_MAX_MSG + AEAD_TAG_BYTES];
static uint8_t s_out[SC_MAX_MSG + AEAD_TAG_BYTES];
static char s_line[2 * (SC_MAX_MSG + AEAD_TAG_BYTES) + 64];

typedef struct {
    const char *s;      /* đầu trường trong dòng */
    size_t len;         /* số ký tự */
} field_t;

#define MAX_FIELDS 6
static int split(const char *line, field_t f[], int max)
{
    int n = 0;
    const char *p = line;
    while (*p) {
        while (*p == ' ') p++;
        if (!*p) break;
        if (n == max) return max + 1;
        f[n].s = p;
        while (*p && *p != ' ') p++;
        f[n].len = (size_t)(p - f[n].s);
        n++;
    }
    return n;
}

static int field_is(const field_t *f, const char *word)
{
    size_t n = strlen(word);
    return f->len == n && !memcmp(f->s, word, n);
}

static int field_layer(const field_t *f)
{
    char name[16];
    if (f->len >= sizeof name) return -1;
    memcpy(name, f->s, f->len);
    name[f->len] = 0;
    return layer_find(name);
}

static int hexval(char ch)
{
    if (ch >= '0' && ch <= '9') return ch - '0';
    if (ch >= 'a' && ch <= 'f') return ch - 'a' + 10;
    if (ch >= 'A' && ch <= 'F') return ch - 'A' + 10;
    return -1;
}

static int field_hex(const field_t *f, uint8_t *out, size_t max)
{
    size_t nb = f->len / 2;
    if (f->len == 1 && f->s[0] == '-') return 0;
    if (f->len % 2 || nb > max) return -1;
    for (size_t i = 0; i < nb; i++) {
        int hi = hexval(f->s[2 * i]);
        int lo = hexval(f->s[2 * i + 1]);
        if (hi < 0 || lo < 0) return -1;
        out[i] = (uint8_t)(hi << 4 | lo);
    }
    return (int)nb;
}

static char *put_hex(char *p, const uint8_t *b, size_t n)
{
    static const char H[] = "0123456789abcdef";
    if (!n) *p++ = '-';
    for (size_t i = 0; i < n; i++) {
        *p++ = H[b[i] >> 4];
        *p++ = H[b[i] & 15];
    }
    return p;
}

static void reply(const char *s)
{
    plat_print(s);
    plat_print("\n");
}

static void reply_err(const char *tag, const char *why)
{
    snprintf(s_line, sizeof s_line, "%s,ERR,%s", tag, why);
    reply(s_line);
}

static void cmd_ping(void)
{
    snprintf(s_line, sizeof s_line, "PONG,aead_app,%d,cpu_mhz=%lu", SC_VERSION, (unsigned long)plat_cpu_mhz());
    reply(s_line);
}

typedef struct {
    int layer; 
    size_t alen;       
    size_t inlen;    
} crypt_args_t;

static const char *parse_crypt_args(int enc, const field_t f[], int n, crypt_args_t *a)
{
    size_t max_in = SC_MAX_MSG;
    int al, ml;
    if (!enc) max_in += AEAD_TAG_BYTES;   /* C‖T */
    if (n != MAX_FIELDS)
        return "can 5 tham so: tang K N A du_lieu";
    a->layer = field_layer(&f[1]);
    if (a->layer < 0)
        return "tang phai la ascon hoac L_Ascon2";
    if (field_hex(&f[2], s_key, AEAD_KEY_BYTES) != AEAD_KEY_BYTES)
        return "K phai dung 16 byte hex";
    if (field_hex(&f[3], s_npub, AEAD_NONCE_BYTES) != AEAD_NONCE_BYTES)
        return "N phai dung 16 byte hex";
    al = field_hex(&f[4], s_ad, SC_MAX_AD);
    if (al < 0)
        return "A sai hex hoac qua SC_MAX_AD byte";
    ml = field_hex(&f[5], s_in, max_in);
    if (ml < 0)
        return "du lieu sai hex hoac qua dai";
    a->alen = (size_t)al;
    a->inlen = (size_t)ml;
    return NULL;
}

static void cmd_crypt(int enc, const field_t f[], int n)
{
    const char *tag = enc ? "ENC" : "DEC";
    crypt_args_t a;
    const char *err = parse_crypt_args(enc, f, n, &a);
    size_t olen = 0;
    int rc = 0;
    uint32_t st, c0, cyc;
    char *p = s_line;

    if (err) {
        reply_err(tag, err);
        return;
    }

    st = plat_irq_off();
    c0 = plat_cycles();
    if (enc)
        olen = aead_encrypt(a.layer, s_out, s_in, a.inlen, s_ad, a.alen, s_npub, s_key);
    else
        rc = aead_decrypt(a.layer, s_out, s_in, a.inlen, s_ad, a.alen, s_npub, s_key);
    cyc = plat_cycles() - c0;
    plat_irq_on(st);

    p += sprintf(p, "%s,", tag);
    if (enc) {
        p += sprintf(p, "OK,");
        p = put_hex(p, s_out, olen);
    } else if (rc == 0) {
        p += sprintf(p, "OK,");
        p = put_hex(p, s_out, a.inlen - AEAD_TAG_BYTES);
    } else {
        p += sprintf(p, "FAIL");
    }
    sprintf(p, ",cyc=%lu", (unsigned long)cyc);
    reply(s_line);
}

static uint32_t s_t[SC_BENCH_RUNS];   

static uint32_t median(uint32_t *v, int n)
{
    for (int i = 1; i < n; i++) {
        uint32_t x = v[i];
        int j = i - 1;
        while (j >= 0 && v[j] > x) {
            v[j + 1] = v[j];
            j--;
        }
        v[j + 1] = x;
    }
    return v[n / 2];
}

static uint32_t bench_perm(int layer, int rounds)
{
    uint64_t x[5] = {1, 2, 3, 4, 5};
    for (int k = 0; k < SC_BENCH_RUNS; k++) {
        uint32_t st = plat_irq_off();
        uint32_t c0 = plat_cycles();
        ascon_perm(x, rounds, layer);
        s_t[k] = plat_cycles() - c0;
        plat_irq_on(st);
    }
    return median(s_t, SC_BENCH_RUNS);
}

static uint32_t bench_aead(int layer, size_t len)
{
    for (int k = 0; k < SC_BENCH_RUNS; k++) {
        uint32_t st = plat_irq_off();
        uint32_t c0 = plat_cycles();
        aead_encrypt(layer, s_out, s_in, len, s_ad, 0, s_npub, s_key);
        s_t[k] = plat_cycles() - c0;
        plat_irq_on(st);
        if ((k & 7) == 7) plat_yield(); 
    }
    return median(s_t, SC_BENCH_RUNS);
}

static void bench_line(int layer, const char *op, uint32_t cycles)
{
    snprintf(s_line, sizeof s_line, "BENCH,%s,%s,%lu", layer_name(layer), op, (unsigned long)cycles);
    reply(s_line);
}

static void cmd_bench(void)
{
    static const int LENS[] = {16, 64, 256, 1024};
    char op[16];
    memset(s_key, 0x11, sizeof s_key);
    memset(s_npub, 0x22, sizeof s_npub);
    for (int i = 0; i < SC_MAX_MSG; i++)
        s_in[i] = (uint8_t)i;

    for (int L = 0; L < LAYER_COUNT; L++) {
        bench_line(L, "p12", bench_perm(L, 12));
        bench_line(L, "p8", bench_perm(L, 8));
        for (int i = 0; i < 4; i++) {
            snprintf(op, sizeof op, "aead%d", LENS[i]);
            bench_line(L, op, bench_aead(L, (size_t)LENS[i]));
        }
    }
    snprintf(s_line, sizeof s_line, "BENCH,END,runs=%d,cpu_mhz=%lu", SC_BENCH_RUNS, (unsigned long)plat_cpu_mhz());
    reply(s_line);
}

int sc_handle(const char *line)
{
    field_t f[MAX_FIELDS];
    int n = split(line, f, MAX_FIELDS);
    if (n == 0) return 0;
    if (field_is(&f[0], "/ping")) {
        cmd_ping();
    } else if (field_is(&f[0], "/enc")) {
        cmd_crypt(1, f, n);
    } else if (field_is(&f[0], "/dec")) {
        cmd_crypt(0, f, n);
    } else if (field_is(&f[0], "/bench")) {
        cmd_bench();
    } else {
        return 0;
    }
    return 1;
}
