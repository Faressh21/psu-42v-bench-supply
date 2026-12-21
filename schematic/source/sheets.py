import schemdraw, schemdraw.elements as e, schemdraw.logic as lg
schemdraw.config(fontsize=10, lw=1.1, font='DejaVu Sans')
OUT = './sch/'
BLUE = '#0f4c81'

def tag(d, net, at, theta=0):
    return d.add(e.Tag(width=len(net) * 0.2 + 0.45, height=0.42).at(at).theta(theta).label(net, fontsize=7.5, color=BLUE))
def gnd(d, at, name='PGND'):
    d.add(e.Ground().at(at)); d.add(e.Label().at((at[0] + 0.22, at[1] - 0.55)).label(name, fontsize=6.5, color='#777', halign='left'))
def dot(d, at): d.add(e.Dot().at(at))
def title(d, txt, at=(0, 0)): d.add(e.Label().at(at).label(txt, fontsize=12, halign='left', color='#0b2545'))
def note(d, txt, at, color='#555', size=8): d.add(e.Label().at(at).label(txt, fontsize=size, halign='left', color=color))
def box(d, x0, y0, x1, y1, lab):
    d.add(e.Line().at((x0, y0)).to((x1, y0)).color('#c9d6e6')); d.add(e.Line().at((x1, y0)).to((x1, y1)).color('#c9d6e6'))
    d.add(e.Line().at((x1, y1)).to((x0, y1)).color('#c9d6e6')); d.add(e.Line().at((x0, y1)).to((x0, y0)).color('#c9d6e6'))
    note(d, lab, (x0 + 0.2, y1 - 0.35), BLUE, 8.5)
def shunt(d, at, el, lab, gname='PGND', length=2.0):
    c = d.add(el.at(at).down(length).label(lab, loc='bot', fontsize=7.5)); dot(d, at); gnd(d, c.end, gname); return c

# ============ SHEET 1 ============
with schemdraw.Drawing(file=OUT + 's1.svg', show=False) as d:
    title(d, 'SHEET 1 / 4 — 42 V INPUT, V_IN SENSE, AUXILIARY RAILS', (0, 9))
    box(d, -0.6, 1.2, 22.5, 8.2, 'Input protection and bulk capacitance')
    j1 = d.add(e.Header(rows=2, pinsleft=None).theta(0).at((0.4, 6.2)).label('J1\n42 V IN', loc='lft', fontsize=8))
    d.add(e.Line().at(j1.pin1).right(1.0)); d.add(e.Fuse().right(2.2).label('F1 3.15 A slow', fontsize=8))
    n = d.here
    d.add(e.Line().at(j1.pin2).down(0.5)); gnd(d, d.here)
    d.add(e.Line().at(n).right(14.5)); tag(d, '+42V', d.here)
    shunt(d, (n[0] + 1.0, n[1]), e.Diode().reverse(), 'D2 1.5KE51A\n(TVS, K→+)')
    shunt(d, (n[0] + 4.0, n[1]), e.Capacitor(polar=True), 'C1 470µ/100V\nlow-ESR')
    shunt(d, (n[0] + 7.0, n[1]), e.Capacitor(), 'C2 2.2µ/100V')
    shunt(d, (n[0] + 9.6, n[1]), e.Capacitor(), 'C8 2.2µ/100V')
    x = n[0] + 12.4; dot(d, (x, n[1]))
    r1 = d.add(e.Resistor().at((x, n[1])).down(2).label('R1 330k 1%', loc='bot', fontsize=7.5)); m = r1.end; dot(d, m)
    r2 = d.add(e.Resistor().at(m).down(2).label('R2 18k 1%', loc='bot', fontsize=7.5)); gnd(d, r2.end, 'AGND')
    d.add(e.Line().at(m).right(1.6)); dot(d, d.here); mm_ = d.here
    d.add(e.Capacitor().at(mm_).down(2).label('C9 10n', loc='bot', fontsize=7.5)); gnd(d, d.here, 'AGND')
    d.add(e.Line().at(mm_).right(1.2)); tag(d, 'ADC_VIN', d.here)
    note(d, '46 V → 2.38 V  (to A3 and LM393-B)', (x - 3.0, m[1] - 3.2))

    box(d, -0.6, -6.8, 22.5, 0.4, 'Auxiliary supplies')
    tag(d, '+42V', (0.4, -1.6), 180)
    u1 = d.add(e.Ic(pins=[e.IcPin('VIN', side='left', pin='J3-1'), e.IcPin('GND', side='bot'), e.IcPin('+12V', side='right', pin='J4-1')],
                    size=(3.4, 1.6), label='12 V buck module\nLM5164 / XL7015\n(80–100 V in)', lblsize=8, lsize=8, plblsize=7).theta(0).at((1.0, -1.6)).anchor('VIN'))
    gnd(d, u1.GND)
    d.add(e.Line().at(u1['+12V']).right(1.2)); a = d.here
    shunt(d, (a[0] + 0.4, a[1]), e.Capacitor(polar=True), 'C10 10µ', 'AGND')
    shunt(d, (a[0] + 1.7, a[1]), e.Capacitor(), 'C11 100n', 'AGND')
    d.add(e.Line().at(a).right(3.0)); b = d.here
    d.add(e.Line().at((a[0] + 1.0, a[1])).up(1.0)); tag(d, '+12V', d.here, 90)
    u2 = d.add(e.Ic(pins=[e.IcPin('IN', side='left', pin='1'), e.IcPin('GND', side='bot', pin='2'), e.IcPin('OUT', side='right', pin='3')],
                    size=(2.2, 1.4), label='U2\nLM7805', lblsize=8.5, lsize=8, plblsize=7).theta(0).at(b).anchor('IN'))
    gnd(d, u2.GND, 'AGND')
    d.add(e.Line().at(u2.OUT).right(3.6)); o = d.here; tag(d, '+5V', o)
    shunt(d, (u2.OUT[0] + 0.8, u2.OUT[1]), e.Capacitor(polar=True), 'C12 10µ', 'AGND')
    shunt(d, (u2.OUT[0] + 2.1, u2.OUT[1]), e.Capacitor(), 'C13 100n', 'AGND')
    box(d, 16.4, -6.4, 22.1, -0.4, 'Star ground')
    tag(d, 'AGND', (16.9, -3.0), 0)
    d.add(e.Resistor().at((18.5, -3.0)).right(2).label('NT1  0 Ω link', fontsize=8))
    d.add(e.Line().at((18.1, -3.0)).to((18.5, -3.0)))
    tag(d, 'PGND', (20.5, -3.0), 0)
    note(d, 'ONLY joint between\nAGND and PGND,\nat the shunt R9.', (16.7, -5.0), '#a61b1b', 7.5)

