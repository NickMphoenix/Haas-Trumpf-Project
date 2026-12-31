import pcbnew, sys
MM = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, bold=False, just=pcbnew.GR_TEXT_H_ALIGN_LEFT):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * 0.15))
    t.SetHorizJustify(just); t.SetBold(bold); b.Add(t)
C = pcbnew.GR_TEXT_H_ALIGN_CENTER
for x0, names in [(6, ['+24V', '0V']), (20, ['ESTOP', 'ESTOP']), (34, ['+24V', 'START', '0V']), (54, ['FIRE+', 'FIRE-']),
                  (68, ['PEDAL', 'NTC', 'RCS', '0V']), (94, ['LNL', '0VAC', '+24LG', '0VDC', 'SPV1', 'SPV2'])]:
    for i, n in enumerate(names): text(n, x0 + 5.08 * i, 16.0, 0.9, just=C)
text('HL CB1 <-> CLV adapter  v1.0   (SB replacement, bench/PLC)', 4, 72, 1.3, bold=True)
text('Haas-Trumpf-Project  2026  N. McQuiston  - not a Trumpf part', 4, 74.6, 0.9)
lines = ['SW3 FIRE CFG:  1+2 ON = FIRE pulls P_START to 0V (sink)',
         '               3+4 ON = FIRE drives P_START to +5V (source)',
         '               5 = P_START 10k pull-up   6 = 10k pull-down',
         '               7 = PEDAL 10k pull-up     8 = 10k pull-down',
         'SW1 = data bus 10k pull-downs, SW2 = 10k pull-ups (D0..D7)',
         '   never switch both ON for the same bit',
         'JP1 = CAN 120R termination (normally OPEN)',
         'K1 switches the supply 24VAC start (X18.8 -> X18.7)',
         'E-stop loop: supply X18.13 -> CB1 panel E-stop -> TB2 -> X18.4']
for i, s in enumerate(lines): text(s, 4, 78 + 2.1 * i, 0.9)
# GND pour, bottom layer
z = pcbnew.ZONE(b); z.SetLayer(pcbnew.B_Cu); z.SetNet(b.GetNetsByName()['GND'])
z.SetLocalClearance(MM(0.5)); z.SetMinThickness(MM(0.3))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(MM(0.5)); z.SetThermalReliefSpokeWidth(MM(0.6))
ol = z.Outline(); ol.NewOutline()
for x, y in [(0.5, 0.5), (159.5, 0.5), (159.5, 111.5), (0.5, 111.5)]: ol.Append(MM(x), MM(y))
b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()
print('unrouted', b.GetConnectivity().GetUnconnectedCount(True))
b.Save(sys.argv[2])
pcbnew.WriteDRCReport(b, sys.argv[2].replace('.kicad_pcb', '_drc.rpt'), pcbnew.EDA_UNITS_MILLIMETRES, True)
