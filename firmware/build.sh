#!/bin/bash
set -e
C=./core/avr; B=./fw/build
F="-mmcu=atmega328p -DF_CPU=16000000L -DARDUINO=10819 -DARDUINO_AVR_NANO -DARDUINO_ARCH_AVR -Os -ffunction-sections -fdata-sections -flto -I$C/cores/arduino -I$C/variants/eightanaloginputs -I./fw/psu_v7_3"
cd $B; rm -f *.o
for f in $C/cores/arduino/*.c; do avr-gcc $F -std=gnu11 -fno-fat-lto-objects -c $f -o $(basename $f).o; done
for f in $C/cores/arduino/*.cpp; do avr-g++ $F -std=gnu++11 -fpermissive -fno-exceptions -fno-threadsafe-statics -c $f -o $(basename $f).o; done
avr-gcc $F -x assembler-with-cpp -c $C/cores/arduino/wiring_pulse.S -o wiring_pulse.S.o
avr-gcc-ar rcs core.a *.c.o *.cpp.o wiring_pulse.S.o
echo "=== sketch compile (-Wall -Wextra) ==="
avr-g++ $F -std=gnu++11 -fno-exceptions -fno-threadsafe-statics -Wall -Wextra -c ../${SK:-psu_v7}.cpp -o sketch.o
avr-gcc -mmcu=atmega328p -Os -flto -fuse-linker-plugin -Wl,--gc-sections sketch.o core.a -lm -o ${SK:-psu_v7}.elf
avr-objcopy -O ihex -R .eeprom ${SK:-psu_v7}.elf ${SK:-psu_v7}.hex
avr-size -C --mcu=atmega328p ${SK:-psu_v7}.elf
