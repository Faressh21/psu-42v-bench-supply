# Shopping list: Belgium / EU

**Plan: 3 orders, all ship to Belgium.**

| Order | Shop | What | Approx. cost |
|---|---|---|---|
| **1** | **JLCPCB + LCSC** (same order, one box) | PCB + almost all electronic parts | €45–65 incl. shipping and VAT |
| **2** | **TinyTronics** (Eindhoven, NL; fast and cheap shipping to BE) | Arduino Nano, screen, knob, breadboard, wires | €20–30 |
| **3** | **Kamami** (PL), or AliExpress (cheaper, slower) | XL7015 12 V module | €3–6 |
| (tools) | TinyTronics | Soldering iron, multimeter, if you don't have them | €40–70 |

**Total: about €70–100 for parts**, plus tools if you need them.

**VAT and customs:** JLCPCB and LCSC charge Belgian VAT at checkout for orders under €150, so there are no extra customs fees when the box arrives.

- ✅ = I found the exact product page.
- 🔎 = search link: pick the item that matches the part number or description.

Prices are from Dec 2026. Check the shop before you buy.

---

## Order 1: JLCPCB + LCSC

1. Go to **jlcpcb.com** and upload `pcb/PSU42V_v7.1_Gerbers_JLCPCB.zip`.
   - Choose 2 layers, 1.6 mm, **outer copper weight: 2 oz**.
   - Optional: PCB assembly of **only U5 (INA180)**, the only tiny SMD part.
2. Log in on **lcsc.com** with the same account, add the parts below to the cart, and choose **"ship with JLCPCB order"**.

| ✓ | Part | Qty | Type / part number | Link |
|---|---|---|---|---|
| ✅ | INA180A1 (current sense, SMD) | 2 | INA180A1IDBVR | https://www.lcsc.com/product-detail/C122228.html |
| 🔎 | IR2104 gate driver, DIP-8 | 2 | IR2104PBF | https://www.lcsc.com/search?q=IR2104PBF |
| 🔎 | IRF540N MOSFET, TO-220 | 5 | IRF540NPBF | https://www.lcsc.com/search?q=IRF540NPBF |
| 🔎 | LM393 comparator, DIP-8 | 2 | LM393P / LM393N | https://www.lcsc.com/search?q=LM393P |
| 🔎 | 74HC08, DIP-14 | 2 | SN74HC08N | https://www.lcsc.com/search?q=SN74HC08N |
| 🔎 | 7805 regulator, TO-220 | 1 | L7805CV | https://www.lcsc.com/search?q=L7805CV |
| 🔎 | LM4040 2.5 V reference, **TO-92** | 2 | LM4040DIZ-2.5 | https://www.lcsc.com/search?q=LM4040DIZ-2.5 |
| 🔎 | 2N7000, TO-92 | 3 | 2N7000 | https://www.lcsc.com/search?q=2N7000%20TO-92 |
| 🔎 | SR5100 Schottky | 2 | SR5100 | https://www.lcsc.com/search?q=SR5100 |
| 🔎 | 1.5KE51A TVS | 2 | 1.5KE51A | https://www.lcsc.com/search?q=1.5KE51A |
| 🔎 | UF4007 | 3 | UF4007 | https://www.lcsc.com/search?q=UF4007 |
| 🔎 | 1N5819 | 3 | 1N5819 | https://www.lcsc.com/search?q=1N5819 |
| 🔎 | 1N4148 | 5 | 1N4148 (DO-35) | https://www.lcsc.com/search?q=1N4148%20DO-35 |
| 🔎 | Zener 18 V 0.5 W | 4 | BZX55C18 | https://www.lcsc.com/search?q=BZX55C18 |
| 🔎 | PTC fuse 60 V / 0.3 A | 2 | MF-R030 | https://www.lcsc.com/search?q=MF-R030 |
| 🔎 | Trimmer 10k, multi-turn | 1 | 3296W-1-103 | https://www.lcsc.com/search?q=3296W-1-103 |
| 🔎 | **Inductor 470 µH, ≥ 6 A**, toroid | 1 | (see note 1) | https://www.lcsc.com/search?q=470uH%20toroid |
| 🔎 | Shunt 0.02 Ω 3 W, axial | 2 | — | https://www.lcsc.com/search?q=0.02%20ohm%203W%20axial |
| 🔎 | Electrolytic 470 µF / 100 V, Ø18 mm, 7.5 mm pitch | 1 | — | https://www.lcsc.com/search?q=470uF%20100V%2018x |
| 🔎 | Electrolytic 470 µF / 50 V, Ø12.5 mm, 5 mm pitch | 2 | — | https://www.lcsc.com/search?q=470uF%2050V%2012.5 |
| 🔎 | Electrolytic 10 µF / 50 V, Ø5 mm | 5 | — | https://www.lcsc.com/search?q=10uF%2050V%205x11 |
| 🔎 | Film capacitor 2.2 µF / 100 V, 5 mm pitch | 2 | — | https://www.lcsc.com/search?q=2.2uF%20100V%20film%20P5 |
| 🔎 | Film/MLCC 1 µF 50 V (×2), 10 µF 50 V (×1), 5 mm pitch | 3 | — | https://www.lcsc.com/search?q=1uF%2050V%20P5 |
| 🔎 | Ceramic 100 nF 50 V, 5 mm pitch | 10 | — | https://www.lcsc.com/search?q=100nF%2050V%20radial%20P5 |
| 🔎 | Ceramic 10 nF (×2), 1 nF (×1), 1.5 nF C0G 100 V (×1) | 4 | — | https://www.lcsc.com/search?q=1.5nF%20C0G%20100V%20radial |
| 🔎 | Resistors 1/4 W 1 % metal film: 10R, 100R, 1k, 4k7, 10k, 18k, 20k, 150k, 330k, 1M, 10M | ~25 | — | https://www.lcsc.com/search?q=metal%20film%20resistor%201%2F4W%201%25 |
| 🔎 | Resistors: 6.8 Ω 0.5 W, 3.3 kΩ 2 W | 1+1 | — | https://www.lcsc.com/search?q=3.3k%202W |
| 🔎 | Brake resistor 47 Ω 10 W, cement | 1 | — | https://www.lcsc.com/search?q=47%20ohm%2010W |
| 🔎 | Fuse clips 5×20 mm (PCB) | 4 | — | https://www.lcsc.com/search?q=5x20%20fuse%20clip |
| 🔎 | Fuses 5×20: 3.15 A slow + 4 A (+ spares) | 4 | — | https://www.lcsc.com/search?q=5x20%20fuse%203.15A |
| 🔎 | Screw terminal 2-pin, 5.08 mm | 3 | — | https://www.lcsc.com/search?q=terminal%20block%205.08%202P |
| 🔎 | IC sockets DIP-8 ×2, DIP-14 ×1 | 3 | — | https://www.lcsc.com/search?q=DIP-8%20IC%20socket |
| 🔎 | Pin headers male + female 2.54 mm | 2 strips each | — | https://www.lcsc.com/search?q=female%20header%202.54%201x15 |

