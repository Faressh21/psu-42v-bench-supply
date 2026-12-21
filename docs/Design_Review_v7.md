# Design review of v7.x and plan for v8

An experienced power-electronics engineer reviewed the v7.1–v7.3 design (December 2026).
The points below are from that review and the follow-up discussion. **v7.x should not be built until the critical items are fixed.**

Status: 🔴 open · 🟡 decided, not yet implemented · 🟢 done

---

## Critical

### 1. 🔴 Grounding can bypass the current shunt
**Problem:** the shunt (R9) sits in the *negative* output lead. If the device under test is grounded through a scope while the Nano is grounded through USB to a PC, load current can return through earth, around the shunt. Both the software current limit and the hardware trip can then miss it. In the worst case (scope ground clip on OUT+), they see nothing at all. The v7 docs only *warn* about this ("never ground OUT−"), and a warning is not a fix, especially with USB control.

**Decision (🟡):** high-side current sensing.
- Shunt **after the output caps, in series with the positive binding post**. This measures the real load current for CC; before the caps you'd measure inductor current, ripple and all.
- Sense amplifier: **INA281A1** (gain 20, common mode up to 110 V). With the 20 mΩ shunt: 3 A → 1.2 V, which fits the 2.5 V ADC reference.
- Quick interim fix if testing v7 hardware: a USB isolator.

### 2. 🔴 If Q1 fails short, the full 42 V reaches the output
**Problem:** a MOSFET usually fails short. The over-voltage protection (brake) only watches the *input*, and switching the gate driver off does nothing to a MOSFET that's already shorted. The output fuse only blows above 4 A, so a small load just gets 42 V.

**Decisions (🟡):**
- **Output cutoff switch**, not a crowbar. A crowbar relies on the input fuse blowing, but the charger may current-limit first, so the fuse might never blow.
- **N-channel MOSFET + LTC7001 high-side driver**, powered from the existing 12 V rail.
  - A P-MOSFET doesn't work well here: at a 2 V output it only gets about 2 V of gate drive. Check whether its datasheet even specifies R<sub>DS(on)</sub> at that voltage.
  - The LTC7001 keeps the N-FET fully on at any output setting. It allows a slow turn-on (to limit inrush into the load's capacitors) and a fast turn-off on a fault.
  - Orient the FET so its **body diode blocks current from the converter to the output** when it's off.
- **Hardware comparator latches the cutoff off on over-voltage.** The trip level must **follow the set voltage** (e.g. set + margin, set by the Nano). A fixed 38 V trip won't save a 5 V board.

**Known limits:**
- The LTC7001 is an SMD part (MSOP-10), so it needs fine-pitch soldering.
- With a single FET, a battery on the output can still feed back through the body diode when it's off. This is minor; two back-to-back FETs would fix it later.

---

## Important

### 3. 🔴 OFF leaves the output charged
**Problem:** OFF only stops switching. The output caps (940 µF) stay connected to the binding posts. The 3.3 kΩ bleeder takes about 6 s to go from 36 V to 5 V with no load.

**Decision (🟡):**
- A **switched bleeder across the bulk caps on the converter side of the cutoff**, clearing the caps in about 1 s.
- **Reconnect interlock:** the Nano waits until the internal rail is near the new set-point before asking to reconnect. The comparator watches that same rail and keeps the cutoff off if it's still too high, *even if the Nano asks to turn it on*.

### 4. 🟢 Build guide overloaded its own test resistor
**Problem:** the guide asked for a 10 Ω / 25 W resistor, then ran it at 20 V (40 W) and at the 70 W limit.
**Fix:** test loads and steps in `BUILD_GUIDE.md` corrected, with the power for every step (P = V² / R).

### 5. 🔴 Gate-drive loops too long
**Problem:** the main switching loop is hand-routed, but the IR2104 sits about 30 mm from the MOSFETs. A clean DRC says nothing about how those loops behave.
**Fix:** move the IR2104 right next to the MOSFETs. Put the bootstrap cap at VB/VS, and give VS and COM short returns to each MOSFET's source pin. Then scope the gate-source waveforms and switch-node ringing during low-voltage bring-up.

### 6. 🔴 Arduino Nano regulating the output
**Problem:** the fixed 3.6 A trip is already in hardware (comparator → 74HC08 → IR2104 SD, about 2–3.5 µs), so the PWM is cut without the Nano. But the *adjustable* current limit runs in software at 1 kHz, which is too slow: a short at a 0.5 A setting rises past the limit and hits the 3.6 A trip. The ATmega328P can trigger its ADC from Timer1, but one conversion (about 100 µs) is longer than a PWM cycle (32 µs).
**Options:**
- Keep the Nano, but let it **set the hardware trip level** (filtered PWM → comparator reference) so the limit acts every cycle. Also reduce the output capacitance.
- Or use a **dedicated buck controller with an adjustable hardware current limit**, and keep the Nano for the OLED, knob and USB.
- Or, to learn digital power control, a microcontroller that syncs ADC sampling to the PWM and has a hardware PWM fault input.

---

## Practical notes from the review
- **Lab / oscilloscope access at Group T:** ask an electronics TA or lecturer (second semester) about using the electronics lab for a side project.
- **Parts:** Mouser or DigiKey. Both have free shipping above a minimum order. DigiKey is usually very fast; Mouser can be slower and is strict about export-controlled parts.

## Next steps
1. Learn the basics first: see [Learning_Guide.md](Learning_Guide.md) (3-week warm-up: soldering, small test circuits, using a scope).
2. Implement items 1, 2, 3 and 5. Decide on item 6.
3. Get the new version reviewed **before** ordering a PCB.
