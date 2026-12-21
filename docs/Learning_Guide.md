# Learning guide: microcontroller + circuit design (using your own PSU project)

Everything here uses **your own board** as the example, so each skill you learn checks something real.
Free tools: **KiCad 7** (schematic + PCB + built-in simulator), **Falstad** (falstad.com/circuit, runs in a browser, very visual), **LTspice** (free, the industry standard for power circuits).

Fits your 3-week warm-up: about 1 hour a day after exams. Hands-on (soldering, scope) goes alongside.

---

## Week 1: how the microcontroller talks to the electronics

You don't need to be an Arduino expert. You need to know what each pin *does electrically*.

| Concept | Where it is in your design | What to understand |
|---|---|---|
| **Digital output** | D8 → `MCU_SD` → 74HC08 → IR2104 SD pin | A pin is 0 V or 5 V. A 10 kΩ pull-down (R24) keeps it LOW while the Nano boots, so the power stage stays off. |
| **PWM** | D9 (Timer1) → IR2104 IN | The pin switches 31 250 times per second; the *ratio* of on-time (duty cycle) sets the output voltage: V<sub>out</sub> ≈ duty × V<sub>in</sub>. |
| **ADC (analog input)** | A0 = V<sub>out</sub>, A1 = current, A2 = temperature, A3 = V<sub>in</sub> | Turns 0–2.5 V into a number 0–1023. Why 2.5 V? Because of the LM4040 reference on AREF. |
| **Voltage divider** | R14/R15 (150k/10k) for V<sub>out</sub> | 36 V would kill the ADC pin, so it is divided by 16 → 2.25 V. |
| **Digital input + pull-up** | Encoder on D3/D6/D7, button | A switch only pulls to ground; the pull-up makes "open" read as HIGH. |
| **Interrupt** | Encoder on INT1 (D3) | The chip reacts the moment a pin changes, instead of checking constantly. |
| **I²C bus** | OLED on SDA/SCL | Two wires, many devices, each with an address (OLED = 0x3C). |

**Exercises**
1. Compute: what ADC number do you get at V<sub>out</sub> = 12 V? (12 / 16 = 0.75 V → 0.75 / 2.5 × 1024 ≈ 307.) Then find that formula in `psu_v7_3.ino`.
2. Breadboard: Nano + potentiometer on A0, print the value. Then add a 2-resistor divider and predict the number before you measure it.
3. Breadboard: PWM on D9 into an LED + 1 kΩ resistor. Look at it on a scope at 10 %, 50 %, 90 % duty.
4. Explain in one sentence why the firmware sets D8 LOW *before* anything else in `setup()`.

---

## Week 2: schematics, nets, footprints, layers

### Reading schematics
- A schematic shows **what connects to what**, not where things are physically.
- **Net** = everything electrically connected. A label with the same name (e.g. `SW`, `PGND`, `VREF`) means "same wire", even on different sheets.
- Symbols: learn resistor, capacitor (polarised +), diode (bar = cathode), zener, MOSFET (G/D/S), op-amp/comparator, ground symbols.

**Exercises (open `schematic/PSU42V_v7.1_Schematic.pdf`)**
1. Follow the current path: 42 V input → F1 → C1 → Q1 → L1 → F2 → OUT+ → load → OUT− → R9 shunt → PGND. Name every net you pass.
2. Find every part connected to net `SW`. (Q1 S, Q2 D, L1, R6, C3, U3 pin 6, R7, D4.)
3. Why are there two grounds, `AGND` and `PGND`? Where do they meet? (NT1, at the shunt.)

### Footprints
- **Symbol** = drawing in the schematic. **Footprint** = the copper pads on the board. They must match pin-for-pin.
- Classic mistake: the symbol says pin 1 = Gate, but the footprint's pad 1 is the Drain → dead board.
- In `pcb/source/netlist.py` the top comments list pin orders (TO-220: 1 = G, 2 = D, 3 = S). Note the line that says *"LM4040: 1=K 2=A (VERIFY vs datasheet)"*. **That's your first real datasheet task.**

### PCB layers
Your board has 2 copper layers:
- **F.Cu (top, red in the preview)**: signals + the hand-routed power tracks.
- **B.Cu (bottom, blue)**: mostly a ground plane.
- Also: solder mask (the green coating), silkscreen (white text), Edge.Cuts (board outline).

### Ground planes
- A solid copper area for ground = low resistance + return current flows right under its trace → small loop → less noise.
- Your board splits it: **PGND** (power, big currents) on top/left, **AGND** (sensitive measurements) in the middle. They join at one point only (the star point) so power current doesn't flow through measurement ground.

**Exercises (open `pcb/PSU42V_v7_1.kicad_pcb` in KiCad)**
1. Press the layer buttons to show only F.Cu, then only B.Cu.
2. Click a track → see its net and width. Why is the `SW` track much wider than `SDA`?
3. Find the hot loop C2 → Q1 → Q2 → back to C2. Measure its size with the ruler tool.
4. Highlight net `AGND` (Ctrl+click). See where it touches `PGND`.

---

## Week 3: DRC, simulation, datasheets

