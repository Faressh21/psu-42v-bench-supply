// Firmware-in-the-loop simulation: real AVR binary (simavr) + averaged synchronous-buck plant model.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sim_avr.h>
#include <sim_elf.h>
#include <avr_ioport.h>
#include <avr_adc.h>
#include <avr_twi.h>
static uint16_t sym(const char *nmfile, const char *name);

// ---------------- plant parameters (from BOM v7.0) ----------------
#define L1      470e-6
#define RL      0.06      // inductor DCR
#define RDS     0.07      // hot Rds(on)
#define COUT    940e-6
#define RBLEED  3300.0
#define CIN     470e-6
#define RSH     0.02
#define TP      32e-6     // PWM period
#define TDEAD   0.52e-6
#define DT      0.5e-6    // plant step = 8 CPU cycles

typedef struct {
  double vcin, iL, vc;            // states
  double fA0, fA1, fA3, ina, fast;// filter states
  int comp;                       // LM393 A output (1 = normal / high)
  double compT;                   // time condition held
  int brake;                      // LM393 B -> Q3
  double t;
  // scenario inputs
  double vcharger, ichg_max, rload, tempC;
  int button, encA, encB, encSW;
  // logging
  double vin_max, iL_min, iL_max, ebrake, etvs, iload_max;
  int trips;
} plant_t;

static avr_t *avr;
static avr_irq_t *adc_irq[8], *pd2, *pd4, *pd3, *pd6, *pd7;
static uint16_t a_vset, a_iset, a_loops, a_fault, a_ctl, a_sum, a_cnt, a_over;   // RAM addresses
static double last_mv[8];

static double ntcV(double T) { double r = 1e4 * exp(3950 * (1 / (T + 273.15) - 1 / 298.15)); return 2.5 * r / (r + 1e4); }
static void setF(uint16_t a, float v) { memcpy(&avr->data[a], &v, 4); }
static float getF(uint16_t a) { float v; memcpy(&v, &avr->data[a], 4); return v; }
static uint32_t getU32(uint16_t a) { uint32_t v; memcpy(&v, &avr->data[a], 4); return v; }

static void adc_set(int ch, double volts) {
  double mv = volts * 1000.0; if (mv < 0) mv = 0; if (mv > 5000) mv = 5000;
  if (fabs(mv - last_mv[ch]) > 0.3) { last_mv[ch] = mv; avr_raise_irq(adc_irq[ch], (uint32_t)mv); }
}

