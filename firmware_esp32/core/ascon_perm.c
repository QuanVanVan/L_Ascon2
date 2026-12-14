#include "ascon_perm.h"

#include <string.h> 

#include "platform.h"

static inline uint64_t ROR(uint64_t x, int n)
{
    return x >> n | x << (-n & 63);
}

#include "l_ascon2_layer.h"

static const char *const NAMES[LAYER_COUNT] = {
    "ascon", "L_Ascon2"
};

const char *layer_name(int layer)
{
    if (layer < 0 || layer >= LAYER_COUNT) return "?";
    return NAMES[layer];
}

int layer_find(const char *name)
{
    for (int i = 0; i < LAYER_COUNT; i++)
        if (!strcmp(name, NAMES[i])) return i;
    return -1;
}

static inline void add_const(uint64_t x[5], int r)
{
    x[2] ^= (uint64_t)(0xF0 - 0x0F * r);
}

static inline void sbox(uint64_t x[5])
{
    uint64_t t0, t1, t2, t3, t4;
    x[0] ^= x[4];
    x[4] ^= x[3];
    x[2] ^= x[1];
    t0 = x[0] ^ (~x[1] & x[2]);
    t1 = x[1] ^ (~x[2] & x[3]);
    t2 = x[2] ^ (~x[3] & x[4]);
    t3 = x[3] ^ (~x[4] & x[0]);
    t4 = x[4] ^ (~x[0] & x[1]);
    x[0] = t0 ^ t4;
    x[1] = t1 ^ t0;
    x[2] = ~t2;
    x[3] = t3 ^ t2;
    x[4] = t4;
}

static inline void layer_ascon(uint64_t x[5])
{
    x[0] ^= ROR(x[0], 19) ^ ROR(x[0], 28);
    x[1] ^= ROR(x[1], 61) ^ ROR(x[1], 39);
    x[2] ^= ROR(x[2], 1) ^ ROR(x[2], 6);
    x[3] ^= ROR(x[3], 10) ^ ROR(x[3], 17);
    x[4] ^= ROR(x[4], 7) ^ ROR(x[4], 41);
}

CORE_IRAM void p_l_ascon(uint64_t x[5])
{
    layer_ascon(x);
}

CORE_IRAM void p_l_l_ascon2(uint64_t x[5])
{
    L_ASCON2_LAYER(x);
}

void l_ascon2_inv(uint64_t x[5])
{
    /* đảo pha 3 */
    x[1] ^= ROL64(x[4], 21);
    x[0] ^= ROL64(x[1], 22);
    x[2] ^= ROL64(x[0], 15);
    x[3] ^= ROL64(x[2], 23);
    x[4] ^= ROL64(x[3], 31);
    x[1] ^= ROL64(x[4], 45);
    /* đảo pha 2 */
    x[1] = ROL64(x[1], 25);
    x[2] = ROL64(x[2], 62);
    x[3] = ROL64(x[3], 48);
    x[4] = ROL64(x[4], 57);
    /* đảo pha 1 */
    x[4] ^= ROL64(x[1], 45);
    x[3] ^= ROL64(x[4], 31);
    x[2] ^= ROL64(x[3], 23);
    x[0] ^= ROL64(x[2], 15);
    x[1] ^= ROL64(x[0], 22);
    x[4] ^= ROL64(x[1], 21);
}

#define ALWAYS_INLINE \
    static inline __attribute__((always_inline))

ALWAYS_INLINE void perm_body(uint64_t s[5], int rounds, int layer)
{
    uint64_t x[5] = {s[0], s[1], s[2], s[3], s[4]};
    for (int r = 12 - rounds; r < 12; r++) {
        add_const(x, r);              /* p_C */
        sbox(x);                      /* p_S */
        if (layer == LAYER_L_ASCON2)
            L_ASCON2_LAYER(x);        /* p_L = L_Ascon2 */
        else
            layer_ascon(x);           /* p_L gốc */
    }
    s[0] = x[0];
    s[1] = x[1];
    s[2] = x[2];
    s[3] = x[3];
    s[4] = x[4];
}

CORE_IRAM void ascon_perm_ascon(uint64_t s[5], int rounds)
{
    perm_body(s, rounds, LAYER_ASCON);
}

CORE_IRAM void ascon_perm_l_ascon2(uint64_t s[5], int rounds)
{
    perm_body(s, rounds, LAYER_L_ASCON2);
}

typedef void (*perm_fn)(uint64_t s[5], int rounds);
static const perm_fn PERM[LAYER_COUNT] = {
    ascon_perm_ascon, ascon_perm_l_ascon2
};

CORE_IRAM void ascon_perm(uint64_t s[5], int rounds, int layer)
{
    PERM[layer == LAYER_L_ASCON2](s, rounds);
}
