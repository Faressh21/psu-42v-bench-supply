// 42 V bench PSU firmware v8 DRAFT (UNREVIEWED - for the v8 draft board only, do NOT use on v7 hardware)
// v8 adds: high-side shunt (INA281), output cutoff FET + LTC7001, OVP latch (LM393 + 74HC74),
//          switched bleeder, Nano-set hardware current trip (PWM-DAC on D11) and OVP reference (PWM-DAC on D10).
#include <avr/wdt.h>               // use Optiboot / "new bootloader" so the watchdog cannot loop
#include <avr/eeprom.h>
#include "oled.h"                  // font + text renderer (same folder)

// ---- calibration constants (measure with a DMM and edit) ----
const float    VREF    = 2.500;            // measured voltage on AREF
const float    K_VOUT  = 160.0 / 10.0;     // 150k/10k divider
const float    K_VIN   = 348.0 / 18.0;     // 330k/18k divider
const float    A_PER_V = 1.0 / (0.020 * 20.0);   // shunt x INA281A1 gain = 0.4 V/A
const float    R_PATH  = 0.020 + 0.044;          // shunt + cutoff FET Rds(on): internal rail -> binding post
const float    VCC5    = 5.00;                   // Nano 5 V rail = full scale of the two PWM-DACs (measure it)
const float    OVP_MARGIN = 0.10, OVP_OFFS = 0.6;   // OVP trips at set x 1.1 + 0.6 V
const float    TRIP_MAX = 3.6;                   // hardware trip never above 3.6 A (old fixed level)
const uint16_t PWM_TOP = 511, PWM_MAX = 470;     // 92 % max duty -> C_boot always recharges
const float    P_MAX = 70.0 /* <= 0.85 x 42V x charger amps */, I_MAX = 3.0, V_MAX = 36.0;
const float    VIN_OVP = 46.0, VIN_UVLO = 36.0;  // stop if charger voltage leaves this window
const float    T_FAN = 50, T_DERATE = 70, T_OFF = 85; // degC

const uint8_t PIN_SD = 8, PIN_TRIP = 2, PIN_BTN = 4, PIN_FAN = 5;
const uint8_t PIN_OVP = 10, PIN_ILIM = 11, PIN_OUTEN = 12, PIN_ARM = 13;   // OC1B, OC2A, PB4, PB5
// A6 = latch Q (1 = output allowed), A7 = OVP_N (1 = no over-voltage). Both analog-only inputs.
const uint8_t PIN_ENC_A = 3, PIN_ENC_B = 6, PIN_ENC_SW = 7;   // KY-040 on J9
const int8_t  ENC_DIR = 1;          // knob turns the wrong way? set to -1
const uint8_t OLED_ADDR = 0x3C;     // most 0.96" modules; some use 0x3D

volatile bool fault = false, running = false;   // both written by the ISR
volatile bool connected = false;                 // OUT_EN high (cutoff FET asked to be on)
bool ovpTrip = false;                            // fault cause was over-voltage
float ovpV = 0;                                  // OVP trip level now (volts on the internal rail)
float vSet = 0, iSet = 1.0;     // set-points (knob or USB serial), saved in EEPROM
#ifndef OUT_ON_AT_BOOT
#define OUT_ON_AT_BOOT false
#endif
bool outOn = OUT_ON_AT_BOOT;     // output enable: always OFF after power-up
float dispV = 0, dispI = 0, dispVin = 0;   // smoothed values for the display
float vRamp = 0, integ = 0, ccTrim = 0;   // controller states (PWM ticks)
float tC = 25;
void saveLater();

// ---- USB serial control, 115200 baud, lines end with Enter ----
//   V12.5  -> output 12.5 V      I1.5 -> current limit 1.5 A
//   ?      -> status now          (status also printed every 0.5 s)
//   OFF    -> output off          (V... turns it on)
// Non-blocking: reads what has arrived, never waits; status line < 64 B (fits TX buffer).
static uint8_t fmtFix(char *o, uint8_t n, const char *label, int32_t v, uint8_t dec) {   // "label" + v/10^dec
  while (*label) o[n++] = *label++;
  if (v < 0) { o[n++] = '-'; v = -v; }
  char t[8]; uint8_t k = 0; uint16_t u = (uint16_t)min(v, 65535L);
  do { t[k++] = '0' + u % 10; u /= 10; if (k == dec) t[k++] = '.'; } while (u || k <= dec + (dec ? 1 : 0));
  while (k) o[n++] = t[--k];
  return n;
}

