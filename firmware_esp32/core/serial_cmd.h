#ifndef SERIAL_CMD_H
#define SERIAL_CMD_H

#ifdef __cplusplus
extern "C" {
#endif

#define SC_VERSION 1
#define SC_MAX_MSG 1024
#define SC_MAX_AD 256
#define SC_BENCH_RUNS 1000   /* số lần đo mỗi phép */
#define SC_MAX_LINE (16 + 4 * 16 + 2 * SC_MAX_AD + 2 * (SC_MAX_MSG + 16) + 16)
int sc_handle(const char *line);

#ifdef __cplusplus
}
#endif

#endif