static void plant_step(plant_t *p) {
  const double dt = DT;
  int sd_en   = (avr->data[0x25] & 1) && (avr->data[0x24] & 1);   // PORTB0 & DDRB0 (D8)
  int sd_ctrl = sd_en && p->comp;                                 // 74HC08
  uint16_t ocr = avr->data[0x88] | (avr->data[0x89] << 8);
  int com = avr->data[0x80] & 0x80;                               // COM1A1

  double iload = p->vc / (p->rload + RSH);
  double vsw, iin;
  if (sd_ctrl) {
    double ton = com ? (ocr + 1) * 62.5e-9 : 0;                  // fast PWM: OCR=0 still gives 1 tick
    double teff = p->iL >= 0 ? fmax(0, ton - TDEAD) : fmin(TP, ton + TDEAD);
    double D = teff / TP;
    vsw = D * p->vcin - (1 - D) * p->iL * RDS;
    iin = D * p->iL;
    double diL = (vsw - p->iL * RL - p->vc) / L1;
    p->iL += diL * dt;
  } else {                                                        // both MOSFETs off: body diodes only
    if (p->iL > 1e-6) { vsw = -0.7; iin = 0; }
    else if (p->iL < -1e-6) { vsw = p->vcin + 0.7; iin = p->iL; }
    else { if (p->vc > p->vcin + 0.7) { vsw = p->vcin + 0.7; iin = 0; } else { vsw = p->vc; iin = 0; p->iL = 0; } }
    double old = p->iL;
    p->iL += (vsw - p->iL * RL - p->vc) / L1 * dt;
    if ((old > 0 && p->iL < 0) || (old < 0 && p->iL > 0)) p->iL = 0;   // diode stops conducting
  }
  p->vc += (p->iL - iload - p->vc / RBLEED) / COUT * dt;

  double ich = fmin(p->ichg_max, fmax(0, (p->vcharger - p->vcin) / 0.15));   // charger cannot sink
  double itvs = p->vcin > 48.5 ? (p->vcin - 48.5) / 0.5 : 0;
  double vsense_in = p->vcin * 18.0 / 348.0;
  p->fA3 += (vsense_in - p->fA3) * (1 - exp(-dt / 0.17e-3));
  if (!p->brake && p->fA3 > 2.381) p->brake = 1;
  if (p->brake && p->fA3 < 2.381 * 45.6 / 46.0) p->brake = 0;
  double ibr = p->brake ? p->vcin / 47.0 : 0;
  double iaux = 1.5 / fmax(p->vcin, 5);
  p->vcin += (ich - iin - itvs - ibr - iaux) / CIN * dt;
  p->ebrake += ibr * p->vcin * dt; p->etvs += itvs * p->vcin * dt;

  // current sensing: shunt carries load current (unidirectional INA180, clamps at 0)
  double vina = fmin(4.9, fmax(0, iload * RSH * 20));
  p->ina += (vina - p->ina) * (1 - exp(-dt / 0.45e-6));
  p->fast += (p->ina - p->fast) * (1 - exp(-dt / 0.1e-6));
  p->fA1 += (p->ina - p->fA1) * (1 - exp(-dt / 10e-6));
  double thr = p->comp ? 1.444 : 1.384;
  int want = p->fast < thr;                                       // output high = normal
  if (want != p->comp) { p->compT += dt; if (p->compT >= 1.0e-6) { p->comp = want; p->compT = 0; if (!want) p->trips++;
      avr_raise_irq(pd2, p->comp); } } else p->compT = 0;
  p->fA0 += (p->vc / 16.0 - p->fA0) * (1 - exp(-dt / 0.94e-3));

  if (!p->button && (avr->data[0x29] & 0x10)) avr_raise_irq(pd4, 0);
  if (p->button && !(avr->data[0x29] & 0x10)) avr_raise_irq(pd4, 1);
  { static int last = -1; int v = (p->encA ? 0x08 : 0) | (p->encB ? 0x40 : 0) | (p->encSW ? 0x80 : 0);
    if (v != last) { avr_ioport_external_t e = { .name = 'D', .mask = 0xC8, .value = v };   /* pins driven by the harness: */
      avr_ioctl(avr, AVR_IOCTL_IOPORT_SET_EXTERNAL('D'), &e); last = v; } }                 /* pull-ups must not override them */
  if (!!(avr->data[0x29] & 0x08) != p->encA) avr_raise_irq(pd3, p->encA);
  if (!!(avr->data[0x29] & 0x40) != p->encB) avr_raise_irq(pd6, p->encB);
  if (!!(avr->data[0x29] & 0x80) != p->encSW) avr_raise_irq(pd7, p->encSW);
  adc_set(0, p->fA0); adc_set(1, p->fA1); adc_set(2, ntcV(p->tempC)); adc_set(3, p->fA3);
  if (p->vcin > p->vin_max) p->vin_max = p->vcin;
  if (p->iL < p->iL_min) p->iL_min = p->iL;
  if (p->iL > p->iL_max) p->iL_max = p->iL;
  if (iload > p->iload_max) p->iload_max = iload;
  p->t += dt;
}