void serialService(float vin, float vout, float iout) {
  static char buf[12]; static uint8_t len = 0; static uint16_t tick = 0;
  bool report = false;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      buf[len] = 0;
      if (len > 1 && (buf[0] == 'V' || buf[0] == 'v')) { vSet = constrain(atof(buf + 1), 0.0, V_MAX); outOn = true; saveLater(); }
      if (len == 3 && (buf[0] == 'O' || buf[0] == 'o') && (buf[1] == 'F' || buf[1] == 'f')) outOn = false;   // OFF
      if (len > 1 && (buf[0] == 'I' || buf[0] == 'i')) { iSet = constrain(atof(buf + 1), 0.0, I_MAX); saveLater(); }
      if (len > 0) report = true;
      len = 0;
    } else if (len < sizeof(buf) - 1) buf[len++] = c;
  }
  if (++tick >= 500) { tick = 0; report = true; }
  if (report && Serial.availableForWrite() > 60) {   // integer formatting: ~0.1 ms instead of ~1.7 ms for float prints
    char o[64]; uint8_t n = 0;
    n = fmtFix(o, n, "Vin ", (int32_t)(vin * 10 + 0.5), 1);   n = fmtFix(o, n, " Vset ", (int32_t)(vSet * 100 + 0.5), 2);
    n = fmtFix(o, n, " V ", (int32_t)(vout * 100 + 0.5), 2);  n = fmtFix(o, n, " I ", (int32_t)(iout * 1000 + 0.5), 3);
    n = fmtFix(o, n, " T ", (int32_t)tC, 0);
    const char *st = fault ? (ovpTrip ? " OVP\r\n" : " FAULT\r\n") : outOn ? (connected ? "\r\n" : " WAIT\r\n") : " OFF\r\n";
    while (*st) o[n++] = *st++;
    Serial.write((const uint8_t *)o, n);
  }
}

// =====================================================================
//  UI: KY-040 encoder + SSD1306 OLED (non-blocking, interrupt-driven I2C)
// =====================================================================
//  turn            : change the selected value
//  short press     : select  V -> I -> none
//  long press 0.7s : while editing = coarse/fine step;  otherwise = output ON/OFF
//  RESET button J8 : clear a latched fault

volatile int8_t encCount = 0;
void encISR() {                                   // INT1 (D3) any edge: 2 counts per detent
  bool a = PIND & _BV(3), b = PIND & _BV(6);
  encCount += (a != b) ? 1 : -1;
}

enum { ED_NONE, ED_V, ED_I };
uint8_t edit = ED_NONE; bool coarse = false;
uint16_t editIdle = 0, saveDelay = 0;            // ms counters
int8_t saveIdx = -1;                              // >= 0 while EEPROM bytes are being written

const uint16_t EE_ADDR = 0; const uint8_t EE_MAGIC = 0xA7;
void saveLater() { saveDelay = 3000; }            // write 3 s after the last change
void loadSettings() {
  if (eeprom_read_byte((uint8_t *)EE_ADDR) != EE_MAGIC) return;
  float v, i;
  eeprom_read_block(&v, (const void *)(EE_ADDR + 1), 4); eeprom_read_block(&i, (const void *)(EE_ADDR + 5), 4);
  if (v >= 0 && v <= V_MAX) vSet = v;             // NaN fails both tests
  if (i >= 0 && i <= I_MAX) iSet = i;
}
void saveStep() {                                 // one byte per call, never waits for the EEPROM
  static uint8_t img[9];
  if (saveIdx < 0 || !eeprom_is_ready()) return;
  if (saveIdx == 0) { float v = vSet, i = iSet; img[0] = EE_MAGIC; memcpy(img + 1, &v, 4); memcpy(img + 5, &i, 4); }
  eeprom_update_byte((uint8_t *)(EE_ADDR + saveIdx), img[saveIdx]);
  if (++saveIdx >= 9) saveIdx = -1;
}

