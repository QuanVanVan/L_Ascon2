#ifndef PLATFORM_H
#define PLATFORM_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#if defined(ESP_PLATFORM) || defined(ARDUINO_ARCH_ESP32)
#include "esp_attr.h"
#define CORE_IRAM IRAM_ATTR
#else
#define CORE_IRAM
#endif

uint32_t plat_cycles(void);
uint32_t plat_cpu_mhz(void);
void plat_print(const char *s);
void plat_yield(void);
uint32_t plat_irq_off(void);    
void plat_irq_on(uint32_t st); 

#ifdef __cplusplus
}
#endif
#endif
