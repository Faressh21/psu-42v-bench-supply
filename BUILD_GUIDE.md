# Build guide: 42 V Bench PSU v7.3

> ⚠️ **Do not build v7.x yet.** An external review found critical problems: current sensing can be bypassed through ground, and a shorted Q1 puts 42 V on the output. See [docs/Design_Review_v7.md](docs/Design_Review_v7.md). This guide stays here as reference for the fixed version.

Build it **in stages**. After each stage you measure something, so a mistake shows up before anything gets hot.
Do not skip stages and do not go to 42 V before stage 4.

Time: about 8–12 hours of work, spread over a few evenings.

---

## 0. Before you start

### Tools
- Soldering iron (60 W or more, temperature-controlled), solder, flux, desoldering wick
- Multimeter. This is required: every stage uses it.
- A laptop **running on battery** with a USB cable for the Nano (see the safety note below)
- Arduino IDE 2.x
- Nice to have: a lab supply with a current limit, and an oscilloscope

### Things you need for testing
- **Bulb limiter:** a 12 V / 21 W car bulb in a holder, wired in series with the 42 V charger. If something is shorted, the bulb lights up instead of something burning. This is the cheapest protection there is.
- **Loads:** a 12 V car bulb, and a 10 Ω power resistor rated **100 W or more** (e.g. an aluminium-housed resistor on a heatsink). Always check the power first: P = V² / R must stay below the resistor's rating.
- A 24 V supply for stage 3. Any 24 V adapter of 1 A or more is fine.

### ⚠️ Safety
- 42–47 V DC with big capacitors can make sparks and burn tracks. Never work on the board while it is powered.
- After you switch off, **wait 1 minute**, or measure C1, before touching the board.
- **USB ground:** the Nano's GND is connected to the power ground, and the output **−** terminal is *not* ground (it goes through the current shunt).
  So while USB is plugged in:
  - use a **laptop on battery** (not on its charger), and
  - **don't connect the output to anything that is earthed** (an oscilloscope ground clip, an earthed PC).
  Otherwise the current bypasses the shunt and the current limit stops working.

---

## 1. Order

1. **PCB:** upload `pcb/PSU42V_v7.1_Gerbers_JLCPCB.zip` to JLCPCB.
   - 2 layers, 1.6 mm, **2 oz copper** (important)
   - Optional: assembly of **only U5 (INA180)**, the only SMD part. If you solder it yourself it's SOT-23-5, small but doable with flux.
2. **Parts:** follow `docs/Shopping_List_Belgium.md`. Buy the hard parts from LCSC in the same order as the PCB.
3. While you wait, do steps 2.1–2.5.

---

## 2. Preparation (while the PCB is shipping)

### 2.1 Arduino Nano firmware
1. Open `firmware/psu_v7_3/psu_v7_3.ino` in the Arduino IDE. `oled.h` must stay in the same folder. No extra libraries are needed.
2. Select Tools → Board → **Arduino Nano**, and Processor → **ATmega328P** (the *new* bootloader).
   - If uploading only works with "ATmega328P (Old Bootloader)", your Nano has an old bootloader. The watchdog can then make it reset over and over.
   - Fix: burn the new bootloader with a second Arduino as ISP (Tools → Burn Bootloader). There are many tutorials for this.
3. Upload. Open the Serial Monitor at **115200** with the line ending set to **Newline**. You should see a line every 0.5 s.
   - Vin shows 0 and T is meaningless because nothing is connected yet. That is fine.

### 2.2 Commands (USB serial)
| Type | Effect |
|---|---|
| `V12` | Output 12.00 V (0–36) |
| `I1.5` | Current limit 1.5 A (0–3) |
| `?` | Print the status now |
| `OFF` | Output off (`V…` turns it back on) |

### 2.3 Front panel: OLED + knob
![Screen](simulation/ui_shots.png)
*These screens were drawn by the real firmware running in the simulator.*

| Action | Effect |
|---|---|
| **Hold the knob 0.7 s** | Output **ON / OFF**. The output is always OFF at power-up. |
| **Short press** | Select **V**, then **I**, then back to none. The `>` marker shows what is selected. |
| **Turn** | Change the selected value. The step is 0.1 V / 0.01 A. |
| **Hold while editing** | Coarse step: 1 V / 0.1 A |
| **RESET button (J8)** | Clears a latched FAULT |

- The screen shows the measured V and A in big digits, the set-points, Vin, temperature and watts, plus a status line (ON CV, ON CC, OFF, FAULT, INPUT TOO LOW and so on).
- Set-points are saved automatically 3 s after the last change, and come back at the next power-up.
- Edit mode ends by itself after 8 s.

**Wiring to J9** (pin 1 = square pad):

| J9 pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Signal | +5V | GND | SDA | SCL | ENC_A | ENC_B | ENC_SW |
| OLED 0.96" (I²C) | VCC | GND | SDA | SCL | | | |
| KY-040 knob | + | GND | | | CLK | DT | SW |

