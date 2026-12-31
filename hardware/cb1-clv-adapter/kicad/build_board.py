"""CB1 <-> CLV adapter board (replaces the SB for bench/PLC use). Builds an unrouted .kicad_pcb."""
import pcbnew, sys
L = '/usr/share/kicad/footprints/'
MM = pcbnew.FromMM
board = pcbnew.BOARD()
W, H = 160.0, 112.0

# ---- design rules / net classes
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(MM(0.35)); nc.SetClearance(MM(0.25)); nc.SetViaDiameter(MM(0.9)); nc.SetViaDrill(MM(0.45))
pw = pcbnew.NETCLASS('Power')
pw.SetTrackWidth(MM(0.9)); pw.SetClearance(MM(0.4)); pw.SetViaDiameter(MM(1.2)); pw.SetViaDrill(MM(0.6))
ds.m_NetSettings.m_NetClasses['Power'] = pw
POWER = {'+24V_IN','+24V_F','+24V','GND','AC24','AC0','NETZ_EIN','NA_1','NA_MID','NA_2','LNL','+24V_LG','0VDC','SPULE_V1','SPULE_V2','K1_COIL'}

nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
        if name in POWER: ds.m_NetSettings.m_NetClassPatternAssignments.append((name,'Power')) if hasattr(ds.m_NetSettings,'m_NetClassPatternAssignments') else None
    return nets[name]

def place(lib, fpname, ref, val, x, y, rot=0, pads=None, layer_back=False):
    fp = pcbnew.FootprintLoad(L + lib + '.pretty', fpname)
    if fp is None: sys.exit('missing footprint ' + fpname)
    fp.SetReference(ref); fp.SetValue(val)
    fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); fp.SetOrientationDegrees(rot)
    board.Add(fp)
    for p in fp.Pads():
        n = (pads or {}).get(p.GetNumber())
        if n: p.SetNet(net(n))
    return fp

# ---- J1: DB37 to CB1 cable (replaces SB X14)
GNDPINS = [3, 18, 21, 28, 30, 31, 32, 33, 36, 37]
j1 = {1:'CAN_H', 20:'CAN_L', 2:'CAN_GND', 22:'+24V', 14:'P_START', 13:'PULS_SCH',
      10:'OE_FUSS', 29:'OE_E', 11:'LATCH_RBS', 12:'LATCH_A', 9:'SERVO',
      5:'D7', 24:'D6', 6:'D5', 25:'D4', 7:'D3', 26:'D2', 8:'D1', 27:'D0',
      17:'NA_1', 19:'NA_MID', 16:'+24V', 35:'EIN_RUECK', 15:'TXD', 34:'RXD', 4:'U_NTC_ABS', 23:'U_RCS'}
for g in GNDPINS: j1[g] = 'GND'
place('Connector_Dsub', 'DSUB-37_Female_Horizontal_P2.77x2.84mm_EdgePinOffset9.90mm_Housed_MountingHolesOffset11.32mm',
      'J1', 'DB37 F  to CB1 (X14)', 86, H - 9.9, 0, {str(k): v for k, v in j1.items()})
# ---- J2: DB15 to supply cable (replaces SB X18)
j2 = {1:'CAN_H', 2:'CAN_L', 9:'CAN_GND', 10:'CAN_GND', 7:'NETZ_EIN', 8:'AC24', 15:'AC0',
      13:'NA_1', 4:'NA_2', 14:'LNL', 12:'+24V_LG', 11:'0VDC', 6:'SPULE_V1', 5:'SPULE_V2'}
place('Connector_Dsub', 'DSUB-15_Female_Horizontal_P2.77x2.84mm_EdgePinOffset9.90mm_Housed_MountingHolesOffset11.32mm',
      'J2', 'DB15 F  to supply (X18)', 148, H - 9.9, 0, {str(k): v for k, v in j2.items()})

# ---- terminal blocks along the top edge
TBY = 7.5
def tb(ref, val, x, names):
    n = len(names)
    place('TerminalBlock_Phoenix', f'TerminalBlock_Phoenix_MKDS-1,5-{n}-5.08_1x{n:02d}_P5.08mm_Horizontal',
          ref, val, x, TBY, 0, {str(i + 1): s for i, s in enumerate(names)})
