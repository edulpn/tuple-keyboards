# The example for Waveshare's RP2040-Touch-LCD-1.28, with the Raspberry Pi Pico SDK: see docs/own-controller.md
cmake_minimum_required(VERSION 3.13)
set(PICO_BOARD waveshare_rp2040_lcd_1.28)
include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)
project(tuple_touchpad C CXX ASM)
pico_sdk_init()

add_executable(tuple_touchpad touchpad.c rp2040.c ../tuple_module.c)
target_compile_options(tuple_touchpad PRIVATE -Wall -Wextra -Werror)
target_include_directories(tuple_touchpad PRIVATE .. ../../../../../tuple_kb/build/firmware/modules/core)
target_link_libraries(tuple_touchpad pico_stdlib hardware_i2c pico_i2c_slave)
pico_add_extra_outputs(tuple_touchpad)
