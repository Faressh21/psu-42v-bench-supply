#!/bin/bash
# usage: simbuild.sh name   (compiles fw/<name>.cpp against prebuilt core.a)
set -e
C=./core/avr; B=./fw/build
F="-mmcu=atmega328p -DF_CPU=16000000L -DARDUINO=10819 -DARDUINO_AVR_NANO -DARDUINO_ARCH_AVR -Os -ffunction-sections -fdata-sections -flto -I$C/cores/arduino -I$C/variants/eightanaloginputs -I./fw/psu_v7_3"
cd $B
avr-g++ $F -std=gnu++11 -fno-exceptions -fno-threadsafe-statics -Wall -Wextra $EXTRA -c ../$1.cpp -o $1.o
avr-gcc -mmcu=atmega328p -Os -flto -fuse-linker-plugin -Wl,--gc-sections $1.o core.a -lm -o $1.elf
avr-nm $1.elf > $1.nm
