# v8 DRAFT (UNREVIEWED) - single source of truth for the v8 board: parts, footprints, values, pad->net maps.
# Pin conventions: TO-220 MOSFET 1=G 2=D 3=S; LM7805 1=IN 2=GND 3=OUT; diode pad1=K pad2=A; CP pad1=+.
# INA281 SOT-23-5 (ASSUMED, VERIFY): 1=OUT 2=GND 3=VS 4=IN- 5=IN+.
# LTC7001 MSOP-10+EP (ASSUMED, VERIFY ALL PINS): 1=VIN 2=NC 3=VCC 4=INP 5=GND 6=TS 7=TGDN 8=TGUP 9=NC 10=BST 11=EP(GND).
# 74HC74 DIP-14: 1=/CLR1 2=D1 3=CLK1 4=/PRE1 5=Q1 6=/Q1 7=GND 8=/Q2 9=Q2 10=/PRE2 11=CLK2 12=D2 13=/CLR2 14=VCC.  2N7000 TO-92: 1=S 2=G 3=D.  LM4040 TO-92: 1=K 2=A (VERIFY vs datasheet).
F = dict(
 R="Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
 R1W="Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal",
 R2W="Resistor_THT:R_Axial_DIN0617_L17.0mm_D6.0mm_P20.32mm_Horizontal",
 RSH="Resistor_THT:R_Axial_DIN0617_L17.0mm_D6.0mm_P25.40mm_Horizontal",
 C="Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
 CR="Capacitor_THT:C_Rect_L7.2mm_W5.5mm_P5.00mm_FKS2_FKP2_MKS2_MKP2",
 CP18="Capacitor_THT:CP_Radial_D18.0mm_P7.50mm",
 CP12="Capacitor_THT:CP_Radial_D12.5mm_P5.00mm",
 CP5="Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
 TO220="Package_TO_SOT_THT:TO-220-3_Vertical",
 TO92="Package_TO_SOT_THT:TO-92_Inline_Wide",
 DIP8="Package_DIP:DIP-8_W7.62mm", DIP14="Package_DIP:DIP-14_W7.62mm",
 SOT235="Package_TO_SOT_SMD:SOT-23-5",
 DO41="Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal",
 DO35="Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal",
 DO201="Diode_THT:D_DO-201AD_P15.24mm_Horizontal",
 DO201E="Diode_THT:D_DO-201AE_P15.24mm_Horizontal",
 FUSE="Fuse:Fuseholder_Clip-5x20mm_Littelfuse_100_Inline_P20.50x4.60mm_D1.30mm_Horizontal",
 PTC="Fuse:Fuse_Bourns_MF-RG300",
 TB2="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
 H2="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
 H7="Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical",
 POT="Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical",
 L="Inductor_THT:L_Toroid_Vertical_L33.0mm_W17.8mm_P12.70mm_Pulse_KM-5",
 NANO="Module:Arduino_Nano",
 TIE="NetTie:NetTie-2_SMD_Pad0.5mm",
 MH="MountingHole:MountingHole_3.2mm_M3",
 MSOP="Package_SO:MSOP-10-1EP_3x3mm_P0.5mm_EP1.68x1.88mm_ThermalVias",
 R5W="Resistor_THT:R_Axial_Power_L20.0mm_W6.4mm_P5.08mm_Vertical",
)

P = []   # (ref, fpkey, value, {pad: net})
def add(ref, fp, val, pads): P.append((ref, fp, val, pads))
def two(ref, fp, val, a, b): add(ref, fp, val, {'1': a, '2': b})

