#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

void app_main(void) {
    for (;;) {
        puts("ForgeLab ESP32-S3 USB console OK");
        fflush(stdout);
        vTaskDelay(pdMS_TO_TICKS(3000));
    }
}
