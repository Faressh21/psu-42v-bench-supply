
# Shared, language-neutral blocks (schematics + firmware) for v7.0

SCH_INPUT = r"""
 42V DC IN (+) ──[F1 3.15A slow]──┬──────────────┬─────────────────┬────────────► +42V_RAW → Q1 Drain
                                  │              │                 │
                          TVS1 1.5KE51A    C1 470µF/100V low-ESR  R1 330kΩ 1%
                          (K→+42V, A→PGND) C2 2×2.2µF/100V X7R     ├──────────► VIN_SENSE → A3
                                  │        (≤2 cm from Q1/Q2,     R2 18kΩ 1% ║ C 10nF → AGND
                                  │        ripple ≥1.5A rms)       │
 42V DC IN (−) ───────────────────┴──────────────┴─────────────────┴────────────► PGND ★

 +42V_RAW ──► U1 LM5164 / XL7015 (80–100V) ──► +12V_DRV ──┬──► U3 IR2104 VCC (1µF + 100nF at pin)
                                                             └──► U2 LM7805 (10µF+100nF in/out) ──► +5V_SYS
""".strip("\n")

SCH_POWER = r"""
 +12V_DRV ──► D1 UF4007 / HER107 (100V fast) ──┬──► IR2104 VB (8)
                                               C3 1µF/25V X7R  (bootstrap)
                                               └──► IR2104 VS (6) ──────────────► SW node

 D9  (PWM 31.25 kHz) ──► IR2104 IN  (2)         HO (7) ──[R3 10Ω]──► Q1 Gate   ┐ each gate:
 SD_CTRL (74HC08 Y)  ──► IR2104 SD̅  (3)         LO (5) ──[R4 10Ω]──► Q2 Gate   ┘ 10kΩ + DZ 18V (K→G, A→S)
 +12V_DRV            ──► IR2104 VCC (1)
 PGND ★              ──► IR2104 COM (4)

 +42V_RAW ──► Q1 IRF540N (D)
              Q1 (S) ──┬── SW ──[L1 470µH Isat≥6A DCR<60mΩ]──┬──────────────┬──────────────┬─────► OUT+ terminal
                       │                                     │              │              │
              Q2 IRF540N (D)                           C5,C6 2×470µF/50V R5 3.3kΩ/2W    D3 SR5100/MBR10100
              Q2 (S) ──► PGND ★                        C7 10µF/50V X7R   (bleeder)      (K→OUT+, A→OUT−)
                                                             │              │              │
                                                          PGND ★         PGND ★         OUT− terminal ──► R_shunt ──► PGND ★

 Snubber: SW ──[R6 6.8Ω 0.5W]──[C4 1.5nF/100V C0G]──► PGND ★ (shortest loop)
""".strip("\n")

SCH_SENSE = r"""
 [A] Reference 2.50 V (AREF)
     +5V_SYS ──[1kΩ]──┬──► V_REF_2.5V ──► Arduino AREF
                      ├──► U4 LM4040AIZ-2.5  (or TL431: REF tied to K) ──► AGND
                      └──► C 10µF X7R/tantalum  (NOT 100nF alone with TL431) ──► AGND

 [B] Output voltage  (36V → 2.25V, full-scale 40V)
     OUT+ ──[150kΩ 1%]──┬──► V_SENSE ──► A0
                        ├──[10kΩ 1%]──► AGND
                        └──[100nF]────► AGND

 [C] Low-side current  (0.4 V/A → 3.0A = 1.20V, 3.5A = 1.40V)
     OUT− ──┬──► R_shunt 0.02Ω 1% ≥1W (Kelvin) ──► PGND ★
            ├──► 1N5819 (K→OUT−, A→PGND)  negative-spike clamp
            └─[10Ω]─► INA180A1 IN+    INA180A1 IN− ──► PGND ★ (Kelvin)     VS = +5V, 100nF
                 INA180A1 OUT ──┬──[100Ω]──┬──[1nF]──► AGND
                                │          └──► LM393 IN− (2)        fast path  τ = 0.1µs
                                └──[1kΩ]───┬──[10nF]─► AGND
                                           └──► A1                   ADC path   τ = 10µs
""".strip("\n")

