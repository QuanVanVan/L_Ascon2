#include <Arduino.h>
#include "freertos/FreeRTOS.h"
#include "platform.h"

extern "C" {
uint32_t plat_cycles(void) { return ESP.getCycleCount(); }
uint32_t plat_cpu_mhz(void) { return getCpuFrequencyMhz(); }
void plat_print(const char *s) { Serial.print(s); }
void plat_yield(void) { delay(1); }

uint32_t plat_irq_off(void)
{
    portDISABLE_INTERRUPTS();
    return 0;
}

void plat_irq_on(uint32_t st)
{
    (void)st;
    portENABLE_INTERRUPTS();
}
} 