// ---------------- SSD1306 at 0x3C: ACKs everything, keeps a copy of the display RAM ----------------
static uint8_t fb[1024], oArgB[4]; static int fbPtr, oSel, oN, oCtl, oArgs, oArgN, oCmd, oCol, oPage; static long oFrames, oBytes, oNack;
static avr_irq_t *oIrq;
static double knobT0; static int knobN, shot;   // UI scenario state
static void oled_hook(struct avr_irq_t *irq, uint32_t value, void *param) {
  avr_twi_msg_irq_t v; v.u.v = value; 
  if (v.u.twi.msg & TWI_COND_STOP) oSel = 0;
  if (v.u.twi.msg & TWI_COND_START) { oSel = 0; oN = 0; }
  /* simavr 1.6 master sends the address phase as a START message carrying the address */
  if ((v.u.twi.msg & (TWI_COND_ADDR | TWI_COND_START)) && v.u.twi.addr) {
    if ((v.u.twi.addr >> 1) == 0x3C && !(v.u.twi.addr & 1)) { oSel = 1; avr_raise_irq(oIrq + TWI_IRQ_INPUT, avr_twi_irq_msg(TWI_COND_ACK, v.u.twi.addr, 1)); }
    else oNack++;
  }
  if (oSel && (v.u.twi.msg & TWI_COND_WRITE)) {
    avr_raise_irq(oIrq + TWI_IRQ_INPUT, avr_twi_irq_msg(TWI_COND_ACK, 0x78, 1));
    uint8_t d = v.u.twi.data;
    if (oN++ == 0) { oCtl = d; oArgs = 0; return; }
    if (oCtl == 0x40) { fb[fbPtr++ & 1023] = d; oBytes++; return; }
    if (oArgs) {                                   // collecting command arguments
      oArgB[oArgN++] = d;
      if (oArgN == oArgs) { oArgs = 0;
        if (oCmd == 0x21) { oCol = oArgB[0] & 127; fbPtr = oPage * 128 + oCol; }
        if (oCmd == 0x22) { oPage = oArgB[0] & 7; fbPtr = oPage * 128 + oCol; oFrames++; } }
      return; }
    oCmd = d; oArgN = 0;
    switch (d) { case 0x21: case 0x22: oArgs = 2; break;
      case 0xD5: case 0xA8: case 0xD3: case 0x8D: case 0x20: case 0xDA: case 0x81: case 0xD9: case 0xDB: oArgs = 1; break; }
  }
}
static void oled_attach(void) {
  static const char *names[2] = { "oled.in", "oled.out" };
  oIrq = avr_alloc_irq(&avr->irq_pool, 0, 2, names);
  avr_irq_register_notify(oIrq + TWI_IRQ_OUTPUT, oled_hook, NULL);
  avr_connect_irq(avr_io_getirq(avr, AVR_IOCTL_TWI_GETIRQ(0), TWI_IRQ_OUTPUT), oIrq + TWI_IRQ_OUTPUT);
  avr_connect_irq(oIrq + TWI_IRQ_INPUT, avr_io_getirq(avr, AVR_IOCTL_TWI_GETIRQ(0), TWI_IRQ_INPUT));
}
static void oled_dump(const char *name) {
  FILE *f = fopen(name, "w"); fprintf(f, "P1\n128 64\n");
  for (int y = 0; y < 64; y++) { for (int x = 0; x < 128; x++) fprintf(f, "%d ", (fb[(y >> 3) * 128 + x] >> (y & 7)) & 1); fprintf(f, "\n"); }
  fclose(f);
}

// ---------------- scenarios ----------------
typedef void (*event_fn)(plant_t *, double t);
static FILE *csv;

