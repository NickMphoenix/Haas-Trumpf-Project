"""Generate a KiCad 7 schematic for the CB1<->CLV adapter from the routed board's pad nets."""
import pcbnew, re, uuid
SYM = '/usr/share/kicad/symbols/'
BOARD = '/home/claude/pcb/pkg/kicad/cb1_clv_adapter_v1.kicad_pcb'
OUT = '/home/claude/pcb/sch/cb1_clv_adapter_v1.kicad_sch'
PROJECT = 'cb1_clv_adapter_v1'
U = lambda: str(uuid.uuid4())
ROOT = U()

b = pcbnew.LoadBoard(BOARD)
pads, fps = {}, {}
for fp in b.GetFootprints():
    r = fp.GetReference(); fps[r] = fp
    pads[r] = {p.GetNumber(): p.GetNetname() for p in fp.Pads()}

def libsym(lib, name):
    s = open(SYM + lib + '.kicad_sym').read()
    i = s.find(f'(symbol "{name}"'); assert i >= 0, name
    d = 0
    for j in range(i, len(s)):
        if s[j] == '(': d += 1
        elif s[j] == ')':
            d -= 1
            if d == 0: break
    body = s[i:j + 1]
    pins = [(m.group(4), float(m.group(1)), float(m.group(2)), int(m.group(3)))
            for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]*)"', body, re.S)]
    return body.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1), pins

# ref -> (lib, symbol, x, y)   [mm, A2 sheet]
P = {}
def put(ref, lib, sym, x, y): P[ref] = (lib, sym, x, y)
# connectors
put('J1', 'Connector', 'DC37_Receptacle_MountingHoles', 70, 120)
put('J2', 'Connector', 'DA15_Receptacle_MountingHoles', 70, 280)
# power
for ref, x in [('TB1', 150), ('F1', 180), ('D1', 200), ('R7', 225), ('LED1', 245), ('U2', 280), ('C1', 305), ('C2', 325)]:
    lib, sym = {'TB1': ('Connector', 'Screw_Terminal_01x02'), 'F1': ('Device', 'Polyfuse'), 'D1': ('Device', 'D'),
                'R7': ('Device', 'R'), 'LED1': ('Device', 'LED'), 'U2': ('Regulator_Linear', 'MC78L05_TO92'),
                'C1': ('Device', 'C'), 'C2': ('Device', 'C')}[ref]
    put(ref, lib, sym, x, 60)
# start relay + E-stop
put('TB3', 'Connector', 'Screw_Terminal_01x03', 150, 140)
put('K1', 'Relay', 'G5LE-1', 200, 140)
for ref, x, lib, sym in [('D2', 235, 'Device', 'D'), ('D3', 255, 'Device', 'D'), ('D4', 275, 'Device', 'D'), ('R8', 300, 'Device', 'R'), ('LED2', 320, 'Device', 'LED')]:
    put(ref, lib, sym, x, 140)
put('TB2', 'Connector', 'Screw_Terminal_01x02', 360, 140)
# fire
put('TB4', 'Connector', 'Screw_Terminal_01x02', 150, 225)
for ref, x, lib, sym in [('R1', 175, 'Device', 'R'), ('LED3', 195, 'Device', 'LED'), ('D5', 215, 'Device', 'D')]:
    put(ref, lib, sym, x, 225)
put('U1', 'Isolator', 'PC817', 250, 225)
put('SW3', 'Switch', 'SW_DIP_x08', 300, 225)
for i, ref in enumerate(['R2', 'R3', 'R4', 'R5']): put(ref, 'Device', 'R', 340 + 20 * i, 225)
# bus pulls
put('SW1', 'Switch', 'SW_DIP_x08', 440, 70); put('RN1', 'Device', 'R_Network08', 510, 70)
put('SW2', 'Switch', 'SW_DIP_x08', 440, 140); put('RN2', 'Device', 'R_Network08', 510, 140)
# header, CAN term, aux terminals, holes
put('J3', 'Connector_Generic', 'Conn_02x10_Odd_Even', 450, 250)
put('JP1', 'Connector_Generic', 'Conn_01x02', 520, 230); put('R6', 'Device', 'R', 545, 230)
put('TB5', 'Connector', 'Screw_Terminal_01x04', 150, 320)
put('TB6', 'Connector', 'Screw_Terminal_01x06', 230, 320)
for i in range(4): put(f'H{i+1}', 'Mechanical', 'MountingHole', 480 + 15 * i, 330)
missing = set(fps) - set(P); assert not missing, missing