void uiTick() {                                   // every 1 ms, cheap
  // --- push button (D7), debounced 20 ms ---
  static uint8_t stable = 1, cnt = 0; static uint16_t held = 0; static bool longDone = false;
  uint8_t raw = (PIND >> 7) & 1;
  if (raw != stable) { if (++cnt >= 20) { stable = raw; cnt = 0;
      if (stable == 0) { held = 0; longDone = false; }
      else if (!longDone) {                       // released before 0.7 s -> short press
        edit = (edit == ED_NONE) ? ED_V : (edit == ED_V) ? ED_I : ED_NONE; editIdle = 0; } } }
  else cnt = 0;
  if (stable == 0 && !longDone && ++held >= 700) {
    longDone = true; editIdle = 0;
    if (edit != ED_NONE) coarse = !coarse; else outOn = !outOn;
  }
  // --- encoder ---
  int8_t det; noInterrupts(); det = encCount / 2; encCount -= det * 2; interrupts();
  if (det && edit != ED_NONE) {
    det *= ENC_DIR; editIdle = 0;
    if (edit == ED_V) vSet = constrain(vSet + det * (coarse ? 1.0 : 0.1), 0.0, V_MAX);
    else              iSet = constrain(iSet + det * (coarse ? 0.1 : 0.01), 0.0, I_MAX);
    vSet = round(vSet * 100) / 100.0; iSet = round(iSet * 1000) / 1000.0;   // no float drift
    saveLater();
  }
  if (edit != ED_NONE && ++editIdle > 8000) edit = ED_NONE;     // leave edit mode after 8 s
  if (saveDelay && --saveDelay == 0) saveIdx = 0;
  saveStep();
}

// ---- I2C master transmit, interrupt driven: the CPU only spends ~3 us per byte ----
volatile uint8_t twiBuf[20], twiLen = 0, twiPos = 0; volatile bool twiBusy = false;
volatile uint8_t twiErr = 0;
ISR(TWI_vect) {
  switch (TWSR & 0xF8) {
    case 0x08: case 0x10: TWDR = OLED_ADDR << 1; TWCR = _BV(TWINT) | _BV(TWEN) | _BV(TWIE); break;   // START sent
    case 0x18: case 0x28:                                                                          // ACK
      if (twiPos < twiLen) { TWDR = twiBuf[twiPos++]; TWCR = _BV(TWINT) | _BV(TWEN) | _BV(TWIE); break; }
      TWCR = _BV(TWINT) | _BV(TWEN) | _BV(TWSTO); twiBusy = false; break;
    default: TWCR = _BV(TWINT) | _BV(TWEN) | _BV(TWSTO); twiBusy = false; twiErr = 1; break;      // NACK: no display
  }
}
void twiInit() {
  PORTC |= _BV(4) | _BV(5);                       // weak pull-ups (modules have their own)
  TWSR = 0; TWBR = 12;                            // 16 MHz / (16 + 2*12) = 400 kHz
  TWCR = _BV(TWEN);
}
void twiStart(uint8_t n) { twiLen = n; twiPos = 0; twiBusy = true; TWCR = _BV(TWINT) | _BV(TWSTA) | _BV(TWEN) | _BV(TWIE); }

static const uint8_t OLED_INIT[] PROGMEM = { 0x00,      // command stream
  0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x12, 0x81, 0xCF };
static const uint8_t OLED_INIT2[] PROGMEM = { 0x00, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF,
  0x21, 0, 127, 0x22, 0, 7 };                     // + window = whole screen (sent before every frame)

void buildLine(uint8_t ln) {                      // one line per idle slot (<= ~100 us each), integer math only
  lineClear(ln);
  uint8_t p;
  switch (ln) {
  case 0: { int32_t mv = (int32_t)(dispV * 100 + 0.5); if (mv < 0) mv = 0; putFix(0, 0, mv, 7, 2); put(0, 7, " V"); break; }
  case 1: { int32_t ma = (int32_t)(dispI * 1000 + 0.5); if (ma < 0) ma = 0; putFix(1, 0, ma, 7, 3); put(1, 7, " A"); break; }
  case 2:
    p = put(2, 0, edit == ED_V ? "SET>" : "SET ");
    p = putFix(2, p, (int32_t)(vSet * 100 + 0.5), 5, 2); p = put(2, p, "V ");
    p = put(2, p, edit == ED_I ? ">" : " ");
    p = putFix(2, p, (int32_t)(iSet * 1000 + 0.5), 5, 3); put(2, p, "A");
    break;
  case 3:
    p = put(3, 0, "IN "); p = putFix(3, p, (int32_t)(dispVin * 10 + 0.5), 4, 1); p = put(3, p, "V ");
    p = putFix(3, p, (int32_t)tC, 3, 0); p = put(3, p, "C ");
    p = putFix(3, p, (int32_t)(max(dispV * dispI, 0.0) * 10 + 0.5), 4, 1); put(3, p, "W");
    break;
  default:
    if (edit != ED_NONE) {
      put(4, 0, "EDIT ");
      if (edit == ED_V) put(4, 5, coarse ? "STEP 1V" : "STEP 0.1V");
      else              put(4, 5, coarse ? "STEP 0.1A" : "STEP 0.01A");
    } else if (fault)                 put(4, 0, ovpTrip ? "OVP! PRESS RESET" : "FAULT! PRESS RESET");
    else if (tC > T_OFF)              put(4, 0, "OVER-TEMPERATURE");
    else if (dispVin > VIN_OVP)       put(4, 0, "INPUT TOO HIGH");
    else if (dispVin < VIN_UVLO)      put(4, 0, "INPUT TOO LOW");
    else if (!outOn)                  put(4, 0, "OFF   HOLD KNOB=ON");
    else { put(4, 0, ccTrim < -0.5 ? "ON  CC" : "ON  CV"); if (tC > T_DERATE) put(4, 8, "HOT:I/2"); }
  }
}

