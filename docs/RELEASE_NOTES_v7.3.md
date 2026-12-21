## 42 V Bench PSU v7.3

**Downloads**
- `psu_v7_3.hex`: firmware for the Arduino Nano (ATmega328P, new bootloader)
- `PSU42V_v7.1_Gerbers_JLCPCB.zip`: upload to JLCPCB (order 2 oz copper)
- `PSU42V_v7.1_Schematic.pdf`: 4-sheet schematic

**New in this version**
- OLED + rotary-knob front panel: set V/I, output ON/OFF, live V/A/W/Vin/temperature, status line
- Set-points are saved in EEPROM. The output is always OFF at power-up.
- USB serial control: `V12`, `I1.5`, `OFF`, `?`
- Simulated with the real firmware: all 9 safety scenarios pass, plus a knob/screen scenario

Start with [BUILD_GUIDE.md](https://github.com/Faressh21/psu-42v-bench-supply/blob/main/BUILD_GUIDE.md).

⚠️ Not yet built or tested on real hardware. Follow the staged bring-up in the guide.