SCH_PROT = r"""
 [D] Hardware over-current trip  (trip ≈ 3.61 A, release ≈ 3.46 A)
     V_REF_2.5V ──[Pot 10kΩ → 1.40V]──[10kΩ]──┬──► LM393 IN+ (3)        LM393 VCC = +5V, 100nF
                                              └──[1MΩ]──► LM393 OUT (1)
     LM393 OUT (1) ──[4.7kΩ pull-up to +5V]──┬──► D2  (INT0, FALLING)
                                             └──► 74HC08 A (1)
     D8 (MCU_SD) ──[10kΩ pull-down to AGND]─────► 74HC08 B (2)            unused inputs → AGND
     74HC08 Y (3) ──┬───────────────────────────► SD_CTRL → IR2104 SD̅ (3)   (HIGH = run, LOW = off)
                    └──[10kΩ]──► AGND             (driver stays OFF if 74HC08 is unpowered)

 [E] Heatsink temperature  (ratiometric to AREF)
     V_REF_2.5V ──[10kΩ 1%]──┬──► TEMP_SENSE ──► A2   25°C=1.25V · 50°C=0.66V · 70°C=0.37V · 85°C=0.25V
                             ├──► NTC 10kΩ B3950 (on heatsink) ──► AGND
                             └──► 100nF ──► AGND
     D5 ──► 2N7000 / BC337 ──► 12V fan (+ 1N4148 flyback)          D4 ◄── RESET/ENABLE button (INPUT_PULLUP)

 [F] Input over-voltage brake  (2nd half of LM393 — pure hardware, independent of the MCU)
     VIN_SENSE (A3 node) ──────────────────────┬──► LM393 IN+ (5)      46.0 V → 2.38 V
                                               └──[10MΩ]──► LM393 OUT (7)  (hysteresis ≈ 0.4 V)
     V_REF_2.5V ──[1kΩ]──┬──► LM393 IN− (6)    2.38 V
                         └──[20kΩ]──► AGND
     LM393 OUT (7) ──[4.7kΩ pull-up to +12V_DRV]──► Q3 IRF540N gate (10kΩ G–S)
     +42V_RAW ──[PTC 60V/0.3A hold]──[R_brake 47Ω / 10W wirewound]──► Q3 drain ;  Q3 source ──► PGND ★
     (absorbs back-fed energy; the PTC opens if the charger itself stays above 46 V)

 Grounding: AGND and PGND meet at ONE point only (★, at the shunt's PGND end).
""".strip("\n")

