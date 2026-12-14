#include "selftest.h"

#include <stdio.h>
#include <string.h>

#include "ascon_aead.h"
#include "ascon_perm.h"
#include "platform.h"
#include "sha256.h" 

const char *kat_expected_sha(int layer)
{
    if (layer == LAYER_L_ASCON2) return KAT_SHA_L_ASCON2;
    return KAT_SHA_ASCON;
}

int st_result(const char *kb, const char *layer, int pass, int good, int total, const char *note)
{
    char line[256];
    size_t n;
    snprintf(line, sizeof line - 1, "RESULT,%s,%s,%s,%d/%d%s%s", kb, layer, pass ? "PASS" : "FAIL", good, total, note ? "," : "", note ? note : "");
    n = strlen(line);          
    line[n] = '\n';
    line[n + 1] = 0;
    plat_print(line);
    return !pass;
}

static uint64_t g_rng;

static uint64_t rng64(void)
{
    g_rng ^= g_rng << 13;
    g_rng ^= g_rng >> 7;
    g_rng ^= g_rng << 17;
    return g_rng;
}

static void rng_fill(uint8_t *b, size_t n)
{
    for (size_t i = 0; i < n; i++)
        b[i] = (uint8_t)rng64();
}

static void put_hex(kat_sink_fn sink, void *ctx, const char *label, const uint8_t *b, size_t n)
{
    char two[3];
    sink(ctx, label, strlen(label));
    for (size_t i = 0; i < n; i++) {
        snprintf(two, sizeof two, "%02X", b[i]);
        sink(ctx, two, 2);
    }
    sink(ctx, "\n", 1);
}

static int roundtrip_ok(int layer, uint8_t *ct, size_t clen, const uint8_t *pt, size_t plen, const uint8_t *ad, size_t alen, const uint8_t *npub, const uint8_t *key)
{
    uint8_t back[32];
    int ok = !aead_decrypt(layer, back, ct, clen, ad, alen, npub, key) && !memcmp(back, pt, plen);
    ct[clen - 1] ^= 1;
    ok &= aead_decrypt(layer, back, ct, clen, ad, alen, npub, key) != 0;
    ct[clen - 1] ^= 1;
    return ok;
}

int kat_emit(int layer, kat_sink_fn sink, void *ctx)
{
    uint8_t key[16], npub[16], pt[32], ad[32], ct[48];
    char line[24];
    int count = 0, good = 0;
    for (int i = 0; i < 16; i++) {
        key[i] = (uint8_t)i;
        npub[i] = (uint8_t)(0x10 + i);
    }
    for (int i = 0; i < 32; i++) {
        pt[i] = (uint8_t)(0x20 + i);
        ad[i] = (uint8_t)(0x30 + i);
    }
    for (size_t pl = 0; pl <= 32; pl++) {
        for (size_t al = 0; al <= 32; al++) {
            size_t cl = aead_encrypt(layer, ct, pt, pl, ad, al, npub, key);
            snprintf(line, sizeof line, "Count = %d\n", ++count);
            sink(ctx, line, strlen(line));
            put_hex(sink, ctx, "Key = ", key, 16);
            put_hex(sink, ctx, "Nonce = ", npub, 16);
            put_hex(sink, ctx, "PT = ", pt, pl);
            put_hex(sink, ctx, "AD = ", ad, al);
            put_hex(sink, ctx, "CT = ", ct, cl);
            sink(ctx, "\n", 1);
            good += roundtrip_ok(layer, ct, cl, pt, pl, ad, al, npub, key);
        }
        plat_yield();
    }
    return good;
}

static void sha_sink(void *ctx, const char *s, size_t n)
{
    sha256_update((sha256_t *)ctx, s, n);
}

int kat_sha256(int layer, char hex[65])
{
    sha256_t h;
    int good;
    sha256_init(&h);
    good = kat_emit(layer, sha_sink, &h);
    sha256_hex(&h, hex);
    return good;
}

int selftest_kat(const char *kb, int layer)
{
    char hex[65], note[120];
    int good = kat_sha256(layer, hex);
    int same = !strcmp(hex, kat_expected_sha(layer));
    snprintf(note, sizeof note, "sha256=%s,%s", hex, same ? "SHA==KY_VONG" : "SHA_KHAC_KY_VONG");
    return st_result(kb, layer_name(layer), same && good == KAT_COUNT, good, KAT_COUNT, note);
}

static const size_t KB3_MLEN[] = {
    0, 1, 15, 16, 17, 64, 200};
static const size_t KB3_ADLEN[] = {0, 21};
#define KB3_MAX 200