- The knob turns the wrong way? Set `ENC_DIR = -1` at the top of the firmware.
- The screen stays black? Some modules use address 0x3D: set `OLED_ADDR = 0x3D`.

### 2.4 Check two pinouts (don't skip this)
| Part | The board expects | Check in the datasheet |
|---|---|---|
| LM4040-2.5 (TO-92), U4 | pin 1 = **K (cathode)**, pin 2 = **A (anode)**, pin 3 = not used | Pinout differs between makers |
| 2N7000 (TO-92), Q4 | 1 = **S**, 2 = **G**, 3 = **D** | Usually S-G-D, but check |

If your part is different, bend the legs so each pin reaches the right pad.

### 2.5 Set the XL7015 module to 12 V **before** connecting it
1. Feed it 20–42 V on its input, with nothing connected to its output.
2. Turn its trimmer until the output reads **12.0 V**.
3. Then wire it:

| Board | Module |
|---|---|
| J3 pin 1 (+42 V) | VIN+ |
| J3 pin 2 (GND) | VIN− |
| J4 pin 1 (+12 V) | VOUT+ |
| J4 pin 2 (GND) | VOUT− |

Pin 1 has the square pad.

---

## 3. Soldering order (low parts first)

Check each part's value **before** you solder it. **Don't put the ICs in their sockets and don't fit the MOSFETs yet.**