libs, out, labels, ncs = {}, [], [], []
for ref, (lib, sym, x, y) in P.items():
    key = f'{lib}:{sym}'
    if key not in libs: libs[key] = libsym(lib, sym)
    body, pins = libs[key]
    fp = fps[ref]
    fpid = f'{fp.GetFPID().GetLibNickname().wx_str()}:{fp.GetFPID().GetLibItemName().wx_str()}'
    val = fp.GetValue()
    top = max([py for _, _, py, _ in pins] + [2.54]); right = max([px for _, px, _, _ in pins] + [0])
    if any(r == 180 for *_, r in pins) or any(r == 270 for *_, r in pins):   # labels go right/up: put text above-left
        rx, ry, vy = x - 6, y - top - 14, y - top - 11.5
    else:                                                                    # text to the right
        rx, ry, vy = x + right + 3, y - 1.3, y + 1.3
    txt = f'''  (symbol (lib_id "{key}") (at {x} {y} 0) (unit 1)
    (in_bom {"no" if ref.startswith("H") else "yes"}) (on_board yes) (dnp no) (uuid {U()})
    (property "Reference" "{ref}" (at {rx} {ry} 0) (effects (font (size 1.27 1.27)) (justify left)))
    (property "Value" "{val}" (at {rx} {vy} 0) (effects (font (size 1.27 1.27)) (justify left)))
    (property "Footprint" "{fpid}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "~" (at {x} {y} 0) (effects (font (size 1.27 1.27)) hide))
'''
    for num, px, py, rot in pins: txt += f'    (pin "{num}" (uuid {U()}))\n'
    txt += f'''    (instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit 1))))
  )
'''
    out.append(txt)
    for num, px, py, rot in pins:
        X, Y = round(x + px, 2), round(y - py, 2)
        net = pads[ref].get(num, '')
        if not net:
            ncs.append(f'  (no_connect (at {X} {Y}) (uuid {U()}))\n'); continue
        ang = {0: 180, 180: 0, 90: 270, 270: 90}[rot]
        just = 'right' if ang in (180, 270) else 'left'
        labels.append(f'  (label "{net}" (at {X} {Y} {ang}) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {U()}))\n')

def note(s, x, y, size=1.6, bold=False):
    return f'  (text "{s}" (at {x} {y} 0) (effects (font (size {size} {size}){" bold" if bold else ""}) (justify left bottom)) (uuid {U()}))\n'
notes = [note('CB1 connector J1 (replaces SB X14)', 45, 62, 2.2, True),
         note('Supply connector J2 (replaces SB X18)', 45, 250, 2.2, True),
         note('24 V input, protection, +5 V', 140, 38, 2.2, True),
         note('START: K1 switches the supply 24 V AC (J2.8 -> J2.7). Coil from TB3 START or CB1 panel ON key (J1.16 -> J1.35)', 140, 115, 1.8, True),
         note('E-STOP loop: J2.13 -> CB1 panel E-stop (J1.17 -> J1.19) -> TB2 -> J2.4. Must be closed to start.', 140, 120, 1.6),
         note('FIRE: 24 V opto input -> P_START (J1.14)', 140, 195, 1.8, True),
         note('SW3: 1+2 = sink to 0 V, 3+4 = source +5 V (use 3+4: pin 14 idles at 0 V), 5/6 = P_START pull-up/down, 7/8 = PEDAL pull-up/down', 140, 200, 1.6),
         note('Data-bus pulls (only if the CB1 parallel interface is ON)', 420, 40, 1.8, True),
         note('SW1 -> RN1 = 10k pull-downs, SW2 -> RN2 = 10k pull-ups. Never both ON for one bit.', 420, 45, 1.6),
         note('Logic-analyser / service header, CAN termination (JP1 normally open)', 420, 215, 1.8, True),
         note('Terminals: pedal & analog, supply aux', 140, 298, 1.8, True),
         note('Nets are joined by name (net labels). Generated from the routed board, so it matches the PCB pad-for-pad.', 45, 395, 1.6)]

lib_block = '  (lib_symbols\n' + '\n'.join('    ' + body for body, _ in libs.values()) + '\n  )\n'
sch = f'''(kicad_sch (version 20230121) (generator eeschema)
  (uuid {ROOT})
  (paper "A2")
  (title_block (title "HL CB1 <-> CLV adapter (SB replacement)") (date "2026-12-31") (rev "1.0")
    (company "Haas-Trumpf-Project") (comment 1 "N. McQuiston") (comment 2 "Not a Trumpf/Haas part"))
{lib_block}{''.join(out)}{''.join(labels)}{''.join(ncs)}{''.join(notes)}
  (sheet_instances (path "/" (page "1")))
)
'''
open(OUT, 'w').write(sch)
print('symbols', len(out), 'labels', len(labels), 'no-connects', len(ncs))
