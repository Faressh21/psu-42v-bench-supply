# 42 V Bench Power Supply, v7.1

A 0–36 V / 0–3 A (70 W) lab power supply. It runs from a 42 V input and uses a synchronous buck converter
(IR2104 + 2× IRF540N) controlled by an Arduino Nano at 31.25 kHz.

![PCB preview](pcb/PCB_preview.png)

## What's inside

| Folder | Contents |
|---|---|
| `docs/` | Full design document in English, Arabic and Spanish (PDF), and a shopping list for Egypt |
| `schematic/` | 4-sheet schematic (PDF) and the script that draws it |
| `pcb/` | KiCad 7 project, Gerbers (zip ready for JLCPCB), BOM, and the scripts that generate the board |
| `firmware/` | Arduino sketch (`psu_v7_1.ino`) and the compiled `.hex` |
| `simulation/` | Firmware-in-the-loop simulation: simavr runs the real firmware against a model of the power stage |
| `tools/docs-generator/` | Scripts that generate the PDFs |

## Status
- Firmware compiles with 0 warnings: 4.7 KB flash, 38 B RAM.
- Simulation passes all 9 scenarios: start-up, CC mode, power limit, short circuit, over-temperature, input over-voltage.
- PCB DRC shows 0 clearance errors and 0 unconnected pads.

## Before ordering or building
1. Order the PCB with **2 oz copper**.
2. Check the **LM4040** (TO-92) and **2N7000** pinouts against the datasheets.
3. The power tracks were routed automatically. Have someone review them.
4. The schematic is a drawing. The real connections are defined in `pcb/source/netlist.py`.
5. First power-up: use a current-limited supply (0.2 A) without the MOSFETs fitted. Then test at 12 V, then at 42 V.

⚠️ This project works with voltages up to 47 V and stored energy in the capacitors. Build and test it at your own risk.
