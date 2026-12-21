import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew, math
from netlist import POWER, MID
OUT = sys.argv[1]; NAME = 'PSU42V_v7_1'; mm = pcbnew.FromMM
b = pcbnew.LoadBoard(f'{OUT}/{NAME}.kicad_pcb')
ns = b.GetDesignSettings().m_NetSettings
def mk(name, w, clr, vd, vdr):
    nc = pcbnew.NETCLASS(name); nc.SetTrackWidth(mm(w)); nc.SetClearance(mm(clr)); nc.SetViaDiameter(mm(vd)); nc.SetViaDrill(mm(vdr))
    ns.m_NetClasses[name] = nc; return nc
cls = {'POWER': mk('POWER', 1.5, 0.4, 1.6, 0.8), 'MID': mk('MID', 0.7, 0.3, 1.0, 0.5)}
for n, ni in b.GetNetsByName().items():
    n = str(n)
    if n in POWER: ni.SetNetClass(cls['POWER'])
    elif n in MID: ni.SetNetClass(cls['MID'])
import re
def sexp(t):
    toks = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', t); st = [[]]
    for k in toks:
        if k == '(': st.append([])
        elif k == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(k.strip('"'))
    return st[0][0]
ses = sexp(open(f'{OUT}/board.ses').read())
def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key: yield c
routes = next(find(ses, 'routes')); res = float(next(find(routes, 'resolution'))[2])
net_out = next(find(routes, 'network_out'))
U = lambda v: int(round(float(v) / res * 1000))           # -> nm
LAY = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
nt = nv = 0
for net in find(net_out, 'net'):
    ni = b.FindNet(net[1])
    for w in find(net, 'wire'):
        path = next(find(w, 'path')); lay = LAY[path[1]]; wd = U(path[2]); pts = path[3:]
        xy = [(U(pts[i]), -U(pts[i + 1])) for i in range(0, len(pts) - 1, 2)]
        for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(x1, y1)); t.SetEnd(pcbnew.VECTOR2I(x2, y2))
            t.SetWidth(wd); t.SetLayer(lay); t.SetNet(ni); b.Add(t); nt += 1
    for v in find(net, 'via'):
        m = re.search(r'_(\d+):(\d+)_um', v[1]); d, dr = int(m.group(1)) * 1000, int(m.group(2)) * 1000
        via = pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(U(v[2]), -U(v[3]))); via.SetWidth(d); via.SetDrill(dr)
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetNet(ni); b.Add(via); nv += 1
print('imported', nt, 'segments', nv, 'vias')
print('tracks:', len(b.GetTracks()))

if False:  # INA180 now sits over its own AGND pour pocket; the routed AGND net reaches it
    # manual fix: tie INA180 GND pad to the AGND pour with a short track + via
    p2 = [p for p in b.FindFootprintByReference('U5').Pads() if p.GetNumber() == '2'][0]
    pp = p2.GetPosition()
    def segd(px, py, a, c):
        ax, ay, cx, cy = a.x, a.y, c.x, c.y; dx, dy = cx - ax, cy - ay; L = dx * dx + dy * dy
        u = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
        return math.hypot(px - ax - u * dx, py - ay - u * dy)
    def ok_spot(x, y):
        for t in b.GetTracks():
            if t.GetNetname() == 'AGND': continue
            if t.GetClass() == 'PCB_VIA':
                if math.hypot(x - t.GetPosition().x, y - t.GetPosition().y) < t.GetWidth() / 2 + mm(0.4 + 0.35): return False
            elif segd(x, y, t.GetStart(), t.GetEnd()) < t.GetWidth() / 2 + mm(0.4 + 0.35): return False
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() == 'AGND': continue
                s = p.GetBoundingBox(); s.Inflate(mm(0.75))
                if s.Contains(pcbnew.VECTOR2I(int(x), int(y))): return False
        return True
    best = None
    for r in [x * 0.4 for x in range(3, 40)]:
        for k in range(32):
            a = math.pi * k / 16
            x, y = pp.x + mm(r) * math.cos(a), pp.y + mm(r) * math.sin(a)
            if not (x < mm(138.6) or (mm(140.6) < x < mm(171.4) and y > mm(93.6))): continue   # stay inside an AGND pour
            if ok_spot(x, y) and all(ok_spot(pp.x + (x - pp.x) * s / 10, pp.y + (y - pp.y) * s / 10) for s in range(3, 10)):
                best = (int(x), int(y)); break
        if best: break
    assert best
    vpos = pcbnew.VECTOR2I(*best)
    t = pcbnew.PCB_TRACK(b); t.SetStart(pp); t.SetEnd(vpos); t.SetWidth(mm(0.35)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet('AGND')); b.Add(t)
    v = pcbnew.PCB_VIA(b); v.SetPosition(vpos); v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet('AGND')); b.Add(v)
# ground pours on B.Cu: PGND over power area (top), AGND over control area (bottom)
def zone(net, layer, pts, prio=0):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.6)); z.SetMinThickness(mm(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.5)); z.SetThermalReliefSpokeWidth(mm(0.8))
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(mm(x), mm(y))
    b.Add(z); return z
zone('PGND', pcbnew.B_Cu, [(0.5, 0.5), (179.5, 0.5), (179.5, 119.5), (173, 119.5), (173, 92), (140, 92), (140, 58), (50, 58), (50, 119.5), (0.5, 119.5)])
za = zone('AGND', pcbnew.B_Cu, [(51, 59), (139, 59), (139, 92.6), (172, 92.6), (172, 119.5), (51, 119.5)]); za.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
# POWER LOOP: widen the hand-routed +42V and SW copper on F.Cu (solid pad connection, carved around other nets)
for net, pts in [('+42V', [(59.9, 10.2), (64.0, 10.2), (64.0, 25.0), (59.9, 25.0)]),
                 ('SW',   [(72.8, 10.2), (75.2, 10.2), (75.2, 12.9), (84.0, 12.9), (88.6, 17.5), (88.6, 22.0), (84.0, 22.0), (79.0, 16.6), (72.8, 16.6)])]:
    z = zone(net, pcbnew.F_Cu, pts, prio=2); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetLocalClearance(mm(0.4))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(f'{OUT}/{NAME}.kicad_pcb')
print('saved')