# ---------- input, Vin sense, aux rails ----------
two('J1', 'TB2', '42V IN', 'VIN_RAW', 'PGND')
two('F1', 'FUSE', '3.15A T', 'VIN_RAW', '+42V')
two('D2', 'DO201E', '1.5KE51A', '+42V', 'PGND')
two('C1', 'CP18', '470u/100V', '+42V', 'PGND')
two('C2', 'CR', '2.2u/100V', '+42V', 'PGND')
two('C8', 'CR', '2.2u/100V', '+42V', 'PGND')
two('R1', 'R', '330k 1%', '+42V', 'ADC_VIN')
two('R2', 'R', '18k 1%', 'ADC_VIN', 'AGND')
two('C9', 'C', '10n', 'ADC_VIN', 'AGND')
two('J3', 'H2', 'AUX IN (to 80-100V buck module)', '+42V', 'PGND')
two('J4', 'H2', 'AUX OUT (12V from module)', '+12V', 'PGND')
add('U2', 'TO220', 'LM7805', {'1': '+12V', '2': 'AGND', '3': '+5V'})
two('C10', 'CP5', '10u/25V', '+12V', 'AGND')
two('C11', 'C', '100n', '+12V', 'AGND')
two('C12', 'CP5', '10u/25V', '+5V', 'AGND')
two('C13', 'C', '100n', '+5V', 'AGND')
# ---------- power stage ----------
add('U3', 'DIP8', 'IR2104', {'1': '+12V', '2': 'PWM', '3': 'SD_CTRL', '4': 'PGND', '5': 'LO', '6': 'SW', '7': 'HO', '8': 'VB'})
two('D1', 'DO41', 'UF4007', 'VB', '+12V')
two('C3', 'C', '1u/25V X7R (MLCC, 5mm)', 'VB', 'SW')
two('C14', 'CR', '1u/25V', '+12V', 'PGND')
two('C15', 'C', '100n', '+12V', 'PGND')
two('R3', 'R', '10R', 'HO', 'G1')
two('R4', 'R', '10R', 'LO', 'G2')
add('Q1', 'TO220', 'IRF540N', {'1': 'G1', '2': '+42V', '3': 'SW'})
add('Q2', 'TO220', 'IRF540N', {'1': 'G2', '2': 'SW', '3': 'PGND'})
two('R7', 'R', '10k', 'G1', 'SW')
two('R8', 'R', '10k', 'G2', 'PGND')
two('D4', 'DO35', '18V Zener', 'G1', 'SW')
two('D5', 'DO35', '18V Zener', 'G2', 'PGND')
two('R6', 'R', '6R8 0.5W (0207 size)', 'SW', 'SNB')
two('C4', 'C', '1n5/100V C0G', 'SNB', 'PGND')
two('L1', 'L', '470uH 6A', 'SW', 'VOUT')
two('C5', 'CP12', '470u/50V', 'VOUT', 'PGND')
two('C6', 'CP12', '470u/50V', 'VOUT', 'PGND')
two('C7', 'CR', '10u/50V X7R', 'VOUT', 'PGND')
two('R5', 'R2W', '3k3 2W', 'VOUT', 'PGND')
# ---------- v8: high-side shunt -> output cutoff FET -> fuse -> binding posts ----------
# VOUT (caps) -> R9 shunt -> VSH -> Q5 (D=VSH, S=VCUT; body diode blocks converter->output) -> F2 -> OUTP
two('R9', 'RSH', '0R02 3W', 'VOUT', 'VSH')
add('Q5', 'TO220', 'IRF540N (output cutoff)', {'1': 'G5', '2': 'VSH', '3': 'VCUT'})
two('F2', 'FUSE', '4A', 'VCUT', 'OUTP')
two('D3', 'DO201', 'SR5100', 'OUTP', 'PGND')          # reverse-polarity clamp across the output (K=OUTP)
two('J2', 'TB2', 'OUT', 'OUTP', 'PGND')               # OUT- is plain PGND now (no shunt in the return)
# ---------- high-side current sense: INA281A1, Kelvin taps at the shunt pads ----------
two('NT2', 'TIE', 'Kelvin + (at R9 pad 1)', 'VOUT', 'ISNS_P')
two('NT3', 'TIE', 'Kelvin - (at R9 pad 2)', 'VSH', 'ISNS_N')
two('R10', 'R', '10R', 'ISNS_P', 'INA_INP')
two('R28', 'R', '10R', 'ISNS_N', 'INA_INN')
add('U5', 'SOT235', 'INA281A1 (pins VERIFY)', {'1': 'INA_OUT', '2': 'AGND', '3': '+5V', '4': 'INA_INN', '5': 'INA_INP'})
two('C16', 'C', '100n', '+5V', 'AGND')
# ---------- cutoff driver: LTC7001 from +12V, INP = LATCH_Q AND OUT_EN (74HC08 gate 2) ----------
add('U10', 'MSOP', 'LTC7001 (pins VERIFY)', {'1': '+42V', '3': '+12V', '4': 'CUT_IN', '5': 'PGND', '6': 'VCUT',
                                              '7': 'TGDN', '8': 'TGUP', '10': 'BST5', '11': 'PGND'})
