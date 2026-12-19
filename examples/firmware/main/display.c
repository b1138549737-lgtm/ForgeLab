// ForgeLab publisher-owned reference example; establishes the display I2C bus only.
#include "sdkconfig.h"
#include "driver/i2c_master.h"
#include "esp_err.h"
#include "esp_log.h"

#define TEXT_INNER(x) #x
#define TEXT(x) TEXT_INNER(x)
_Static_assert(CONFIG_FORGELAB_SDA != CONFIG_FORGELAB_SCL, "SDA and SCL must differ");

void app_main(void)
{
    const i2c_master_bus_config_t cfg = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = CONFIG_FORGELAB_SDA,
        .scl_io_num = CONFIG_FORGELAB_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7
    };
    i2c_master_bus_handle_t bus;
    ESP_ERROR_CHECK(i2c_new_master_bus(&cfg, &bus));
    ESP_LOGI("ForgeLab", "FL-I2C-v1:SDA=" TEXT(CONFIG_FORGELAB_SDA)
             ";SCL=" TEXT(CONFIG_FORGELAB_SCL) ";END");
}
