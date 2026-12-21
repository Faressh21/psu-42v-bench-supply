# Make the simulation build from the production sketch: only adds instrumentation + simavr workarounds.
import sys
s = '#include <Arduino.h>\n' + open('psu_v7_3/psu_v7_3.ino').read()
open('psu_v73.cpp', 'w').write(s)
def rep(a, b):
    global s
    assert a in s, a
    s = s.replace(a, b, 1)
rep("float vSet = 0, iSet = 1.0;", "volatile float vSet = 0, iSet = 1.0;  volatile uint32_t simLoops = 0; volatile uint16_t simCtlMax = 0;"
    " volatile uint32_t sim_sum = 0, sim_cnt = 0, sim_over = 0; volatile uint16_t sim_oledMax = 0, sim_ctlOnly = 0, sim_stepMax[4];")
rep("  if (micros() - t0 >= 1000) {                           // fixed 1 kHz control loop\n    t0 += 1000;\n",
    "  static bool wasCtl = false;\n  if (wasCtl) { uint16_t b = micros() - t0; if (b > simCtlMax) simCtlMax = b; sim_sum += b; sim_cnt++; if (b > 950) sim_over++; wasCtl = false; }\n"
    "  if (micros() - t0 >= 1000) {                           // fixed 1 kHz control loop\n    t0 += 1000;\n    wasCtl = true; simLoops++;\n")
rep("    control();\n    uiTick();\n", "    { uint16_t c0 = micros(); control(); uint16_t c1 = micros(); uiTick(); uint16_t c2 = micros();"
    " if ((uint16_t)(c1 - c0) > sim_stepMax[0]) sim_stepMax[0] = c1 - c0; if ((uint16_t)(c2 - c1) > sim_stepMax[1]) sim_stepMax[1] = c2 - c1; }\n")
rep("  serialService(vin, vout, iout);\n", "  { uint16_t s0 = micros(); serialService(vin, vout, iout); uint16_t s1 = micros() - s0; if (s1 > sim_stepMax[2]) sim_stepMax[2] = s1; }\n")
rep("  if (micros() - t0 < 800) oledService();", "  if (micros() - t0 < 800) { uint16_t o0 = micros(); oledService(); uint16_t o1 = micros() - o0; if (o1 > sim_oledMax) sim_oledMax = o1; }")
rep("  TWCR = _BV(TWEN);\n}", "  TWAR = 0xFE;  /* SIM ONLY: simavr 1.6 runs master mode only when TWAR != 0 */\n  TWCR = _BV(TWEN);\n}")
open('sim_v73.cpp', 'w').write(s)