static const char *nmG;
static plant_t run(const char *name, double T, double vc0, event_fn ev) {
  plant_t p = {0};
  p.vcin = 42; p.vc = vc0; p.comp = 1; p.vcharger = 42; p.ichg_max = 2.5; p.rload = 1e9; p.tempC = 30; p.button = 1; p.encA = p.encB = p.encSW = 1;
  p.fA0 = vc0 / 16; p.fA3 = 42 * 18.0 / 348; p.iL_min = 1e9; p.iL_max = -1e9;
  avr_reset(avr);
  memset(last_mv, 0, sizeof last_mv);
  for (int i = 0; i < 4; i++) last_mv[i] = -1;
  avr_raise_irq(pd2, 1); avr_raise_irq(pd4, 1); avr_raise_irq(pd3, 1); avr_raise_irq(pd6, 1); avr_raise_irq(pd7, 1);
  memset(fb, 0, sizeof fb); oFrames = oBytes = oNack = 0; shot = 0; knobN = 0;
  uint64_t next = avr->cycle + 8; double tlog = 0; uint32_t loops0 = 0; double tl0 = 0.05; int got0 = 0;
  while (p.t < T) {
    int st = avr_run(avr);
    if (st == cpu_Done || st == cpu_Crashed) { printf("CPU stopped (%d)\n", st); break; }
    while (avr->cycle >= next) {
      ev(&p, p.t);
      plant_step(&p); next += 8;
      if (!got0 && p.t >= tl0) { loops0 = getU32(a_loops); got0 = 1; }
      if (p.t >= tlog) { tlog += 0.25e-3;
        uint16_t ocr = avr->data[0x88] | (avr->data[0x89] << 8);
        fprintf(csv, "%s,%.5f,%.3f,%.3f,%.3f,%.3f,%d,%d,%d,%d,%d,%d\n", name, p.t, p.vc, p.iL, p.vc / (p.rload + RSH), p.vcin,
                ocr, (avr->data[0x25] & 1) && p.comp, p.brake, avr->data[a_fault], avr->data[0x29], getU32(a_loops)); }
    }
  }
  double rate = (getU32(a_loops) - loops0) / (p.t - tl0);
  printf("%-34s Vout=%6.2fV Iload=%5.2fA Vin_max=%5.1fV iL[min,max]=[%5.2f,%5.2f]A trips=%d fault=%d brakeE=%.2fJ tvsE=%.2fJ loop=%.0fHz ctlMax=%uus\n",
         name, p.vc - p.vc / (p.rload + RSH) * RSH, p.vc / (p.rload + RSH), p.vin_max, p.iL_min, p.iL_max, p.trips, avr->data[a_fault],
         p.ebrake, p.etvs, rate, a_ctl ? (unsigned)(avr->data[a_ctl] | avr->data[a_ctl + 1] << 8) : 0u);
  { uint16_t a = sym(nmG, "sim_tw"); if (a) { printf("   twsr seq:"); for (int i = 0; i < 16; i++) printf(" %02x", avr->data[a + i]); printf("\n"); } }
  { uint16_t a = sym(nmG, "sim_oledMax"), b = sym(nmG, "sim_ctlOnly"); if (a) printf("   max oledService %u us, max control+ui %u us\n", avr->data[a] | avr->data[a+1] << 8, avr->data[b] | avr->data[b+1] << 8);
    uint16_t m = sym(nmG, "sim_stepMax"); if (m) printf("   max control %u, uiTick %u, serial %u us\n", avr->data[m] | avr->data[m+1] << 8, avr->data[m+2] | avr->data[m+3] << 8, avr->data[m+4] | avr->data[m+5] << 8); }
  printf("   TWCR=%02x TWSR=%02x TWBR=%02x\n", avr->data[0xBC], avr->data[0xB9], avr->data[0xB8]);
  printf("   oled: %ld frames, %ld data bytes, %ld NACKs  vSet=%.2f iSet=%.3f\n", oFrames, oBytes, oNack, getF(a_vset), getF(a_iset));
  if (a_cnt && getU32(a_cnt)) printf("   control pass: avg %.0f us, max %u us, %u of %u passes > 700 us\n", (double)getU32(a_sum) / getU32(a_cnt),
      (unsigned)(avr->data[a_ctl] | avr->data[a_ctl + 1] << 8), getU32(a_over), getU32(a_cnt));
  return p;
}

