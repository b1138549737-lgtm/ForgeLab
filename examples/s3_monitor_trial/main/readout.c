#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

void app_main(void) {
    for (;;) {
        puts("ForgeLab TEST B | SIMULATED: Failed to connect to ESP32-S3: No serial data received.");
        fflush(stdout);
        vTaskDelay(pdMS_TO_TICKS(3000));
    }
}