**Tip:** resistors are often cheaper as a kit. TinyTronics sells 1 % resistor assortments (see Order 2).

---

## Order 2: TinyTronics (tinytronics.nl)

| ✓ | Part | Qty | Approx. € | Link |
|---|---|---|---|---|
| ✅ | Arduino Nano V3.0 compatible (CH340) | 1–2 | 7.00 | https://www.tinytronics.nl/en/development-boards/microcontroller-boards/arduino-compatible/nano-v3.0-compatible |
| 🔎 | OLED 0.96" I²C 128×64 (SSD1306) | 1 | ~6 | https://www.tinytronics.nl/en/search?q=oled+0.96+i2c |
| 🔎 | Rotary encoder module (KY-040 type) | 1 | ~2 | https://www.tinytronics.nl/en/search?q=rotary+encoder+module |
| 🔎 | NTC 10k thermistor (B3950) | 2 | ~1 | https://www.tinytronics.nl/en/search?q=ntc+10k |
| 🔎 | 12 V fan 40 mm | 1 | ~4 | https://www.tinytronics.nl/en/search?q=fan+40mm+12v |
| 🔎 | Push button | 2 | ~1 | https://www.tinytronics.nl/en/search?q=push+button |
| 🔎 | Heatsink (large, for 2–3 × TO-220) + **mica pads + insulating washers** | 1 + 4 | ~8 | https://www.tinytronics.nl/en/search?q=heatsink+to-220 |
| 🔎 | Banana binding posts (red/black) | 1 pair | ~3 | https://www.tinytronics.nl/en/search?q=binding+post |
| 🔎 | Breadboard + jumper wires (for practice week) | 1 | ~6 | https://www.tinytronics.nl/en/search?q=breadboard |
| 🔎 | Resistor assortment 1 % (optional) | 1 | ~8 | https://www.tinytronics.nl/en/search?q=resistor+assortment |
| 🔎 | M3 screws, nuts, spacers | 1 set | ~5 | https://www.tinytronics.nl/en/search?q=m3+spacer |
| 🔎 | **Tools, if needed:** soldering station (temperature-controlled), solder, flux, multimeter | — | 40–70 | https://www.tinytronics.nl/en/search?q=soldering+station |

---

## Order 3: XL7015 12 V module

| ✓ | Part | Qty | Link |
|---|---|---|---|
| ✅ | XL7015 step-down module, 5–80 V in | 1 | https://kamami.pl/en/step-down/1185878-modul-przetwornicy-step-down-5-80v-na-ukladzie-xl7015-5906623466962.html |

AliExpress also has it for about €2, but delivery takes 2–3 weeks.

---

## Alternative: everything from one EU distributor
**Mouser** (mouser.be) or **Farnell** (be.farnell.com) have all the electronic parts with fast EU delivery, and free shipping over about €50. They're more expensive than LCSC, but stock and quality are guaranteed. Use the part numbers from the Order 1 table.

## Notes
1. **Inductor:** at least 5 A, ideally 6 A or more, and 330–470 µH. The board has holes 12.7 mm apart for a vertical toroid. Toroids with flexible wire leads can be bent to fit. One example that fits the rating is the Abracon ATCA-08-471M-V (470 µH, 7 A).
2. **Check pinouts before soldering:** LM4040 (the board uses 1 = K, 2 = A) and 2N7000 (1 = S, 2 = G, 3 = D). See `BUILD_GUIDE.md`, step 2.4.
3. **The 42 V input** comes from a 42 V charger, for example a 36 V e-bike/scooter charger rated 42 V / 2 A. It's not in this list.
4. **Group T / KU Leuven** may have labs or makerspaces with tools and basic parts you can use. Ask before buying tools.
