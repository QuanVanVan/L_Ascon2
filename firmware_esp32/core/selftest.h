#ifndef SELFTEST_H
#define SELFTEST_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif
#define KAT_COUNT 1089
#define KAT_SHA_ASCON \
    "bbbc34692fe05e5fda0a3b025585622a" \
    "b3e3747495e5e3655b29aae8c2a4bd33"
#define KAT_SHA_L_ASCON2 \
    "1033b721ad3c48cafc3196ddbd2e28f5" \
    "bde408884b6f359bd5dcbdbd957c087e"

const char *kat_expected_sha(int layer);
typedef void (*kat_sink_fn)(void *ctx, const char *s, size_t n);
int kat_emit(int layer, kat_sink_fn sink, void *ctx);
int kat_sha256(int layer, char hex[65]);
int st_result(const char *kb, const char *layer, int pass, int good, int total, const char *note);
int selftest_kat(const char *kb, int layer);
int selftest_kb3(int layer);
int selftest_kb4(void);
int selftest_all(void);

#ifdef __cplusplus
}
#endif
#endif