static int flip_rejected(int layer, uint8_t *ct, size_t clen, uint8_t *ad, size_t alen, uint8_t *npub, const uint8_t *key, uint8_t *b, size_t pos)
{
    uint8_t out[KB3_MAX];
    int rej;
    b[pos] ^= 1;
    rej = aead_decrypt(layer, out, ct, clen, ad, alen, npub, key) != 0;
    b[pos] ^= 1;
    return rej;
}

int selftest_kb3(int layer)
{
    uint8_t key[16], npub[16], ad[32];
    uint8_t pt[KB3_MAX], ct[KB3_MAX + 16];
    uint8_t back[KB3_MAX];
    int good = 0, total = 0;
    g_rng = 0x0123456789ABCDEFULL + (uint64_t)layer;
    for (size_t i = 0; i < 7; i++) {
        for (size_t j = 0; j < 2; j++) {
            size_t ml = KB3_MLEN[i], al = KB3_ADLEN[j];
            size_t cl;
            rng_fill(key, 16);
            rng_fill(npub, 16);
            rng_fill(ad, al);
            rng_fill(pt, ml);
            cl = aead_encrypt(layer, ct, pt, ml, ad, al, npub, key);
            /* (1) giải mã đúng bản rõ */
            total++;
            good += !aead_decrypt(layer, back, ct, cl, ad, al, npub, key) && !memcmp(back, pt, ml);
            for (int e = 0; e < 2; e++) {
                size_t first = e == 0;
                if (ml) {                    /* bản mã */
                    total++;
                    good += flip_rejected(layer, ct, cl, ad, al, npub, key, ct, first ? 0 : ml - 1);
                }
                total++;                     /* thẻ */
                good += flip_rejected(layer, ct, cl, ad, al, npub, key, ct, first ? ml : cl - 1);
                if (al) {                    /* AD */
                    total++;
                    good += flip_rejected(layer, ct, cl, ad, al, npub, key, ad, first ? 0 : al - 1);
                }
                total++;                     /* nonce */
                good += flip_rejected(layer, ct, cl, ad, al, npub, key, npub, first ? 0 : 15);
            }
            total++;
            good += aead_decrypt(1 - layer, back, ct, cl, ad, al, npub, key) != 0;
        }
        plat_yield();
    }
    return st_result("KB3", layer_name(layer), good == total, good, total, "mlen=0/1/15/16/17/64/200,adlen=0/21");
}

static int state_eq(const uint64_t a[5], const uint64_t b[5])
{
    return !memcmp(a, b, 5 * sizeof a[0]);
}

int selftest_kb4(void)
{
    uint64_t x[5], y[5];
    int good = 0, fails = 0;
    const int n = 10000;
    g_rng = 0x0123456789ABCDEFULL;
    for (int t = 0; t < n; t++) {
        int ok;
        for (int w = 0; w < 5; w++)
            x[w] = rng64();
        memcpy(y, x, sizeof y);
        p_l_l_ascon2(y);
        l_ascon2_inv(y);
        ok = state_eq(x, y);
        l_ascon2_inv(y);
        p_l_l_ascon2(y);
        good += ok && state_eq(x, y);
        if ((t & 1023) == 0)
            plat_yield();
    }
    fails += st_result("KB4a", "L_Ascon2", good == n, good, n, "inv(L(x))==x,L(inv(x))==x");
    /* (b) đầu vào: chỉ bit 0 của x2 = 1 */
    {
        const uint64_t want[5] = {
            1ULL << 15, 0, (1ULL << 2) ^ (1ULL << 30),
            1ULL << 25, 0};
        memset(x, 0, sizeof x);
        x[2] = 1;
        p_l_l_ascon2(x);
        good = state_eq(x, want);
        fails += st_result("KB4b", "L_Ascon2", good, good, 1, "x2=e0->x0=2^15,x2=2^2+2^30,x3=2^25");
    }
    {
        uint64_t want0 = 1ULL | 1ULL << 13 | 1ULL << 19;
        memset(x, 0, sizeof x);
        x[0] = 1;
        p_l_l_ascon2(x);
        good = x[0] == want0;
        fails += st_result("KB4c", "L_Ascon2", good, good, 1, "x0=e0->x0 bit {0,13,19}");
    }
    return fails;
}

int selftest_all(void)
{
    int fails = 0;
    char line[64];
    fails += selftest_kat("KB1", LAYER_ASCON);
    fails += selftest_kat("KB2", LAYER_L_ASCON2);
    fails += selftest_kb3(LAYER_ASCON);
    fails += selftest_kb3(LAYER_L_ASCON2);
    fails += selftest_kb4();
    snprintf(line, sizeof line, "SELFTEST: %s\n", fails ? "CO LOI" : "TAT CA PASS");
    plat_print(line);
    return fails;
}