two('C27', 'C', '100n/25V', 'BST5', 'VCUT')
two('C28', 'C', '1u/25V', '+12V', 'PGND')
two('C29', 'C', '100n/100V', '+42V', 'PGND')
two('R42', 'R', '4k7 (slow turn-on)', 'TGUP', 'G5')
two('R43', 'R', '10R (fast turn-off)', 'TGDN', 'G5')
two('C30', 'CR', '47n/50V (soft start)', 'G5', 'VCUT')
two('D8', 'DO35', '15V Zener', 'G5', 'VCUT')
two('R44', 'R', '100k', 'G5', 'VCUT')
# ---------- OVP comparator (U8A): trips when VOUT/16 > reference from Nano D10 PWM (fails to 0 V = tripped) ----------
two('R29', 'R', '150k 1%', 'VOUT', 'OVP_SNS')
two('R30', 'R', '10k 1%', 'OVP_SNS', 'AGND')
two('C24', 'C', '1n', 'OVP_SNS', 'AGND')
two('R31', 'R', '10k', 'OVP_PWM', 'OVP_RF')
two('C25', 'CP5', '1u', 'OVP_RF', 'AGND')
two('R32', 'R', '1M', 'OVP_RF', 'AGND')
two('R33', 'R', '10k', 'OVP_RF', 'OVP_REFH')
two('R34', 'R', '10M', 'OVP_N', 'OVP_REFH')
two('R35', 'R', '4k7', '+5V', 'OVP_N')
add('U8', 'DIP8', 'LM393 (OVP)', {'1': 'OVP_N', '2': 'OVP_SNS', '3': 'OVP_REFH', '4': 'AGND', '5': 'AGND', '6': '+5V', '8': '+5V'})
two('C31', 'C', '100n', '+5V', 'AGND')
# ---------- connect latch: ARM rising edge sets Q; OVP_N low clears it and holds it clear ----------
add('U9', 'DIP14', '74HC74', {'1': 'OVP_N', '2': '+5V', '3': 'ARM', '4': '+5V', '5': 'LATCH_Q', '6': 'LATCH_QN', '7': 'AGND',
                              '10': '+5V', '11': 'AGND', '12': 'AGND', '13': '+5V', '14': '+5V'})
two('C32', 'C', '100n', '+5V', 'AGND')
two('R40', 'R', '10k', 'OUT_EN', 'AGND')
two('R41', 'R', '10k', 'ARM', 'AGND')
# ---------- switched bleeder on the converter side (~0.45 s time constant on 940 uF) ----------
add('Q6', 'TO92', '2N7000 (bleeder)', {'1': 'PGND', '2': 'BLD_G', '3': 'BLD_D'})
two('R36', 'R', '100R', 'LATCH_QN', 'BLD_G')
two('R37', 'R5W', '470R 5W', 'VOUT', 'BLD_D')
# ---------- current sense filters ----------
two('R11', 'R', '100R', 'INA_OUT', 'CMP_IN')
two('C17', 'C', '1n', 'CMP_IN', 'AGND')
two('R12', 'R', '1k', 'INA_OUT', 'ADC_I')
two('C18', 'C', '10n', 'ADC_I', 'AGND')
# ---------- reference + Vout sense ----------
two('R13', 'R', '1k', '+5V', 'VREF')
add('U4', 'TO92', 'LM4040-2.5', {'1': 'VREF', '2': 'AGND', '3': 'NC_U4'})
two('C19', 'CP5', '10u', 'VREF', 'AGND')
two('R14', 'R', '150k 1%', 'VOUT', 'ADC_V')
two('R15', 'R', '10k 1%', 'ADC_V', 'AGND')
two('C20', 'C', '100n', 'ADC_V', 'AGND')
# ---------- OCP comparator + brake ----------
add('U6', 'DIP8', 'LM393', {'1': 'TRIP', '2': 'CMP_IN', '3': 'CMP_REF', '4': 'AGND', '5': 'ADC_VIN', '6': 'BRK_REF', '7': 'BRK_G', '8': '+5V'})
two('C21', 'C', '100n', '+5V', 'AGND')
# v8: RV1 pot replaced by a PWM-DAC from Nano D11 (fails to 0 V = trip asserted = PWM off)
two('R38', 'R', '10k', 'ILIM_PWM', 'POT_W')
two('C26', 'CP5', '1u', 'POT_W', 'AGND')
two('R39', 'R', '1M', 'POT_W', 'AGND')
two('R16', 'R', '10k', 'POT_W', 'CMP_REF')
two('R17', 'R', '1M', 'CMP_REF', 'TRIP')
two('R18', 'R', '4k7', '+5V', 'TRIP')
two('R19', 'R', '1k', 'VREF', 'BRK_REF')
two('R20', 'R', '20k', 'BRK_REF', 'AGND')
two('R21', 'R', '10M', 'BRK_G', 'ADC_VIN')
two('R22', 'R', '4k7', '+12V', 'BRK_G')
add('Q3', 'TO220', 'IRF540N (brake)', {'1': 'BRK_G', '2': 'BRK_D', '3': 'PGND'})
two('R23', 'R', '10k', 'BRK_G', 'PGND')
two('F3', 'PTC', 'PTC 60V/0.3A', '+42V', 'BRK_P')
two('J5', 'TB2', 'BRAKE RES 47R/10W', 'BRK_P', 'BRK_D')
# ---------- logic ----------
add('U7', 'DIP14', '74HC08', {'1': 'TRIP', '2': 'MCU_SD', '3': 'SD_CTRL', '4': 'LATCH_Q', '5': 'OUT_EN', '6': 'CUT_IN', '7': 'AGND',
                              '9': 'AGND', '10': 'AGND', '12': 'AGND', '13': 'AGND', '14': '+5V'})
