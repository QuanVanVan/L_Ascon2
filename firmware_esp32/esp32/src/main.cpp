#include <Arduino.h>
#include "esp_idf_version.h"
#include "selftest.h"
#include "serial_cmd.h"

/* in ra Serial */
static void print_env(void)
{
    Serial.printf("ENV,chip,%s,rev,%d,cores,%d\n", ESP.getChipModel(), ESP.getChipRevision(), ESP.getChipCores());
    Serial.printf("ENV,cpu_mhz,%lu\n", (unsigned long)getCpuFrequencyMhz());
    Serial.printf("ENV,esp_idf,%s\n", esp_get_idf_version());
    Serial.printf("ENV,arduino_core,%d.%d.%d\n", ESP_ARDUINO_VERSION_MAJOR, ESP_ARDUINO_VERSION_MINOR, ESP_ARDUINO_VERSION_PATCH);
    Serial.printf("ENV,pio_platform,%s\n", PIO_PLATFORM_VER);
    Serial.printf("ENV,pio_framework,%s\n", PIO_FRAMEWORK_VER);
    Serial.printf("ENV,toolchain,%s\n", PIO_TOOLCHAIN_VER);
    Serial.printf("ENV,compiler,gcc %s\n", __VERSION__);
    Serial.printf("ENV,build_flags,%s\n", PIO_BUILD_FLAGS);
    Serial.printf("ENV,sketch_bytes,%lu,free_sketch_space,%lu\n", (unsigned long)ESP.getSketchSize(), (unsigned long)ESP.getFreeSketchSpace());
    Serial.printf("ENV,heap_total,%lu,heap_free,%lu\n", (unsigned long)ESP.getHeapSize(), (unsigned long)ESP.getFreeHeap());
}

static void print_mem(void)
{
    Serial.printf("MEM,heap_total=%lu,heap_free=%lu,heap_min=%lu,stack_free_min=%lu,sketch_bytes=%lu\n", (unsigned long)ESP.getHeapSize(), (unsigned long)ESP.getFreeHeap(), (unsigned long)ESP.getMinFreeHeap(), (unsigned long)uxTaskGetStackHighWaterMark(NULL), (unsigned long)ESP.getSketchSize());
}

static void cmd_help(void)
{
    Serial.println("Lenh: /ping /enc /dec /bench /mem /info /selftest");
}

static void on_serial_line(const char *line)
{
    if (sc_handle(line)) return;    /* core/serial_cmd.c */

    if (!strcmp(line, "/mem")) {
        print_mem();
    } else if (!strcmp(line, "/info")) {
        print_env();
    } else if (!strcmp(line, "/selftest")) {
        selftest_all();             /* KB1–KB4, như PC */
    } else {
        Serial.printf("Lenh khong ro: '%s' (%u byte)\n", line, (unsigned)strlen(line));
        cmd_help();
    }
}

static void poll_serial(void)
{
    static char line[SC_MAX_LINE + 1];
    static size_t n = 0;
    while (Serial.available()) {
        char ch = (char)Serial.read();
        if (ch == '\r' || ch == '\n') {
            if (n) {
                line[n] = 0;
                on_serial_line(line);
                n = 0;
            }
        } else if (ch >= 0x20 && ch < 0x7f && n + 1 < sizeof line) {
            line[n++] = ch;
        }
    }
}

void setup()
{
    Serial.setRxBufferSize(4096);
    Serial.begin(115200);
    setCpuFrequencyMhz(240);
    delay(1500);                    /* chờ Serial Monitor */

    Serial.println("\n=== L_Ascon2 - Ascon-AEAD128 voi tang Ascon / L_Ascon2 (USB) ===");
    print_env();
    selftest_all();                
    cmd_help();
    while (Serial.available())      
        Serial.read();
}

void loop()
{
    poll_serial();
    delay(2);
}
