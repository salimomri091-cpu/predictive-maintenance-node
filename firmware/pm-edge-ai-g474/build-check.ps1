$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$cc='C:\ST\STM32CubeIDE_1.17.0\STM32CubeIDE\plugins\com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.12.3.rel1.win32_1.1.0.202410251130\tools\bin\arm-none-eabi-gcc.exe'
New-Item -ItemType Directory -Force build-check | Out-Null
$h='Drivers/STM32G4xx_HAL_Driver'
$names=@('hal','hal_cortex','hal_rcc','hal_rcc_ex','hal_gpio','hal_spi','hal_spi_ex','hal_uart','hal_uart_ex','hal_pwr','hal_pwr_ex','hal_flash','hal_flash_ex','hal_dma','hal_dma_ex','hal_tim','hal_tim_ex','hal_exti')
$src=@($names | ForEach-Object {"$h/Src/stm32g4xx_$_.c"}) + @(Get-ChildItem Core/Src/*.c | ForEach-Object {$_.FullName}) + @(Get-ChildItem Core/Startup/*.s | ForEach-Object {$_.FullName})
$flags=@('-mcpu=cortex-m4','-mthumb','-mfpu=fpv4-sp-d16','-mfloat-abi=hard','-O2','-ffunction-sections','-fdata-sections','-DSTM32G474xx','-DUSE_HAL_DRIVER','-DUSE_NUCLEO_64','-ICore/Inc',"-I$h/Inc","-I$h/Inc/Legacy",'-IDrivers/CMSIS/Include','-IDrivers/CMSIS/Device/ST/STM32G4xx/Include','-IDrivers/BSP/STM32G4xx_Nucleo','-TSTM32G474RETX_FLASH.ld','--specs=nano.specs','--specs=nosys.specs','-Wl,--gc-sections,-Map=build-check/firmware.map')
& $cc @flags @src -lm -o build-check/firmware.elf
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $cc.Replace('gcc.exe','objcopy.exe') -O binary build-check/firmware.elf build-check/firmware.bin
& $cc.Replace('gcc.exe','size.exe') build-check/firmware.elf