# ============ SHEET 2 ============
with schemdraw.Drawing(file=OUT + 's2.svg', show=False) as d:
    title(d, 'SHEET 2 / 4 — SYNCHRONOUS BUCK POWER STAGE', (0, 9))
    box(d, -2.6, 0.2, 9.6, 8.2, 'Gate driver')
    u3 = d.add(e.Ic(pins=[e.IcPin('COM', pin='4', side='left'), e.IcPin('SD̅', pin='3', side='left'), e.IcPin('IN', pin='2', side='left'), e.IcPin('VCC', pin='1', side='left'),
                         e.IcPin('LO', pin='5', side='right'), e.IcPin('VS', pin='6', side='right'), e.IcPin('HO', pin='7', side='right'), e.IcPin('VB', pin='8', side='right')],
                    size=(2.6, 3.6), label='U3\nIR2104', lblsize=9, lsize=8.5, plblsize=7, pinspacing=0.8).theta(0).at((1.2, 2.2)))
    tag(d, '+12V', u3.VCC, 180); tag(d, 'PWM', u3.IN, 180); tag(d, 'SD_CTRL', u3['SD̅'], 180)
    d.add(e.Line().at(u3.COM).left(0.6)); gnd(d, d.here)
    d.add(e.Line().at(u3.VB).right(3.8)); vb = d.here; dot(d, vb)
    d.add(e.Diode().at(vb).up(1.6).reverse().label('D1 UF4007', loc='bot', fontsize=7.5)); tag(d, '+12V', d.here, 90)
    d.add(e.Line().at(u3.VS).right(3.8)); vs = d.here; dot(d, vs)
    d.add(e.Capacitor().at(vb).to(vs).label('C3 1µ X7R', loc='bot', fontsize=7.5))
    d.add(e.Line().at(vs).right(1.2)); tag(d, 'SW', d.here)
    d.add(e.Line().at(u3.HO).right(0.6)); d.add(e.Resistor().right(1.8).label('R3 10Ω', fontsize=7.5)); tag(d, 'G1', d.here)
    d.add(e.Line().at(u3.LO).right(0.6)); d.add(e.Resistor().right(1.8).label('R4 10Ω', fontsize=7.5)); tag(d, 'G2', d.here)
    note(d, 'VCC decoupling at pins 1–4:\nC14 1µ + C15 100n', (-2.3, 0.9))

    box(d, 10.0, -6.6, 18.8, 8.2, 'Half bridge (on heatsink, mica)')
    tag(d, '+42V', (14.2, 7.0), 90)
    q1 = d.add(e.NFet(bulk=False).theta(0).reverse().anchor('drain').at((14.2, 7.0 - 0.0)).label('Q1 IRF540N', loc='right', fontsize=8))
    d.add(e.Line().at(q1.gate).left(1.2)); g1 = d.here; tag(d, 'G1', g1, 180)
    d.add(e.Line().at(q1.source).down(1.2)); sw = d.here; dot(d, sw)
    d.add(e.Line().at(sw).right(2.2)); tag(d, 'SW', d.here)
    q2 = d.add(e.NFet(bulk=False).theta(0).reverse().anchor('drain').at(sw).label('Q2 IRF540N', loc='right', fontsize=8))
    d.add(e.Line().at(q2.gate).left(1.2)); tag(d, 'G2', d.here, 180)
    gnd(d, q2.source)
    note(d, 'Each gate → source:\n10 kΩ + 18 V zener\n(R7, D4 on Q1;\n R8, D5 on Q2)', (10.3, -1.5))
    note(d, 'Snubber SW → PGND:\nR6 6.8 Ω 0.5 W +\nC4 1.5 nF C0G', (10.3, -4.4))

    box(d, 19.4, -6.6, 38.6, 8.2, 'Output filter, terminals, current shunt')
    tag(d, 'SW', (19.9, 5.2), 180)
    l1 = d.add(e.Inductor2(loops=4).at((20.4, 5.2)).right(3).label('L1 470 µH, Isat ≥ 6 A', fontsize=8))
    d.add(e.Line().at((19.9, 5.2)).to((20.4, 5.2)))
    v = l1.end; dot(d, v)
    d.add(e.Line().at(v).up(0.9)); tag(d, 'VOUT', d.here, 90)
    xs = [v[0] + 1.0, v[0] + 3.2, v[0] + 5.4, v[0] + 7.4]
    d.add(e.Line().at(v).right(8.6))
    shunt(d, (xs[0], v[1]), e.Capacitor(polar=True), 'C5\n470µ/50V')
    shunt(d, (xs[1], v[1]), e.Capacitor(polar=True), 'C6\n470µ/50V')
    shunt(d, (xs[2], v[1]), e.Capacitor(), 'C7\n10µ')
    shunt(d, (xs[3], v[1]), e.Resistor(), 'R5\n3k3 2W')
    d.add(e.Fuse().at((v[0] + 8.6, v[1])).right(1.8).label('F2 4 A', fontsize=8)); op = d.here; dot(d, op)
    d.add(e.Line().at(op).right(1.4)); tag(d, 'OUT+', d.here)
    d.add(e.Schottky().at(op).down(2.6).reverse().label('D3 SR5100', loc='bot', fontsize=7.5)); on = d.here; dot(d, on)
    d.add(e.Line().at(on).right(1.4)); tag(d, 'OUT−', d.here)
    note(d, 'J2 = OUT+ / OUT−\n(5.08 mm terminal)', (35.2, 2.6))
    d.add(e.Line().at(on).down(1.0)); s = d.here; dot(d, s); d.add(e.Line().at(s).left(1.2)); tag(d, 'OUTN', d.here, 180)
    r9 = d.add(e.Resistor().at(s).down(2.4).label('R9 0.02 Ω 3 W\n(Kelvin to U5)', loc='bot', fontsize=7.5)); gnd(d, r9.end)
    d.add(e.Line().at(s).right(2.0)); d.add(e.Schottky().down(2.4).reverse().label('D6 1N5819', loc='bot', fontsize=7.5)); gnd(d, d.here)

