#ifndef EDGE_AI_H
#define EDGE_AI_H
#include "stm32g4xx_hal.h"
int EdgeAI_Init(SPI_HandleTypeDef *spi, UART_HandleTypeDef *uart);
void EdgeAI_Run(void);
void EdgeAI_SetRotationHz(float hz);
#endif
