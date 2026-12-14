#ifndef ASCON_AEAD_H
#define ASCON_AEAD_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define AEAD_KEY_BYTES 16
#define AEAD_NONCE_BYTES 16
#define AEAD_TAG_BYTES 16

size_t aead_encrypt(int layer, uint8_t *c, const uint8_t *m, size_t mlen, const uint8_t *ad, size_t adlen, const uint8_t *npub, const uint8_t *key);

int aead_decrypt(int layer, uint8_t *m, const uint8_t *c, size_t clen, const uint8_t *ad, size_t adlen, const uint8_t *npub, const uint8_t *key);

#ifdef __cplusplus
}
#endif
#endif