void oledService() {                              // called in idle time; starts the next small I2C job
  static int8_t step = -3; static uint8_t bl = 0; static uint16_t idx = 0; static uint32_t tStart = 0; static uint8_t frames = 0;
  if (twiBusy) {                                  // bus stuck > 5 ms -> reset TWI, start again with init
    if (millis() - tStart > 5) { TWCR = 0; twiInit(); twiBusy = false; step = -3; }
    return;
  }
  if (step == -1) { buildLine(bl); if (++bl >= 5) { bl = 0; idx = 0; step = 0; } return; }   // CPU-only steps
  if (step == -3) {                               // full init (repeated every 100 frames: survives hot-plug / ESD)
    for (uint8_t i = 0; i < sizeof OLED_INIT; i++) twiBuf[i] = pgm_read_byte(&OLED_INIT[i]);
    twiStart(sizeof OLED_INIT); step = -2;
  } else if (step == -2) {                        // display on + window = whole screen
    for (uint8_t i = 0; i < sizeof OLED_INIT2; i++) twiBuf[i] = pgm_read_byte(&OLED_INIT2[i]);
    twiStart(sizeof OLED_INIT2); step = -1;
  } else {                                        // 8 data bytes per job -> 128 jobs per frame
    twiBuf[0] = 0x40;
    for (uint8_t i = 1; i <= 8; i++) twiBuf[i] = oledByte(idx++);
    twiStart(9);
    if (idx >= 1024) { if (++frames >= 100) { frames = 0; step = -3; } else step = -2; }
  }
  tStart = millis();
}

void hwTrip() {                 // INT0 FALLING: hardware already cut SD; latch it in software
  PORTB &= ~(_BV(PB0) | _BV(PB4));   // D8 LOW (driver off) + D12 LOW (disconnect output). No 16-bit OCR writes here
  running = false; connected = false; fault = true;
}

// ---- v8 output cutoff / OVP helpers ----
inline void disconnect() { PORTB &= ~_BV(PB4); connected = false; }
bool latchQ() { return analogRead(A6) > 512; }   // ~110 us each, called at most once per ms
bool ovpOk()  { return analogRead(A7) > 512; }
void setOvp(float v) {           // OVP trip level in volts on the internal rail (0 = trip at any voltage)
  ovpV = v;
  float d = v / K_VOUT / VCC5 * (PWM_TOP + 1);
  uint16_t t = (uint16_t)constrain(d, 0, PWM_TOP);
  noInterrupts(); OCR1B = t; interrupts();   // 16-bit register: keep the ISR out
}
void setTrip(float amps) {       // hardware current trip level (comparator ref through the PWM-DAC)
  float d = amps / A_PER_V / VCC5 * 256;
  OCR2A = (uint8_t)constrain(d, 0, 255);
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
  pinMode(PIN_OUTEN, OUTPUT); digitalWrite(PIN_OUTEN, LOW);   //    output disconnected
  pinMode(PIN_ARM, OUTPUT); digitalWrite(PIN_ARM, LOW);
  analogReference(EXTERNAL);                            // 2) BEFORE the first analogRead()
  ADCSRA = (ADCSRA & ~7) | 6;                           // ADC clock 16 MHz/64 = 250 kHz (~52 us/read)
  pinMode(9, OUTPUT); pinMode(PIN_FAN, OUTPUT);
  pinMode(PIN_BTN, INPUT_PULLUP);
  pinMode(PIN_ENC_A, INPUT_PULLUP); pinMode(PIN_ENC_B, INPUT_PULLUP); pinMode(PIN_ENC_SW, INPUT_PULLUP);
  Serial.begin(115200);
  loadSettings();
  twiInit();
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), encISR, CHANGE);
  pinMode(PIN_OVP, OUTPUT); pinMode(PIN_ILIM, OUTPUT);
  TCCR1A = _BV(COM1A1) | _BV(COM1B1) | _BV(WGM11);      // Fast PWM mode 14, TOP = ICR1; OC1B = OVP reference
  TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);         // no prescaler
  ICR1 = PWM_TOP; OCR1A = 0; OCR1B = 0;                 // 16 MHz / 512 = 31.25 kHz; OVP ref 0 = clear the latch
  TCCR2A = _BV(COM2A1) | _BV(WGM21) | _BV(WGM20);       // Timer2 fast PWM on D11 = current-trip reference
  TCCR2B = _BV(CS20);                                   // 62.5 kHz
  setTrip(1.0);
  delay(50);                                            // let both RC filters (10 ms) settle before arming the trip
  attachInterrupt(digitalPinToInterrupt(PIN_TRIP), hwTrip, FALLING);
  wdt_enable(WDTO_60MS);                                // hang -> reset -> D8 pull-down = OFF
}