two('C22', 'C', '100n', '+5V', 'AGND')
two('R24', 'R', '10k', 'MCU_SD', 'AGND')
two('R25', 'R', '10k', 'SD_CTRL', 'AGND')
# ---------- MCU ----------
add('A1', 'NANO', 'Arduino Nano', {'4': 'AGND', '29': 'AGND', '27': '+5V', '18': 'VREF', '19': 'ADC_V', '20': 'ADC_I',
    '21': 'TEMP', '22': 'ADC_VIN', '5': 'TRIP', '7': 'BTN', '8': 'FAN_PWM', '11': 'MCU_SD', '12': 'PWM',
    '23': 'SDA', '24': 'SCL', '13': 'OVP_PWM', '14': 'ILIM_PWM', '15': 'OUT_EN', '16': 'ARM', '25': 'LATCH_Q', '26': 'OVP_N', '6': 'ENC_A', '9': 'ENC_B', '10': 'ENC_SW'})
# ---------- temperature, fan, UI ----------
two('J6', 'H2', 'NTC 10k B3950', 'TEMP', 'AGND')
two('R26', 'R', '10k 1%', 'VREF', 'TEMP')
two('C23', 'C', '100n', 'TEMP', 'AGND')
two('J7', 'H2', 'FAN 12V', '+12V', 'FAN_D')
add('Q4', 'TO92', '2N7000', {'1': 'PGND', '2': 'FAN_G', '3': 'FAN_D'})
two('R27', 'R', '100R', 'FAN_PWM', 'FAN_G')
two('D7', 'DO35', '1N4148', '+12V', 'FAN_D')
two('J8', 'H2', 'RESET BTN', 'BTN', 'AGND')
add('J9', 'H7', 'UI: 5V GND SDA SCL ENC_A ENC_B ENC_SW', {'1': '+5V', '2': 'AGND', '3': 'SDA', '4': 'SCL', '5': 'ENC_A', '6': 'ENC_B', '7': 'ENC_SW'})
two('NT1', 'R', '0R wire link = STAR POINT (AGND-PGND)', 'AGND', 'PGND')
for i in range(1, 5): add(f'H{i}', 'MH', 'M3', {})

POWER = {'VIN_RAW', '+42V', 'SW', 'VOUT', 'VSH', 'VCUT', 'OUTP', 'PGND', 'BRK_D', 'BRK_P'}
MID = {'+12V', 'HO', 'LO', 'G1', 'G2', 'VB', 'SNB', '+5V', 'AGND', 'FAN_D', 'BLD_D'}