# ============ SHEET 3 ============
with schemdraw.Drawing(file=OUT + 's3.svg', show=False) as d:
    title(d, 'SHEET 3 / 4 — REFERENCE, SENSING, OVER-CURRENT TRIP, INPUT BRAKE', (0, 10))
    box(d, -0.6, 4.6, 8.4, 9.4, '2.50 V reference')
    tag(d, '+5V', (0.2, 8.0), 180); _el = d.add(e.Resistor().at((0.6, 8.0)).right(2).label('R13 1k', fontsize=7.5)); d.add(e.Line().at((0.2, 8.0)).to((0.6, 8.0))); d.here = _el.end
    r = d.here
    shunt(d, (r[0] + 0.5, r[1]), e.Zener().reverse(), 'U4\nLM4040-2.5', 'AGND')
    shunt(d, (r[0] + 2.4, r[1]), e.Capacitor(polar=True), 'C19 10µ', 'AGND')
    d.add(e.Line().at(r).right(3.4)); tag(d, 'VREF', d.here)

    box(d, 9.0, 4.6, 19.4, 9.4, 'Output-voltage sense')
    tag(d, 'VOUT', (9.6, 8.0), 180); _el = d.add(e.Resistor().at((10.0, 8.0)).right(2.4).label('R14 150k 1%', fontsize=7.5)); d.add(e.Line().at((9.6, 8.0)).to((10.0, 8.0))); d.here = _el.end
    r = d.here
    shunt(d, (r[0] + 0.5, r[1]), e.Resistor(), 'R15 10k 1%', 'AGND')
    shunt(d, (r[0] + 2.4, r[1]), e.Capacitor(), 'C20 100n', 'AGND')
    d.add(e.Line().at(r).right(3.6)); tag(d, 'ADC_V', d.here)

    box(d, -0.6, -1.8, 19.4, 4.0, 'Low-side current sense (0.4 V/A)')
    u5 = d.add(e.Ic(pins=[e.IcPin('IN−', pin='4', side='left'), e.IcPin('IN+', pin='3', side='left'), e.IcPin('VS', pin='5', side='top'),
                         e.IcPin('GND', pin='2', side='bot'), e.IcPin('OUT', pin='1', side='right')],
                    size=(3.2, 2.2), label='U5\nINA180A1', lblsize=8, lsize=8, plblsize=7, pinspacing=1.0).theta(0).at((3.6, 0.2)))
    d.add(e.Resistor().at(u5['IN+']).left(2.0).reverse().label('R10 10Ω', fontsize=7.5)); tag(d, 'OUTN@R9 (NT2)', d.here, 180)
    d.add(e.Line().at(u5['IN−']).left(2.0)); tag(d, 'PGND@R9 (NT3)', d.here, 180)
    d.add(e.Line().at(u5.VS).up(0.5)); tag(d, '+5V', d.here, 90); gnd(d, u5.GND, 'AGND')
    d.add(e.Line().at(u5.OUT).right(0.6)); io = d.here; dot(d, io)
    d.add(e.Resistor().at(io).right(2.0).label('R11 100Ω', fontsize=7.5)); c = d.here
    shunt(d, (c[0] + 0.4, c[1]), e.Capacitor(), 'C17 1n', 'AGND', 1.6)
    d.add(e.Line().at(c).right(1.6)); tag(d, 'CMP_IN', d.here)
    d.add(e.Line().at(io).up(1.4)); d.add(e.Resistor().right(2.0).label('R12 1k', fontsize=7.5)); c2 = d.here
    shunt(d, (c2[0] + 3.0, c2[1]), e.Capacitor(), 'C18 10n', 'AGND', 1.4)
    d.add(e.Line().at(c2).right(4.6)); tag(d, 'ADC_I', d.here)
    note(d, 'fast path τ = 0.1 µs (comparator)\nADC path τ = 10 µs', (13.6, 3.2))

    box(d, 20.0, -1.8, 34.4, 9.4, 'Hardware over-current trip (3.61 A / 3.46 A)')
    oa = d.add(e.Opamp(leads=True).theta(0).at((26.4, 5.4)).anchor('in1').label('U6-A\nLM393', loc='center', fontsize=7.5, ofst=(-0.3, 0)))
    tag(d, 'CMP_IN', oa.in1, 180)
    d.add(e.Line().at(oa.in2).left(0.8)); cr = d.here; dot(d, cr)
    d.add(e.Resistor().at(cr).left(1.8).label('R16 10k', fontsize=7.5)); tag(d, 'POT_W', d.here, 180)
    d.add(e.Line().at(oa.out).right(1.2)); t = d.here; dot(d, t)
    d.add(e.Line().at(cr).down(1.4)); d.add(e.Resistor().right(t[0] - cr[0]).label('R17 1M', loc='bot', fontsize=7.5)); d.add(e.Line().to(t))
    d.add(e.Resistor().at(t).up(1.8).label('R18 4k7', loc='bot', fontsize=7.5)); tag(d, '+5V', d.here, 90)
    d.add(e.Line().at(t).right(1.0)); tag(d, 'TRIP', d.here)
    rv = d.add(e.Potentiometer().at((21.0, 1.0)).right(3).label('RV1 10k  (VREF → AGND)', fontsize=7.5))
    d.add(e.Line().at(rv.tap).up(0.6)); tag(d, 'POT_W', d.here, 90)
    note(d, 'set POT_W = 1.40 V', (21.0, -0.6))
    g = d.add(lg.And(inputs=2).theta(0).at((28.6, 1.4)).anchor('in1').label('U7 74HC08', loc='bot', fontsize=7.5))
    tag(d, 'TRIP', g.in1, 180); tag(d, 'MCU_SD', g.in2, 180)
    d.add(e.Line().at(g.out).right(0.6)); so = d.here; dot(d, so)
    shunt(d, so, e.Resistor(), 'R25 10k', 'AGND', 1.4)
    d.add(e.Line().at(so).right(0.8)); tag(d, 'SD_CTRL', d.here)

    box(d, -0.6, -10.0, 34.4, -2.4, 'Input over-voltage brake (46 V) — LM393-B, independent of the MCU')
    tag(d, 'VREF', (0.2, -4.2), 180); _el = d.add(e.Resistor().at((0.6, -4.2)).right(2).label('R19 1k', fontsize=7.5)); d.add(e.Line().at((0.2, -4.2)).to((0.6, -4.2))); d.here = _el.end
    br = d.here; shunt(d, (br[0] + 0.4, br[1]), e.Resistor(), 'R20 20k', 'AGND', 1.8)
    d.add(e.Line().at(br).right(1.6)); tag(d, 'BRK_REF', d.here)
    ob = d.add(e.Opamp(leads=True).theta(0).at((11.4, -5.4)).anchor('in1').label('U6-B\nLM393', loc='center', fontsize=7.5, ofst=(-0.3, 0)))
    tag(d, 'BRK_REF', ob.in1, 180)
    d.add(e.Line().at(ob.in2).left(0.6)); vi = d.here; dot(d, vi); d.add(e.Line().at(vi).left(0.6)); tag(d, 'ADC_VIN', d.here, 180)
    d.add(e.Line().at(ob.out).right(1.2)); bg = d.here; dot(d, bg)
    d.add(e.Line().at(vi).down(1.4)); d.add(e.Resistor().right(bg[0] - vi[0]).label('R21 10M', loc='bot', fontsize=7.5)); d.add(e.Line().to(bg))
    d.add(e.Resistor().at(bg).up(1.8).label('R22 4k7', loc='bot', fontsize=7.5)); tag(d, '+12V', d.here, 90)
    d.add(e.Line().at(bg).right(1.4)); q3g = d.here
    q3 = d.add(e.NFet(bulk=False).theta(0).reverse().anchor('gate').at(q3g).label('Q3\nIRF540N', loc='right', fontsize=8))
    gnd(d, q3.source)
    d.add(e.Line().at(q3.drain).up(0.4)); d.add(e.Resistor().up(1.6).label('R_brake 47Ω 10W\n(off-board, J5)', loc='bot', fontsize=7.5))
    d.add(e.Fuse().up(1.4).label('F3 PTC\n60V/0.3A', loc='bot', fontsize=7.5)); tag(d, '+42V', d.here, 90)
    note(d, 'R23 10k gate → PGND', (q3g[0] - 0.2, q3g[1] - 2.9))
    note(d, 'Brake ON above 46.0 V, OFF below ≈45.6 V.\nAbsorbs energy pushed back by the converter;\nthe PTC opens if the charger itself is over-voltage.', (23.0, -4.0))