tb('TB1', 'PWR 24VDC', 6, ['+24V_IN', 'GND'])
tb('TB2', 'E-STOP', 20, ['NA_MID', 'NA_2'])
tb('TB3', 'START', 34, ['+24V', 'START_IN', 'GND'])
tb('TB4', 'FIRE', 54, ['FIRE_P', 'FIRE_N'])
tb('TB5', 'PEDAL/ANALOG', 68, ['PULS_SCH', 'U_NTC_ABS', 'U_RCS', 'GND'])
tb('TB6', 'SUPPLY AUX', 94, ['LNL', 'AC0', '+24V_LG', '0VDC', 'SPULE_V1', 'SPULE_V2'])

R = ('Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal')
D41 = ('Diode_THT', 'D_DO-41_SOD81_P10.16mm_Horizontal')
D35 = ('Diode_THT', 'D_DO-35_SOD27_P7.62mm_Horizontal')
LED = ('LED_THT', 'LED_D3.0mm')
CD = ('Capacitor_THT', 'C_Disc_D5.0mm_W2.5mm_P5.00mm')

# ---- 24 V input: PTC + reverse-polarity diode, power LED
place('Fuse', 'Fuse_Bourns_MF-RHT100', 'F1', 'PTC 1.0A (MF-RHT100)', 6, 20, 0, {'1': '+24V_IN', '2': '+24V_F'})
place(*D41, 'D1', '1N4007', 4, 28, 0, {'1': '+24V', '2': '+24V_F'})          # pad1 = cathode
place(*R, 'R7', '4k7', 4, 34, 0, {'1': '+24V', '2': 'LED1_A'})
place(*LED, 'LED1', 'PWR grn', 18, 34, 0, {'2': 'LED1_A', '1': 'GND'})        # pad1 = cathode
# ---- +5 V regulator (78L05: 1 OUT, 2 GND, 3 IN)
place('Package_TO_SOT_THT', 'TO-92_Inline_Wide', 'U2', '78L05', 6, 44, 0, {'1': '+5V', '2': 'GND', '3': '+24V'})
place(*CD, 'C1', '330n', 4, 50, 0, {'1': '+24V', '2': 'GND'})
place(*CD, 'C2', '100n', 12, 50, 0, {'1': '+5V', '2': 'GND'})

# ---- START relay K1 (G5LE-1 24VDC: 1 COM, 2/5 coil, 3 NO, 4 NC)
place('Relay_THT', 'Relay_SPDT_Omron-G5LE-1', 'K1', 'G5LE-1 24VDC', 36, 24, 0,
      {'1': 'AC24', '3': 'NETZ_EIN', '2': 'K1_COIL', '5': 'GND'})
place(*D35, 'D2', '1N4148', 26, 48, 0, {'1': 'K1_COIL', '2': 'GND'})           # flyback
place(*D35, 'D3', '1N4148', 26, 52, 0, {'1': 'K1_COIL', '2': 'START_IN'})      # OR: external start
place(*D35, 'D4', '1N4148', 26, 56, 0, {'1': 'K1_COIL', '2': 'EIN_RUECK'})     # OR: CB1 panel ON key
place(*R, 'R8', '4k7', 26, 60, 0, {'1': 'K1_COIL', '2': 'LED2_A'})
place(*LED, 'LED2', 'START yel', 40, 60, 0, {'2': 'LED2_A', '1': 'GND'})

