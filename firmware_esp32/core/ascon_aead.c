#include "ascon_aead.h"
#include <string.h>
#include "ascon_perm.h"

#define IV 0x00001000808C0001ULL   /* Ascon-AEAD128 */
#define RATE 16
#define DSEP (1ULL << 63)          /* tách miền sau AD */

static uint64_t load64(const uint8_t *b)
{
    uint64_t x = 0;
    for (int i = 7; i >= 0; i--)
        x = (x << 8) | b[i];
    return x;
}

static void store64(uint8_t *b, uint64_t x)
{
    for (int i = 0; i < 8; i++) {
        b[i] = (uint8_t)x;
        x >>= 8;
    }
}

/* XOR một khối 16 byte vào phần rate (x0, x1) */
static void xor_block(uint64_t s[5], const uint8_t *b)
{
    s[0] ^= load64(b);
    s[1] ^= load64(b + 8);
}

/* Khởi tạo và hấp thụ AD (Ascon-AEAD128) */
static void start(int layer, uint64_t s[5], const uint8_t *ad, size_t adlen, const uint8_t *npub, const uint8_t *key)
{
    uint64_t k0 = load64(key);
    uint64_t k1 = load64(key + 8);
    s[0] = IV;
    s[1] = k0;
    s[2] = k1;
    s[3] = load64(npub);
    s[4] = load64(npub + 8);
    ascon_perm(s, 12, layer);
    s[3] ^= k0;
    s[4] ^= k1;
    if (adlen) {
        uint8_t blk[RATE] = {0};
        for (; adlen >= RATE; adlen -= RATE) {
            xor_block(s, ad);
            ascon_perm(s, 8, layer);
            ad += RATE;
        }
        memcpy(blk, ad, adlen);
        blk[adlen] = 0x01;            
        xor_block(s, blk);
        ascon_perm(s, 8, layer);
    }
    s[4] ^= DSEP;
}

/* Kết thúc: trộn khoá, xuất thẻ */
static void finish(int layer, uint64_t s[5], const uint8_t *key, uint8_t tag[16])
{
    uint64_t k0 = load64(key);
    uint64_t k1 = load64(key + 8);
    s[2] ^= k0;
    s[3] ^= k1;
    ascon_perm(s, 12, layer);
    store64(tag, s[3] ^ k0);
    store64(tag + 8, s[4] ^ k1);
}

size_t aead_encrypt(int layer, uint8_t *c, const uint8_t *m, size_t mlen, const uint8_t *ad, size_t adlen, const uint8_t *npub, const uint8_t *key)
{
    uint64_t s[5];
    uint8_t blk[RATE] = {0};
    size_t clen = mlen + AEAD_TAG_BYTES;
    start(layer, s, ad, adlen, npub, key);
    for (; mlen >= RATE; mlen -= RATE) {
        xor_block(s, m);
        store64(c, s[0]);
        store64(c + 8, s[1]);
        ascon_perm(s, 8, layer);
        m += RATE;
        c += RATE;
    }
    /* khối cuối */
    memcpy(blk, m, mlen);
    blk[mlen] = 0x01;
    xor_block(s, blk);
    store64(blk, s[0]);
    store64(blk + 8, s[1]);
    memcpy(c, blk, mlen);
    finish(layer, s, key, c + mlen);
    return clen;
}

int aead_decrypt(int layer, uint8_t *m, const uint8_t *c, size_t clen, const uint8_t *ad, size_t adlen, const uint8_t *npub, const uint8_t *key)
{
    uint64_t s[5];
    uint8_t blk[RATE], tag[AEAD_TAG_BYTES];
    uint8_t diff = 0, *m0 = m;
    size_t mlen, total;
    if (clen < AEAD_TAG_BYTES) return -1;
    mlen = total = clen - AEAD_TAG_BYTES;
    start(layer, s, ad, adlen, npub, key);
    for (; mlen >= RATE; mlen -= RATE) {
        uint64_t c0 = load64(c);
        uint64_t c1 = load64(c + 8);
        store64(m, s[0] ^ c0);
        store64(m + 8, s[1] ^ c1);
        s[0] = c0;
        s[1] = c1;
        ascon_perm(s, 8, layer);
        m += RATE;
        c += RATE;
    }
    store64(blk, s[0]);
    store64(blk + 8, s[1]);
    for (size_t i = 0; i < mlen; i++) {
        m[i] = blk[i] ^ c[i];
        blk[i] = c[i];
    }
    blk[mlen] ^= 0x01;
    s[0] = load64(blk);
    s[1] = load64(blk + 8);
    finish(layer, s, key, tag);
    for (int i = 0; i < AEAD_TAG_BYTES; i++)
        diff |= tag[i] ^ c[mlen + i];
    if (diff) {
        memset(m0, 0, total);   /* không trả bản rõ */
        return -1;
    }
    return 0;
}
