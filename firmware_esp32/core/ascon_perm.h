#ifndef ASCON_PERM_H
#define ASCON_PERM_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    LAYER_ASCON = 0,    
    LAYER_L_ASCON2 = 1,  
    LAYER_COUNT = 2
} layer_id;

const char *layer_name(int layer);
int layer_find(const char *name);  

void p_l_ascon(uint64_t x[5]);
void p_l_l_ascon2(uint64_t x[5]);

void l_ascon2_inv(uint64_t x[5]);
void ascon_perm_ascon(uint64_t x[5], int rounds);
void ascon_perm_l_ascon2(uint64_t x[5], int rounds);
void ascon_perm(uint64_t x[5], int rounds, int layer);

#ifdef __cplusplus
}
#endif
#endif