# ---- FIRE optocoupler U1 (PC817: 1 A, 2 K, 3 E, 4 C)
place('Package_DIP', 'DIP-4_W7.62mm', 'U1', 'PC817', 56, 22, 0, {'1': 'FIRE_B', '2': 'FIRE_N', '3': 'OPTO_E', '4': 'OPTO_C'})
place(*R, 'R1', '2k2', 54, 32, 0, {'1': 'FIRE_P', '2': 'FIRE_A'})
place(*D35, 'D5', '1N4148', 54, 38, 0, {'1': 'FIRE_A', '2': 'FIRE_N'})          # reverse protection (across LED3 + opto)
place(*LED, 'LED3', 'FIRE red', 54, 44, 0, {'2': 'FIRE_A', '1': 'FIRE_B'})   # in series with the opto LED
# SW3: fire/pedal configuration DIP (switch n = pad n <-> pad 17-n)
sw3 = [('OPTO_C', 'P_START'), ('OPTO_E', 'GND'), ('OPTO_C', '+5V'), ('OPTO_E', 'P_START'),
       ('P_START', 'PS_PU'), ('P_START', 'PS_PD'), ('PULS_SCH', 'PP_PU'), ('PULS_SCH', 'PP_PD')]
place('Button_Switch_THT', 'SW_DIP_SPSTx08_Slide_9.78x22.5mm_W7.62mm_P2.54mm', 'SW3', 'FIRE CFG', 72, 22, 0,
      {**{str(i + 1): a for i, (a, b) in enumerate(sw3)}, **{str(16 - i): b for i, (a, b) in enumerate(sw3)}})
for i, (r, a, b) in enumerate([('R2', 'PS_PU', '+5V'), ('R3', 'PS_PD', 'GND'), ('R4', 'PP_PU', '+5V'), ('R5', 'PP_PD', 'GND')]):
    place(*R, r, '10k', 84, 22 + 5 * i, 0, {'1': a, '2': b})

# ---- data bus pull networks, switchable
for ref, x, pre, com in [('SW1', 102, 'PD', 'GND'), ('SW2', 122, 'PU', '+5V')]:
    place('Button_Switch_THT', 'SW_DIP_SPSTx08_Slide_9.78x22.5mm_W7.62mm_P2.54mm', ref,
          'BUS PULL-DOWN' if pre == 'PD' else 'BUS PULL-UP', x, 22, 0,
          {**{str(i + 1): f'D{i}' for i in range(8)}, **{str(16 - i): f'{pre}{i}' for i in range(8)}})
place('Resistor_THT', 'R_Array_SIP9', 'RN1', '8x10k bussed', 100, 52, 0, {'1': 'GND', **{str(i + 2): f'PD{i}' for i in range(8)}})
place('Resistor_THT', 'R_Array_SIP9', 'RN2', '8x10k bussed', 125, 52, 0, {'1': '+5V', **{str(i + 2): f'PU{i}' for i in range(8)}})

# ---- logic analyser / service header J3 (2x10)
j3 = ['D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'OE_E', 'OE_FUSS', 'LATCH_RBS', 'LATCH_A', 'SERVO',
      'P_START', 'PULS_SCH', 'TXD', 'RXD', 'GND', 'GND', 'GND']
place('Connector_PinHeader_2.54mm', 'PinHeader_2x10_P2.54mm_Vertical', 'J3', 'BUS/LA', 62, 64, 90,
      {str(i + 1): s for i, s in enumerate(j3)})
# ---- CAN termination (open by default)
place('Connector_PinHeader_2.54mm', 'PinHeader_1x02_P2.54mm_Vertical', 'JP1', 'CAN TERM', 104, 88, 90, {'1': 'CAN_H', '2': 'CAN_T'})
place(*R, 'R6', '120R', 98, 94, 0, {'1': 'CAN_T', '2': 'CAN_L'})

for i, (x, y) in enumerate([(156, 5), (4, 106), (156, 84), (4, 66)]):
    place('MountingHole', 'MountingHole_3.2mm_M3', f'H{i+1}', 'M3', x, y)

# ---- outline
def seg(a, b):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1]))); s.SetEnd(pcbnew.VECTOR2I(MM(b[0]), MM(b[1])))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
pts = [(0, 0), (W, 0), (W, H), (0, H)]
for i in range(4): seg(pts[i], pts[(i + 1) % 4])

# net classes for power nets
for n, ni in nets.items():
    if n in POWER: ni.SetNetClass(pw)
board.BuildConnectivity()
board.Save('/home/claude/pcb/out/cb1_clv_adapter.kicad_pcb')
print('nets', len(nets), 'footprints', len(board.GetFootprints()))