1. **U5 INA180** (if JLCPCB didn't assemble it). Check pin 1 orientation.
2. **Resistors**, all the 1/4 W ones. Measure each with the multimeter first: the colour bands are easy to misread.
   - **NT1 is a wire link (0 Ω).** Fit a piece of wire. It is the only joint between the two grounds, so don't leave it out.
3. **Diodes:** the band is the cathode, and it must match the bar on the silkscreen.
   - D1 UF4007, D6 1N5819, D7 1N4148, D4/D5 18 V zeners, D2 1.5KE51A, D3 SR5100
4. **IC sockets:** U3 (8 pins), U6 (8 pins), U7 (14 pins). The notch must match the silkscreen.
5. **Small ceramic capacitors** (100 nF, 10 nF, 1 nF, 1.5 nF)
6. **TO-92 parts:** U4 (LM4040) and Q4 (2N7000), following the pinout check in 2.4
7. **RV1 trimmer, the PTC (F3), film capacitors** C2, C8, C3, C14, C7
8. **Electrolytic capacitors:** + goes to the square pad. ⚠️ A reversed capacitor at 42 V explodes.
   - C1 470 µF/100 V, C5/C6 470 µF/50 V, C10/C12/C19 10 µF
9. **Fuse clips, screw terminals, pin headers**, and the Nano header sockets
10. **R5 (2 W) and R9 (the shunt):** leave them 2–3 mm above the board so they can cool.
11. **L1 inductor.** Secure it with a cable tie or hot glue.
12. **LM7805 (U2):** its tab is ground. A small heatsink is enough.
13. **Q1, Q2, Q3 (IRF540N): not yet.** They go in at stage 3.

### Off-board wiring
| Connector | What to connect |
|---|---|
| J5 | 47 Ω 10 W brake resistor, mounted on the metal case or a heatsink (it gets hot) |
| J6 | NTC 10k, glued with thermal epoxy to the MOSFET heatsink |
| J7 | 12 V fan (+ to pin 1) |
| J8 | RESET push button (clears a fault) |
| J1 | 42 V input. Put the 3.15 A slow-blow fuse in F1 and the 4 A fuse in F2. |
| J2 | Output, to the front-panel binding posts |

**Flux:** clean it off with isopropyl alcohol. Dirty flux near the 10 MΩ resistor (R21) and the dividers makes the readings drift.

---

## 4. Stage 1: power rails (no ICs, no Nano, no MOSFETs)

Supply: the 42 V charger **through the bulb limiter**, or a 24 V adapter.

1. Before power, measure the resistance between J1+ and J1−. It must **not** be near 0 Ω. Reading low at first, then rising, is fine: that's C1 charging.
2. Power on. The bulb should glow briefly and then go **dark**. If it stays lit, there is a short: switch off and look.
3. Measure, with the black lead on PGND:

| Point | Expected |
|---|---|
| J4 pin 1 (+12 V) | 12.0 V |
| U2 output (+5 V) | 4.9–5.1 V |
| VREF (U4 cathode, or the Nano AREF socket pin) | **2.49–2.51 V** |
| ADC_VIN (A3 socket pin) | Vin × 0.0517 (e.g. 24 V → 1.24 V, 42 V → 2.17 V) |
| BRK_REF (LM393 socket, pin 6) | 2.38 V |

4. **Set RV1:** measure its **middle pin** (POT_W) and turn RV1 until it reads **1.40 V**. That sets the hardware over-current trip to about 3.5 A.

✅ If all the values are right, switch off and wait.

---

## 5. Stage 2: logic (ICs and Nano in, still no MOSFETs)

1. Insert U3 (IR2104), U6 (LM393) and U7 (74HC08), checking the notch direction. Plug in the Nano (USB toward the board edge, as on the silkscreen).
2. **Temporarily** edit the firmware so it runs on 24 V. Change
   `const float VIN_OVP = 46.0, VIN_UVLO = 36.0;` → `VIN_UVLO = 20.0`, and upload.
3. Power from 24 V (or 42 V through the bulb). Connect USB from the laptop **on battery**.
4. In the Serial Monitor:
   - **Vin** should match your multimeter within about 2%.
   - **T** should show room temperature (20–30).
   - **No FAULT.** If you see FAULT, the TRIP line is low: check RV1, the LM393 and the INA180.
5. Measure **TRIP** (Nano D2) = 5 V. Measure **SD_CTRL** (IR2104 pin 3) = 0 V while the output is at 0 V.
6. Type `V5`: SD_CTRL should go to 5 V and pin 9 should switch (a scope shows 31.25 kHz).
   - Because no MOSFETs are fitted, the output stays at 0 and the PWM rises toward its maximum. That is expected.
7. Type `V0`: SD_CTRL goes back to 0 V.

---

## 6. Stage 3: MOSFETs, low voltage (24 V)

1. **Insulate:** Q1, Q2 and Q3 share a heatsink, but their tabs are at different voltages. Mount each one with a **mica pad + thermal paste + an insulating washer** on the screw.
2. **Measure:** the resistance between each tab and the heatsink must be **open (OL)**. Do not continue until all three read open.
3. Solder the MOSFETs. Keep the firmware with UVLO = 20, and power from **24 V through the bulb**.
4. No load. Type each command and check that the output follows:
   - `V5` → 5.0 V
   - `V12` → 12.0 V
   - `V18` → 18 V
   - `V0` → the output falls slowly, through R5. That is normal.
5. **Load:** connect the 12 V bulb, then type `I0.5` and `V12`.
   - The bulb lights and the current is limited to 0.5 A. **I** shows about 0.5 and **V** drops: this is constant-current (CC) mode working.
6. **Short-circuit test:** type `I1` and `V10`, then short the output with a thick wire. The current must stay at about 1 A, with no smoke. Remove the short and the output returns to 10 V.

✅ If every step passed, put the firmware back to **UVLO = 36.0** and upload.

---

## 7. Stage 4: full voltage (42 V)

1. Use the 42 V charger, **first through the bulb**, with no load and the output at `V0`.
2. Step through `V5`, `V12`, `V24`, `V36` and check each with the multimeter.
3. Remove the bulb (connect the charger directly). Then load step by step:
   1. 10 Ω at `V10` → 1 A, 10 W in the resistor
   2. `V20` → 2 A, 40 W
   3. `I3` `V30`: the 70 W power limit holds it to about 26.5 V / 2.65 A, so 70 W in the resistor (this is why it must be rated 100 W)
4. Run for 10 minutes. Watch **T**: the fan should start at 50 °C. The heatsink must stay comfortable to touch, below about 60 °C.
5. **Hardware over-current trip:** set `I3` and briefly short the output. If the current goes past about 3.5 A, a **FAULT** is latched. Press the **RESET** button to clear it.

---

## 8. Stage 5: calibration (10 minutes)

These constants are at the top of the firmware:

| Constant | How to set it |
|---|---|
| `VREF` | Measure AREF with the multimeter, e.g. 2.497 |
| `K_VOUT` | `V20`, then: new K_VOUT = old × (multimeter reading ÷ value on screen) |
| `K_VIN` | Same method, using Vin |
| `A_PER_V` | Put the multimeter in series (10 A range) with a 1 A load, then: new = old × (meter ÷ screen) |

Upload again. Typical accuracy afterwards is ±0.5 % for voltage and ±1 % for current.

---

## 9. Troubleshooting

| Symptom | Likely cause |
|---|---|
| Bulb stays lit at power-up | Short: reversed D2, a reversed electrolytic capacitor, or a MOSFET tab touching the heatsink |
| No 12 V | XL7015 not set or wired backwards (check J3/J4) |
| VREF is not 2.50 V | LM4040 reversed (step 2.4), or R13 is wrong |
| FAULT right away, won't clear | TRIP low: RV1 not set (1.40 V), INA180 orientation, or R10/R11 |
| Output stuck at 0, no FAULT | Vin outside 36–46 V (UVLO), T above 85, or SD_CTRL never goes high (check U7 74HC08) |
| Output goes straight to maximum | Q1 shorted, or a wrong divider (R14/R15) |
| Current reads 0 under load | NT1 wire link missing, or INA180 IN+/IN− swapped |
| Nano keeps resetting | Old bootloader (step 2.1) |
| MOSFETs get very hot with no load | Missing gate resistor, D1/C3 bootstrap fault, or a missing snubber (R6/C4) |

---

## 10. Next steps
- An enclosure with front-panel binding posts and a power switch.
- Fine-tune the control loop with a scope (step-load test).
