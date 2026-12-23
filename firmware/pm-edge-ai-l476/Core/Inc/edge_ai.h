#ifndef EDGE_AI_H
#define EDGE_AI_H
#include "stm32l4xx_hal.h"
int EdgeAI_Init(SPI_HandleTypeDef *spi, UART_HandleTypeDef *uart);
void EdgeAI_Run(void);
void EdgeAI_SetRotationHz(float hz);
/* Call only after a valid distance measurement. Pass <= 0 to invalidate. */
void EdgeAI_SetDistanceCm(float cm);
#endif