# ============ SHEET 4 ============
with schemdraw.Drawing(file=OUT + 's4.svg', show=False) as d:
    title(d, 'SHEET 4 / 4 — ARDUINO NANO, TEMPERATURE, FAN, USER INTERFACE', (0, 9))
    box(d, -2.8, -3.2, 15.2, 8.2, 'Microcontroller')
    L = [('D9', 'PWM'), ('D8', 'MCU_SD'), ('D7', 'ENC_SW'), ('D6', 'ENC_B'), ('D5', 'FAN_PWM'), ('D4', 'BTN'), ('D3', 'ENC_A'), ('D2', 'TRIP')]
    R = [('GND', 'AGND'), ('5V', '+5V'), ('A5', 'SCL'), ('A4', 'SDA'), ('A3', 'ADC_VIN'), ('A2', 'TEMP'), ('A1', 'ADC_I'), ('A0', 'ADC_V'), ('AREF', 'VREF')]
    pins = [e.IcPin(p, side='left') for p, _ in L] + [e.IcPin(p, side='right') for p, _ in R]
    a1 = d.add(e.Ic(pins=pins, size=(3.6, 6.4), label='A1\nArduino Nano\nATmega328P\n(Optiboot)', lblsize=9, lsize=8.5, pinspacing=0.7).theta(0).at((3.6, -1.6)))
    for p, n in L: d.add(e.Line().at(a1[p]).left(0.5)); tag(d, n, d.here, 180)
    for p, n in R: d.add(e.Line().at(a1[p]).right(0.5)); tag(d, n, d.here)
    note(d, 'D8 → 10 kΩ (R24) → AGND: driver OFF while the MCU boots or resets', (-2.5, -2.6))

    box(d, 15.8, 3.0, 27.0, 8.2, 'Heatsink temperature (ratiometric)')
    tag(d, 'VREF', (16.4, 6.8), 180); _el = d.add(e.Resistor().at((16.8, 6.8)).right(2.2).label('R26 10k 1%', fontsize=7.5)); d.add(e.Line().at((16.4, 6.8)).to((16.8, 6.8))); d.here = _el.end
    t = d.here
    shunt(d, (t[0] + 0.5, t[1]), e.Thermistor(), 'J6: NTC 10k\nB3950', 'AGND')
    shunt(d, (t[0] + 2.6, t[1]), e.Capacitor(), 'C23 100n', 'AGND')
    d.add(e.Line().at(t).right(3.6)); tag(d, 'TEMP', d.here)

    box(d, 15.8, -3.2, 27.0, 2.4, 'Fan driver')
    tag(d, 'FAN_PWM', (16.6, -1.2), 180); _el = d.add(e.Resistor().at((17.0, -1.2)).right(1.8).label('R27 100Ω', fontsize=7.5)); d.add(e.Line().at((16.6, -1.2)).to((17.0, -1.2))); d.here = _el.end
    q4 = d.add(e.NFet(bulk=False).theta(0).reverse().anchor('gate').label('Q4 2N7000', loc='right', fontsize=8)); gnd(d, q4.source)
    d.add(e.Line().at(q4.drain).up(0.4)); fd = d.here; dot(d, fd)
    d.add(e.Motor().at(fd).up(1.6).label('J7 fan\n12 V', loc='bot', fontsize=7.5)); ft = d.here
    d.add(e.Line().at(fd).right(1.6)); d.add(e.Diode().up(1.6).label('D7\n1N4148', loc='bot', fontsize=7.5)); d.add(e.Line().to(ft))
    d.add(e.Line().at(ft).left(0.6)); tag(d, '+12V', d.here, 180)

    box(d, -2.8, -9.4, 27.0, -3.8, 'Panel connectors')
    tag(d, 'BTN', (-2.0, -5.4), 180); _el = d.add(e.Button().at((-1.6, -5.4)).right(2).label('J8 RESET button', fontsize=7.5)); d.add(e.Line().at((-2.0, -5.4)).to((-1.6, -5.4))); d.here = _el.end; gnd(d, d.here, 'AGND')
    j9 = d.add(e.Header(rows=7, pinsleft=['+5V', 'AGND', 'SDA', 'SCL', 'ENC_A', 'ENC_B', 'ENC_SW']).theta(0).at((10.5, -9.0)).label('J9 UI\n(OLED I²C +\nrotary encoder)', loc='rgt', fontsize=7.5))
    note(d, 'Decoupling: 100 nF at U5, U6, U7 (C16, C21, C22)', (17.0, -8.6))
print('ok')