FIRMWARE = r"""
#include <avr/wdt.h>               // use Optiboot / "new bootloader" so the watchdog cannot loop

// ---- calibration constants (measure with a DMM and edit) ----
const float    VREF    = 2.500;            // measured voltage on AREF
const float    K_VOUT  = 160.0 / 10.0;     // 150k/10k divider
const float    K_VIN   = 348.0 / 18.0;     // 330k/18k divider
const float    A_PER_V = 1.0 / (0.020 * 20.0);   // shunt x INA180A1 gain = 0.4 V/A
const uint16_t PWM_TOP = 511, PWM_MAX = 470;     // 92 % max duty -> C_boot always recharges
const float    P_MAX = 70.0 /* <= 0.85 x 42V x charger amps */, I_MAX = 3.0, V_MAX = 36.0;
const float    VIN_OVP = 46.0, VIN_UVLO = 36.0;  // stop if charger voltage leaves this window
const float    T_FAN = 50, T_DERATE = 70, T_OFF = 85; // degC

const uint8_t PIN_SD = 8, PIN_TRIP = 2, PIN_BTN = 4, PIN_FAN = 5;

volatile bool fault = false, running = false;   // both written by the ISR
float vSet = 0, iSet = 1.0;     // written by your UI (encoder / pots / serial)
float vRamp = 0, integ = 0, ccTrim = 0;   // controller states (PWM ticks)
float tC = 25;

void hwTrip() {                 // INT0 FALLING: hardware already cut SD; latch it in software
  PORTB &= ~_BV(PB0);           // D8 LOW (fastest). Do NOT touch 16-bit OCR1A here (TEMP-register race)
  running = false; fault = true;
}

inline void driverOff() { PORTB &= ~_BV(PB0); running = false; }

float rd(uint8_t ch) {           // 2-sample average, volts at the pin (~110 us with ADC clock 250 kHz)
  uint16_t s = analogRead(ch); s += analogRead(ch);
  return s * (VREF / 2048.0);
}

void enableDriver(uint16_t d) {  // atomic: never re-enable after a trip that happened meanwhile
  noInterrupts();
  if (!fault) { OCR1A = d; PORTB |= _BV(PB0); running = true; }
  interrupts();
}

void setup() {
  pinMode(PIN_SD, OUTPUT); digitalWrite(PIN_SD, LOW);   // 1) driver OFF before anything else
  analogReference(EXTERNAL);                            // 2) BEFORE the first analogRead()
  ADCSRA = (ADCSRA & ~7) | 6;                           // ADC clock 16 MHz/64 = 250 kHz (~52 us/read)
  pinMode(9, OUTPUT); pinMode(PIN_FAN, OUTPUT);
  pinMode(PIN_BTN, INPUT_PULLUP);
  TCCR1A = _BV(COM1A1) | _BV(WGM11);                    // Fast PWM mode 14, TOP = ICR1
  TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);         // no prescaler
  ICR1 = PWM_TOP; OCR1A = 0;                            // 16 MHz / 512 = 31.25 kHz
  attachInterrupt(digitalPinToInterrupt(PIN_TRIP), hwTrip, FALLING);
  wdt_enable(WDTO_60MS);                                // hang -> reset -> D8 pull-down = OFF
}

void loop() {
  wdt_reset();
  static uint32_t t0 = 0;
  if (micros() - t0 < 1000) return;                     // fixed 1 kHz control loop
  t0 += 1000;

  float vin  = rd(A3) * K_VIN;
  float iout = rd(A1) * A_PER_V;
  float vout = rd(A0) * K_VOUT - iout * 0.020;          // remove shunt drop (low-side shunt)
  static uint8_t n = 0;
  if (++n >= 100) { n = 0;                              // temperature every 100 ms (log() is slow)
    float r = rd(A2) / VREF;  float rNtc = 10000.0 * r / (1.0 - r);
    tC = 1.0 / (log(rNtc / 10000.0) / 3950.0 + 1.0 / 298.15) - 273.15;
    digitalWrite(PIN_FAN, tC > T_FAN);
  }

  if (fault || tC > T_OFF || vin > VIN_OVP || vin < VIN_UVLO) {
    driverOff(); integ = ccTrim = 0; vRamp = max(vout, 0.0);   // restart soft from present Vout
    if (fault && digitalRead(PIN_BTN) == LOW && digitalRead(PIN_TRIP) == HIGH) fault = false;
    return;                                             // latched until button + trip line clear
  }

  // ---- set-point ramps: up 0.5 V/ms (soft-start), down 1 V/ms ----
  // ---- current limit: user limit, 70 W power limit, thermal derating ----
  float iLim = min(min(iSet, I_MAX), P_MAX / max(vout, 1.0));
  if (tC > T_DERATE) iLim *= 0.5;
  float vTarget = constrain(vSet, 0, V_MAX);
  float up = (iout > 0.9 * iLim) ? 0.0 : 0.5;          // near the current limit: stop ramping up
  vRamp += constrain(vTarget - vRamp, -1.0, up);

  // ---- DOWN-PROGRAMMING: never pump output energy back into the charger ----
  if (vout > vRamp + 0.3 && iout < 0.10) { driverOff(); integ = ccTrim = 0; return; }  // bleeder/load discharge
  if (vRamp < 0.05) { driverOff(); return; }            // duty 0 => driver OFF (no 62 ns spikes)

  // ---- CV: feed-forward (Vset/Vin + IR drop) + slow integral trim ----
  const float KV = 1.5;                                 // ticks per volt per ms  (~20 Hz crossover)
  float ff = (vRamp + iout * 0.15) / vin * PWM_TOP;
  if (ccTrim > -0.5 && fabs(vTarget - vRamp) < 0.01)  // anti-windup: not in CC, not while ramping
    integ = constrain(integ + KV * (vRamp - vout), -40, 40);

  // ---- CC: gain-scheduled integral (plant gain ~ Vin/512/Rload) ----
  float rLoad = constrain(max(vout, 0.05) / max(iout, 0.05), 0.05, 50.0);
  ccTrim = constrain(ccTrim + 1.0 * rLoad * (iLim - iout), -511.0, 0.0);

  float d = constrain(ff + integ + ccTrim, 1, PWM_MAX);
  if (!running) { enableDriver((uint16_t)max(d, vout / vin * PWM_TOP)); return; }   // pre-biased start
  OCR1A = (uint16_t)d;
}
""".strip("\n")