### Design-rule check (DRC)
- DRC = KiCad checking the board against rules: minimum gap between copper (clearance), track width, unconnected pads, overlapping parts.
- **Exercise:** Inspect → Design Rules Checker → Run. Your board shows 0 unconnected and 0 clearance errors; the rest are silkscreen/library notes. Learn to tell which warnings matter (copper, unconnected) and which are cosmetic (silkscreen overlap).
- Then move one part on top of another and run DRC again to see what an error looks like. (Don't save!)

### Basic simulation
Start in **Falstad** (instant, visual), then **LTspice**:
1. RC circuit: 1 kΩ + 10 µF, apply 5 V. Check τ = RC = 10 ms.
2. Voltage divider: 150k / 10k from 36 V → expect 2.25 V.
3. LC filter: 470 µH + 940 µF → resonance at 1 / (2π√(LC)) ≈ 239 Hz. Your design doc has this number; reproduce it.
4. **Buck converter** (LTspice): ideal switch + diode + L + C at 31.25 kHz, 42 V in, 50 % duty → about 21 V out. Look at the inductor current ripple and compare with the design doc (0.72 A pp).
5. Bonus: change the duty and watch V<sub>out</sub> follow. That's exactly what your firmware does every millisecond.

### Datasheets: the big one
Every datasheet has the same structure. Read in this order:
1. **Absolute maximum ratings**: never exceed these, not even for a microsecond. Exceed = damage.
2. **Recommended operating conditions**: where it's designed to live.
3. **Electrical characteristics**: typical / min / max values. **Design with min/max, never "typical".**
4. **Pin diagram + pin functions**: check against your footprint.
5. **Typical application**: the manufacturer's example circuit (often copied almost directly).

**Datasheet hunt: find these numbers yourself** (search "<part> datasheet", use the manufacturer's site: Infineon, TI, …)

| Part | Find | Why it matters in your PSU |
|---|---|---|
| **IRF540N** | Max V<sub>DS</sub>, max V<sub>GS</sub>, R<sub>DS(on)</sub> at V<sub>GS</sub> = 10 V | 100 V vs your 42 V input = margin. ±20 V gate → why the 18 V zeners exist. R<sub>DS(on)</sub> → heat. |
| **IR2104** | V<sub>CC</sub> range, dead time, what the SD pin does | Why it runs on 12 V; why both MOSFETs are never on together. |
| **INA180A1** | Gain, supply range, common-mode input range | Gain 20 × 0.02 Ω = 0.4 V/A. Why the 10 Ω resistor on IN+ is there. |
| **LM393** | Output type, supply range | "Open collector" → why it needs the 4.7 kΩ pull-up. |
| **LM4040-2.5** | Pinout, min/max cathode current | Check that the 1 kΩ from 5 V gives a current inside the range: (5 − 2.5) / 1k = 2.5 mA. **And verify the pinout flagged in netlist.py.** |
| **1.5KE51A (TVS)** | Stand-off voltage, clamping voltage | Why the design says your charger must be ≤ 43.6 V. |

**Final check:** for every part, does anything in your circuit get near an *absolute maximum*? If you can answer that for all six, you're reading datasheets like an engineer.

---

## When you're done
You'll be able to open your own repo and explain every part: why it's there, what limits it, and what happens if it fails. That's what makes this project worth putting on a CV.

---

## Review notes: the engineer's feedback (so you can answer follow-ups)

**1. Shunt bypass → high-side sensing**
- Now: the shunt sits in the *minus* wire. If minus gets connected to ground somewhere else (scope, laptop via USB), current takes that path instead, and the shunt doesn't see it.
- Fix: put the shunt in the *plus* wire. Every bit of current to your load has to pass through it, whatever is grounded.
- The catch: the plus wire sits at up to 36 V, so the sense chip must handle that, e.g. INA281 (up to 110 V). The INA180 only handles 26 V, which is why it was on the minus side.

**2 + 3. Q1 short / output stays charged → output cutoff + quick discharge**
- A switch between the supply and the output terminals. On a fault or OFF it opens, so your circuit is disconnected even if Q1 inside is shorted.
- Quick discharge = a small resistor that drains the output when OFF is pressed, so it's empty in milliseconds instead of ~6 s.

**Likely pop quiz: "how do you drive that MOSFET at 42 V?"**
- A MOSFET gate only takes about ±20 V relative to its source. Pull the gate to ground while the source is at 36 V and that's 36 V across the gate, so it's dead.
- P-channel MOSFET: put a ~12 V zener from gate to source, plus a resistor. Then the gate only ever goes ~12 V below the source, whatever the output voltage is.
- Or an N-channel MOSFET with a high-side / "ideal diode" driver chip that makes its own higher gate voltage.

**4. Test resistor overloaded**
- Always check P = V² / R against the resistor's rating. 10 Ω at 20 V = 40 W, which cooks a 25 W resistor.

**5. Gate-drive loops**
- Driver right next to the MOSFETs, bootstrap cap at VB/VS, short VS and COM traces to each MOSFET's source. Then look at the gate signals on a scope at 12 V.

**6. Nano regulation**
- The fixed 3.6 A trip is already hardware (comparator → AND gate → driver SD, ~2–3 µs), so the PWM gets cut without the Nano.
- But the *adjustable* limit runs in software at 1 kHz, which is too slow: a short at a 0.5 A setting just hits the 3.6 A trip.
- Options: let the Nano set the hardware trip level (limits every switching cycle), or use a dedicated buck controller chip and keep the Nano for screen, knob and USB.

**If you don't know an answer:** "haven't worked that part out yet, still researching" is a fine answer.
