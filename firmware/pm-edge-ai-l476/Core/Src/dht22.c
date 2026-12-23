#include "dht22.h"
#include "main.h"

#define PORT GPIOB
#define PIN GPIO_PIN_7

static void mode(uint32_t m) {
    GPIO_InitTypeDef g = {0};
    g.Pin = PIN;
    g.Mode = m;
    g.Pull = GPIO_NOPULL;
    g.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(PORT, &g);
}
static void delay_us(uint32_t us) {
    uint32_t start = DWT->CYCCNT;
    uint32_t ticks = (SystemCoreClock / 1000000U) * us;
    while ((uint32_t)(DWT->CYCCNT-start) < ticks) {}
}
static int wait_level(GPIO_PinState level, uint32_t timeout) {
    uint32_t start = DWT->CYCCNT;
    uint32_t ticks = (SystemCoreClock / 1000000U) * timeout;
    while (HAL_GPIO_ReadPin(PORT,PIN) != level) {
        if ((uint32_t)(DWT->CYCCNT-start) >= ticks) return 0;
    }
    return 1;
}
int DHT22_Read(int *temperature_tenths, int *humidity_tenths) {
    static uint32_t last_read;
    uint8_t data[5] = {0};
    if ((uint32_t)(HAL_GetTick()-last_read) < 2500U) return 0;
    last_read = HAL_GetTick();
    HAL_GPIO_WritePin(PORT,PIN,GPIO_PIN_RESET);
    mode(GPIO_MODE_OUTPUT_OD);
    HAL_Delay(2);
    HAL_GPIO_WritePin(PORT,PIN,GPIO_PIN_SET);
    mode(GPIO_MODE_INPUT);
    uint32_t mask = __get_PRIMASK();
    __disable_irq();
    int ok = wait_level(GPIO_PIN_RESET, 100) &&
             wait_level(GPIO_PIN_SET, 100) &&
             wait_level(GPIO_PIN_RESET, 100);
    for (unsigned i=0; ok && i<40; i++) {
        ok = wait_level(GPIO_PIN_SET, 80);
        if (!ok) break;
        delay_us(40);
        unsigned bit = HAL_GPIO_ReadPin(PORT,PIN) == GPIO_PIN_SET;
        data[i/8] = (uint8_t)((data[i/8]<<1) | bit);
        ok = wait_level(GPIO_PIN_RESET, 80);
    }
    __set_PRIMASK(mask);
    if (!ok || (uint8_t)(data[0]+data[1]+data[2]+data[3]) != data[4]) return 0;
    int h = (data[0]<<8)|data[1];
    int t = ((data[2]&0x7F)<<8)|data[3];
    if (data[2]&0x80) t = -t;
    if (h>1000 || t < -400 || t>800) return 0;
    *temperature_tenths=t;
    *humidity_tenths=h;
    return 1;
}