void control();

void loop() {
  wdt_reset();
  static uint32_t t0 = 0;
  if (micros() - t0 >= 1000) {                           // fixed 1 kHz control loop
    t0 += 1000;
    control();
    uiTick();
    return;
  }
  if (micros() - t0 < 800) oledService();                // idle time: feed the display (each job <= ~150 us)
}

void control() {

  float vin  = rd(A3) * K_VIN;
  float iout = rd(A1) * A_PER_V;
  float vint = rd(A0) * K_VOUT;                         // internal rail (converter side of the cutoff)
  float vout = vint - iout * R_PATH;                    // estimate at the binding posts
  serialService(vin, vout, iout);
  static uint8_t df = 0;
  if (++df >= 10) { df = 0; dispV += (vout - dispV) * 0.25; dispI += (iout - dispI) * 0.25; dispVin += (vin - dispVin) * 0.25; }  // ~35 ms
  static uint8_t n = 0;
  if (++n >= 100) { n = 0;                              // temperature every 100 ms (log() is slow)
    float r = rd(A2) / VREF;  float rNtc = 10000.0 * r / (1.0 - r);
    tC = 1.0 / (log(rNtc / 10000.0) / 3950.0 + 1.0 / 298.15) - 273.15;
    digitalWrite(PIN_FAN, tC > T_FAN);
  }

  // ---- current limit: user limit, 70 W power limit, thermal derating ----
  float iLim = min(min(iSet, I_MAX), P_MAX / max(vout, 1.0));
  if (tC > T_DERATE) iLim *= 0.5;
  setTrip(min(iLim * 1.25 + 0.2, TRIP_MAX));            // hardware trip follows the limit (acts within a PWM cycle)

  // ---- OVP reference: raise at once, lower only as fast as the rail really falls ----
  float vTarget = outOn ? constrain(vSet, 0, V_MAX) : 0.0;
  if (!outOn || fault) setOvp(0);                       // OFF: ref 0 -> comparator clears latch -> bleeder on
  else { float want = vTarget * (1 + OVP_MARGIN) + OVP_OFFS; setOvp(max(want, min(ovpV, vint + OVP_OFFS))); }

  // ---- over-voltage seen by the hardware while connected -> latched OVP fault ----
  if (connected && !latchQ()) { disconnect(); driverOff(); fault = true; ovpTrip = true; outOn = false; }

  if (fault || tC > T_OFF || vin > VIN_OVP || vin < VIN_UVLO) {
    driverOff(); disconnect(); integ = ccTrim = 0; vRamp = max(vint, 0.0);   // restart soft from present rail
    if (fault && digitalRead(PIN_BTN) == LOW && digitalRead(PIN_TRIP) == HIGH) fault = ovpTrip = false;
    return;                                             // latched until button + trip line clear
  }
  if (!outOn) disconnect();

  // ---- set-point ramps: up 0.5 V/ms (soft-start), down 1 V/ms ----
  float up = (iout > 0.9 * iLim) ? 0.0 : 0.5;          // near the current limit: stop ramping up
  vRamp += constrain(vTarget - vRamp, -1.0, up);

  // ---- reconnect interlock: connect only when the rail has settled at the target and OVP is clear ----
  if (outOn && !connected && vRamp == vTarget && fabs(vint - vTarget) < 0.3 + 0.02 * vTarget) {
    static uint8_t settle = 0;
    if (++settle >= 20 && ovpOk()) {                    // 20 ms steady
      PORTB |= _BV(PB5); delayMicroseconds(2); PORTB &= ~_BV(PB5);   // ARM edge -> latch Q = 1 (if OVP_N high)
      if (latchQ()) { PORTB |= _BV(PB4); connected = true; }          // OUT_EN: LTC7001 turns Q5 on slowly
      settle = 0;
    }
  }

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