// scenario event handlers
static void ev_start12(plant_t *p, double t) { if (t > 0.002 && t < 0.002 + DT) { setF(a_vset, 12); setF(a_iset, 3); p->rload = 6; } if (t > 0.25 && t < 0.25 + DT) p->rload = 1e9; if (t > 0.35 && t < 0.35 + DT) p->rload = 6; }
static void ev_down(plant_t *p, double t) { if (t > 0.002 && t < 0.002 + DT) { setF(a_vset, 36); setF(a_iset, 3); } if (t > 0.30 && t < 0.30 + DT) setF(a_vset, 5); }
static void ev_cc(plant_t *p, double t) { if (t > 0.002 && t < 0.002 + DT) { setF(a_vset, 20); setF(a_iset, 2); p->rload = 3; } }
static void ev_pwr(plant_t *p, double t) { if (t > 0.002 && t < 0.002 + DT) { setF(a_vset, 36); setF(a_iset, 3); p->rload = 12; } }
static void ev_short(plant_t *p, double t) { if (t > 0.002 && t < 0.002 + DT) { setF(a_vset, 20); setF(a_iset, 3); p->rload = 20; }
  if (t > 0.25 && t < 0.25 + DT) p->rload = 0.01;
  if (t > 0.30 && t < 0.30 + DT) p->rload = 20;
  p->button = !(t > 0.35 && t < 0.37); }
static void ev_prebias(plant_t *p, double t) { if (t > 0.002 && t < 0.002 + DT) { setF(a_vset, 20); setF(a_iset, 3); } }
static void ev_hot(plant_t *p, double t) { if (t > 0.002 && t < 0.002 + DT) { setF(a_vset, 12); setF(a_iset, 3); p->rload = 6; } if (t > 0.2 && t < 0.2 + DT) p->tempC = 90; }
static void ev_ovp(plant_t *p, double t) { if (t > 0.002 && t < 0.002 + DT) { setF(a_vset, 12); setF(a_iset, 3); p->rload = 6; } if (t > 0.2 && t < 0.2 + DT) p->vcharger = 47.5; }
static void ev_batt(plant_t *p, double t) { if (t > 0.002 && t < 0.002 + DT) { setF(a_vset, 12); setF(a_iset, 1); p->rload = 1e9; } }

// S10: real user flow on the knob. Encoder: one detent = 4 phases of 1 ms (A0,B0,A1,B1 = clockwise)
static void knob(plant_t *p, double t) {
  if (!knobN || t < knobT0) return;
  int k = (int)((t - knobT0) / 1e-3); int det = k / 4, ph = k % 4;
  if (det >= abs(knobN)) { p->encA = p->encB = 1; return; }
  int a = (ph == 0 || ph == 1) ? 0 : 1, b = (ph == 1 || ph == 2) ? 0 : 1;
  if (knobN > 0) { p->encA = a; p->encB = b; } else { p->encA = b; p->encB = a; }
}
static void ev_ui(plant_t *p, double t) {
  p->encSW = !((t > 0.05 && t < 0.85) ||                  // long press: output ON
               (t > 0.95 && t < 1.00) ||                  // short: edit V
               (t > 1.60 && t < 1.65) ||                  // short: edit I
               (t > 2.30 && t < 2.35));                   // short: done
  if (t > 1.05 && t < 1.05 + DT) { knobT0 = t; knobN = 50; }     // +50 x 0.1 V = 5.0 V
  if (t > 1.70 && t < 1.70 + DT) { knobT0 = t; knobN = -50; }    // -50 x 0.01 A: 1.0 -> 0.5 A
  knob(p, t);
  { static const double tp[] = {0.9, 1.04, 1.5, 1.69, 1.705, 1.72, 1.8, 1.95, 2.0, 2.2}; static int k;
    if (t < 0.01) k = 0;
    if (k < 10 && t > tp[k]) { printf("   t=%.3f vSet=%.3f iSet=%.4f\n", t, getF(a_vset), getF(a_iset)); k++; } }
  if (t > 1.45 && t < 1.45 + DT) p->rload = 10;           // 10 ohm: 5 V / 0.5 A (CV)
  if (t > 2.10 && t < 2.10 + DT) p->rload = 5;            // 5 ohm, limit 0.5 A -> CC 2.5 V
  if (shot == 0 && t > 1.40) { oled_dump("ui_edit_v.pbm"); shot = 1; }
  if (shot == 1 && t > 2.25) { oled_dump("ui_edit_i_cc.pbm"); shot = 2; }
  if (shot == 2 && t > 2.79) { oled_dump("ui_final.pbm"); shot = 3; }
}

