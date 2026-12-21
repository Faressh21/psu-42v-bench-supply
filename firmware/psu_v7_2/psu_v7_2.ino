#include <Arduino.h>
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
float vSet = 0, iSet = 1.0;     // set over USB serial: V12.5 / I1.5 / ?  (OLED+encoder UI: future)
float vRamp = 0, integ = 0, ccTrim = 0;   // controller states (PWM ticks)
float tC = 25;

// ---- USB serial control, 115200 baud, lines end with Enter ----
//   V12.5  -> output 12.5 V      I1.5 -> current limit 1.5 A
//   ?      -> status now          (status also printed every 0.5 s)
// Non-blocking: reads what has arrived, never waits; status line < 64 B (fits TX buffer).
void serialService(float vin, float vout, float iout) {
  static char buf[12]; static uint8_t len = 0; static uint16_t tick = 0;
  bool report = false;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      buf[len] = 0;
      if (len > 1 && (buf[0] == 'V' || buf[0] == 'v')) vSet = constrain(atof(buf + 1), 0.0, V_MAX);
      if (len > 1 && (buf[0] == 'I' || buf[0] == 'i')) iSet = constrain(atof(buf + 1), 0.0, I_MAX);
      if (len > 0) report = true;
      len = 0;
    } else if (len < sizeof(buf) - 1) buf[len++] = c;
  }
  if (++tick >= 500) { tick = 0; report = true; }
  if (report && Serial.availableForWrite() > 60) {
    Serial.print(F("Vin ")); Serial.print(vin, 1);  Serial.print(F(" Vset ")); Serial.print(vSet, 2);
    Serial.print(F(" V ")); Serial.print(vout, 2);  Serial.print(F(" I ")); Serial.print(iout, 2);
    Serial.print(F(" T ")); Serial.print(tC, 0);    Serial.println(fault ? F(" FAULT") : F(""));
  }
}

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
  Serial.begin(115200);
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
  serialService(vin, vout, iout);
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
