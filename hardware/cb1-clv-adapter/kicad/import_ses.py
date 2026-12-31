"""Import a Freerouting .ses into a .kicad_pcb (KiCad 7's ImportSpecctraSES needs the GUI)."""
import pcbnew, re, sys
src, ses, dst = sys.argv[1:4]
b = pcbnew.LoadBoard(src)
txt = open(ses).read()
tok = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', txt)
def parse(i):
    out = []
    while i < len(tok):
        t = tok[i]
        if t == '(':
            sub, i = parse(i + 1); out.append(sub)
        elif t == ')':
            return out, i + 1
        else:
            out.append(t.strip('"')); i += 1
    return out, i
tree, _ = parse(0)
root = tree[0]
def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key: yield c
U = 1e-4  # mm per unit (resolution um 10)
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(float(x) * U), pcbnew.FromMM(-float(y) * U))
nets = b.GetNetsByName()
layers = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
nw = nv = 0
for routes in find(root, 'routes'):
    vias = {}
    for lib in find(routes, 'library_out'):
        for ps in find(lib, 'padstack'):
            m = re.search(r'_(\d+):(\d+)_um', ps[1]); vias[ps[1]] = (int(m.group(1)), int(m.group(2)))
    for no in find(routes, 'network_out'):
        for n in find(no, 'net'):
            ni = nets[n[1]]
            for w in find(n, 'wire'):
                for p in find(w, 'path'):
                    lay, width, pts = p[1], float(p[2]) * U, p[3:]
                    xy = [(pts[k], pts[k + 1]) for k in range(0, len(pts) - 1, 2)]
                    for a, c in zip(xy, xy[1:]):
                        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c))
                        t.SetWidth(pcbnew.FromMM(width)); t.SetLayer(layers[lay]); t.SetNet(ni); b.Add(t); nw += 1
            for v in find(n, 'via'):
                d, dr = vias[v[1]]
                via = pcbnew.PCB_VIA(b); via.SetPosition(P(v[2], v[3]))
                via.SetWidth(pcbnew.FromMM(d / 1000)); via.SetDrill(pcbnew.FromMM(dr / 1000)); via.SetNet(ni); b.Add(via); nv += 1
b.BuildConnectivity()
print('segments', nw, 'vias', nv, 'unrouted', b.GetConnectivity().GetUnconnectedCount(True))
b.Save(dst)
