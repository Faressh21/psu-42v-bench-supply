# 42 V Bench Power Supply, v7.3

A 0–36 V / 0–3 A (70 W) lab power supply. It runs from a 42 V input and uses a synchronous buck converter
(IR2104 + 2× IRF540N) controlled by an Arduino Nano at 31.25 kHz.

![PCB preview](pcb/PCB_preview.png)

> ⚠️ **Status: not ready to build.** An external design review found critical issues in v7.x (current sensing can be bypassed through ground; a shorted Q1 puts 42 V on the output). The fixes are planned for v8. See **[docs/Design_Review_v7.md](docs/Design_Review_v7.md)**.

The build guide ([BUILD_GUIDE.md](BUILD_GUIDE.md)) stays as reference. To learn the basics behind this project, see [docs/Learning_Guide.md](docs/Learning_Guide.md).

## What's inside

| Folder | Contents |
|---|---|
| `docs/` | Full design document in [English](docs/Bench_Power_Supply_42V_v7.1_EN.pdf) and [Dutch / Nederlands](docs/Labovoeding_42V_v7.1_NL.pdf) (PDF), and a [shopping list for Belgium/EU](docs/Shopping_List_Belgium.md) |
| `schematic/` | 4-sheet schematic (PDF) and the script that draws it |
| `pcb/` | KiCad 7 project, Gerbers (zip ready for JLCPCB), BOM, and the scripts that generate the board |
| `firmware/` | Arduino sketch (`psu_v7_3/`) and the compiled `.hex`. OLED + knob front panel, and USB serial (`V12`, `I1.5`, `OFF`, `?`). Older versions are in `firmware/old/`. |
| `simulation/` | Firmware-in-the-loop simulation: simavr runs the real firmware against a model of the power stage |
| `tools/docs-generator/` | Scripts that generate the PDFs |

## Status
- Firmware v7.3 compiles with 0 warnings: 12.9 KB flash (39 %), 630 B RAM. Its OLED driver is interrupt-driven, so the 1 kHz control loop is never blocked: a control pass averages 0.70 ms, the same as without the screen.
- Simulation (re-run on v7.3) passes all 9 safety scenarios (start-up, CC mode, power limit, short circuit, over-temperature, input over-voltage). A 10th scenario drives the real knob and screen, and the screens it records are in `simulation/ui_shots.png`.
- PCB DRC shows 0 clearance errors and 0 unconnected pads.

## Before ordering or building
1. Order the PCB with **2 oz copper**.
2. Check the **LM4040** (TO-92) and **2N7000** pinouts against the datasheets.
3. The power tracks were routed automatically. Have someone review them.
4. The schematic is a drawing. The real connections are defined in `pcb/source/netlist.py`.
5. First power-up: use a current-limited supply (0.2 A) without the MOSFETs fitted. Then test at 12 V, then at 42 V.

⚠️ This project works with voltages up to 47 V and stored energy in the capacitors. Build and test it at your own risk.