static uint16_t sym(const char *nmfile, const char *name) {
  FILE *f = fopen(nmfile, "r"); char line[256]; unsigned long a; char ty, n[200];
  while (fgets(line, sizeof line, f)) if (sscanf(line, "%lx %c %199s", &a, &ty, n) == 3 && !strcmp(n, name)) { fclose(f); return a & 0xffff; }
  fclose(f); if (!strcmp(name, "simCtlMax") || !strncmp(name, "sim_", 4) || !strncmp(name, "oled", 4)) return 0;
  fprintf(stderr, "symbol %s not found\n", name); exit(1);
}

int main(int argc, char **argv) {
  const char *elf = argv[1], *nm = argv[2]; nmG = nm;
  elf_firmware_t f = {0};
  elf_read_firmware(elf, &f);
  f.frequency = 16000000; f.vcc = 5000; f.avcc = 5000; f.aref = 2500;
  avr = avr_make_mcu_by_name("atmega328p"); avr_init(avr); avr_load_firmware(avr, &f);
  avr->log = 0;
  for (int i = 0; i < 8; i++) adc_irq[i] = avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_ADC0 + i);
  pd2 = avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('D'), 2);
  pd4 = avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('D'), 4);
  pd3 = avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('D'), 3);
  pd6 = avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('D'), 6);
  pd7 = avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('D'), 7);
  oled_attach();
  a_vset = sym(nm, "vSet"); a_iset = sym(nm, "iSet"); a_loops = sym(nm, "simLoops"); a_fault = sym(nm, "fault"); a_ctl = sym(nm, "simCtlMax"); a_sum = sym(nm, "sim_sum"); a_cnt = sym(nm, "sim_cnt"); a_over = sym(nm, "sim_over");
  csv = fopen(argv[3], "w"); fprintf(csv, "scn,t,vout,iL,iload,vin,ocr,en,brake,fault,pind,pc\n");
  const char *only = argc > 4 ? argv[4] : "";
  struct { const char *n; double T, vc0; event_fn e; } S[] = {
    {"S1 start 12V-2A unload reload", 0.50, 0, ev_start12},
    {"S2 36V->5V step-down no load", 0.60, 0, ev_down},
    {"S3 CC 2A into 3ohm (set 20V)", 0.40, 0, ev_cc},
    {"S4 70W limit 36V into 12ohm", 0.40, 0, ev_pwr},
    {"S5 short at 20V release reset", 0.50, 0, ev_short},
    {"S6 pre-biased start (Cout@20V)", 0.30, 20, ev_prebias},
    {"S7 heatsink 90C", 0.35, 0, ev_hot},
    {"S8 charger rises to 47.5V", 0.35, 0, ev_ovp},
    {"S9 pre-biased 36V set 12V no load", 0.40, 36, ev_batt},
    {"S10 UI knob ON 5V 0.5A CC", 2.80, 0, ev_ui},
  };
  for (unsigned i = 0; i < sizeof S / sizeof S[0]; i++)
    if (!*only || strstr(S[i].n, only)) run(S[i].n, S[i].T, S[i].vc0, S[i].e);
  fclose(csv);
  return 0;
}
