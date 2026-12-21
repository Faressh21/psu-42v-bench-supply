import sys, json, math, os
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from netlist import P, F, POWER, MID

OUT = sys.argv[1]                       # output dir
os.makedirs(OUT, exist_ok=True)
NAME = 'PSU42V_v8_draft'
FPDIR = '/usr/share/kicad/footprints'
W, H = 180.0, 120.0
mm = pcbnew.FromMM

# ---- project file with net classes (read by pcbnew + Specctra export) ----
nets_all = sorted({n for _, _, _, pads in P for n in pads.values()})
assign = {n: ('POWER' if n in POWER else 'MID' if n in MID else 'Default') for n in nets_all}
pro = {
 "board": {"design_settings": {"rules": {"min_clearance": 0.25, "min_track_width": 0.25, "min_via_diameter": 0.8,
            "min_through_hole_diameter": 0.4, "min_copper_edge_clearance": 0.5}}},
 "net_settings": {"classes": [
   {"name": "Default", "clearance": 0.25, "track_width": 0.35, "via_diameter": 0.9, "via_drill": 0.45},
   {"name": "MID", "clearance": 0.3, "track_width": 0.7, "via_diameter": 1.0, "via_drill": 0.5},
   {"name": "POWER", "clearance": 0.4, "track_width": 1.5, "via_diameter": 1.6, "via_drill": 0.8}],
   "netclass_assignments": assign, "netclass_patterns": [], "meta": {"version": 3}},
 "meta": {"filename": NAME + ".kicad_pro", "version": 1}}
json.dump(pro, open(f'{OUT}/{NAME}.kicad_pro', 'w'), indent=1)

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
nets = {}
for n in nets_all:
    ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); nets[n] = ni

# outline
def line(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2))); s.SetWidth(mm(0.1)); board.Add(s)
for a in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)]: line(*a)

fps = {}
for ref, key, val, pads in P:
    lib, name = F[key].split(':')
    fp = pcbnew.FootprintLoad(f'{FPDIR}/{lib}.pretty', name)
    assert fp, F[key]
    fp.SetReference(ref); fp.SetValue(val)
    for pad in fp.Pads():
        n = pads.get(pad.GetNumber())
        if n: pad.SetNet(nets[n])
    board.Add(fp); fps[ref] = fp
    missing = set(pads) - {p.GetNumber() for p in fp.Pads()}
    assert not missing, (ref, missing)

def bbox(fp):
    return fp.GetBoundingBox(False, False)

def place(ref, x, y, rot=0):
    fp = fps[ref]
    fp.SetOrientationDegrees(rot)
    bb = bbox(fp); c = bb.GetCenter()
    fp.Move(pcbnew.VECTOR2I(mm(x) - c.x, mm(y) - c.y))

FIXED = {
 # --- power stage: tight hot loop C2/C8 -> Q1 -> Q2 -> PGND (see POWER LOOP notes in finish.py) ---
 'Q3': (24, 8, 0), 'Q1': (62, 8, 0), 'Q2': (74, 8, 0), 'J5': (7, 18, 90), 'F3': (24, 24, 0),
 'J1': (7, 50, 90), 'F1': (26, 39, 0), 'D2': (26, 60, 0), 'C1': (48.8, 37, 0), 'C2': (64, 16.5, 0), 'C8': (64, 23.5, 0),
 'D4': (61.5, 11.8, 0), 'D5': (74, 11.8, 0),           # gate-source zeners straddle each MOSFET's G and S pins
 'L1': (93, 20, 90), 'R6': (81, 21, 270), 'C4': (81, 31, 270), 'R8': (74.8, 22.5, 270),
 # gate driver: U3 turned so HO/VS/LO face the MOSFETs; bootstrap parts at its pins
 # gate driver (v8): IR2104 moved next to the MOSFETs; bootstrap cap right at VB/VS
 # U3 rot 90: top row = VB HO VS LO facing the MOSFETs; C3 sits right on VB/VS; VS runs straight up to Q1 source
 'U3': (67.13, 34.81, 90), 'C3': (65.85, 28.0, 0), 'R3': (58.3, 20, 90), 'R4': (71.3, 21.5, 90), 'D1': (60.0, 35.5, 270),
 'C15': (67.1, 41.5, 0), 'C14': (67.0, 46.5, 0),
 'C5': (114, 10, 0), 'C6': (130, 10, 0), 'C7': (114, 28, 0), 'R14': (140, 22, 90),
 # --- v8 output path: high-side shunt (Kelvin) -> cutoff FET Q5 -> F2 -> J2 ---
 'R9': (157, 12, 0), 'NT2': (146.6, 12, 0), 'NT3': (167.4, 12, 180), 'U5': (157, 18.5, 0), 'C16': (164, 21, 0),
 'Q5': (171, 36, 0), 'U10': (160, 36, 0), 'F2': (158, 50, 180), 'D3': (158, 62, 0),
 'J2': (174, 78, 270), 'NT1': (139.5, 100, 0),
 'A1': (74, 104, 90), 'U6': (116, 82, 0), 'U7': (98, 78, 0), 'U8': (130, 82, 0), 'U9': (112, 98, 0), 'U4': (118, 66, 0),
 'U2': (34, 80, 0), 'J3': (8, 72, 0), 'J4': (8, 84, 0), 'Q4': (36, 104, 0), 'J7': (8, 98, 0), 'J6': (8, 110, 0),
 'J8': (104, 114, 90), 'J9': (126, 114, 90),
 'H1': (4, 4, 0), 'H2': (176, 116, 0), 'H3': (4, 116, 0), 'H4': (176, 26, 0),
}
for r, (x, y, a) in FIXED.items(): place(r, x, y, a)

# LTC7001 ground pad: drop the 0.2 mm thermal vias (too small to fab cheaply / to solder through) and put ONE
# 0.9 mm plated hole in the pad, so it can be soldered from the back with an iron (reviewer's advice).
u10 = fps['U10']
for p in list(u10.Pads()):
    if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH: u10.Remove(p)
ep = [p for p in u10.Pads() if p.GetNumber() == '11'][0]
hp = pcbnew.PAD(u10); hp.SetNumber('11'); hp.SetAttribute(pcbnew.PAD_ATTRIB_PTH); hp.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
hp.SetSize(pcbnew.VECTOR2I(mm(1.4), mm(1.4))); hp.SetDrillSize(pcbnew.VECTOR2I(mm(0.9), mm(0.9)))
hp.SetLayerSet(pcbnew.PAD.PTHMask()); u10.Add(hp); hp.SetPosition(ep.GetPosition()); hp.SetNet(ep.GetNet())

# ---- greedy placement of small parts near the parts they connect to ----
placed = [bbox(fps[r]) for r in FIXED]
def rect(x1, y1, x2, y2): return pcbnew.BOX2I(pcbnew.VECTOR2I(mm(x1), mm(y1)), pcbnew.VECTOR2I(mm(x2 - x1), mm(y2 - y1)))
RESERVED = [rect(59.5, 10.5, 84, 16.5), rect(68.2, 16.5, 72.5, 30)]   # SW link/SW path, G2 corridor
def inflate(bb, d):
    b = pcbnew.BOX2I(bb.GetOrigin(), bb.GetSize()); b.Inflate(mm(d)); return b
def free(bb):
    if bb.GetLeft() < mm(1.5) or bb.GetTop() < mm(1.5) or bb.GetRight() > mm(W - 1.5) or bb.GetBottom() > mm(H - 1.5): return False
    ib = inflate(bb, 0.6)
    if bb.GetTop() < mm(6) and bb.GetLeft() < mm(82) and bb.GetRight() > mm(16): return False   # heatsink behind Q1-Q3 tabs
    return not any(ib.Intersects(o) for o in placed + RESERVED)
GLOBAL = {'PGND', 'AGND', '+5V', '+12V', '+42V', 'VREF'}
netpos = {}
for r in FIXED:
    for pad in fps[r].Pads():
        n = pad.GetNetname()
        if n: netpos.setdefault(n, []).append(pad.GetPosition())
order = [ref for ref, *_ in P if ref not in FIXED]
for ref in order:
    fp = fps[ref]
    pts = []
    for pad in fp.Pads():
        n = pad.GetNetname()
        if n and n not in GLOBAL and n in netpos: pts += netpos[n]
    if not pts:
        for pad in fp.Pads():
            n = pad.GetNetname()
            if n in netpos: pts += netpos[n]
    tx = sum(p.x for p in pts) / len(pts); ty = sum(p.y for p in pts) / len(pts)
    best = None
    for rad in range(0, 70):
        for k in range(max(1, rad * 8)):
            ang = 2 * math.pi * k / max(1, rad * 8)
            x = pcbnew.ToMM(tx) + rad * 1.0 * math.cos(ang); y = pcbnew.ToMM(ty) + rad * 1.0 * math.sin(ang)
            for rot in (0, 90):
                place(ref, x, y, rot)
                if free(bbox(fp)): best = (x, y, rot); break
            if best: break
        if best: break
    assert best, ref
    place(ref, *best)
    placed.append(bbox(fp))
    for pad in fp.Pads():
        n = pad.GetNetname()
        if n: netpos.setdefault(n, []).append(pad.GetPosition())


# ---- hand-routed power loop (locked; the autorouter keeps it) ----
# Hot loop: C2/C8 (+42V) -> Q1 D -> Q1 S = SW -> Q2 D -> Q2 S (PGND) -> B.Cu PGND pour -> C2/C8 (-).
# +42V and SW run on F.Cu right above the solid B.Cu PGND pour, so the loop area is ~10 x 8 mm.
def trk(net, layer, w, *pts):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board); t.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); t.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(nets[net]); t.SetLocked(True); board.Add(t)
def pad(ref, num):
    p = [p for p in fps[ref].Pads() if p.GetNumber() == num][0].GetPosition(); return (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y))
F, B = pcbnew.F_Cu, pcbnew.B_Cu
q1d, q1s, q2d = pad('Q1', '2'), pad('Q1', '3'), pad('Q2', '2')
c2p, c8p, d4s, r6s, l1s = pad('C2', '1'), pad('C8', '1'), pad('D4', '2'), pad('R6', '1'), pad('L1', '1')
trk('+42V', F, 2.0, q1d, (q1d[0], c2p[1] - 2.0), c2p, c8p)                      # input caps -> Q1 drain
yl = c2p[1] - 2.3                                                                 # SW link under the pin row (B.Cu)
trk('SW', B, 1.6, q1s, d4s, (d4s[0] + 1.0, yl))
trk('SW', B, 2.0, (d4s[0] + 1.0, yl), (q2d[0], yl))
trk('SW', B, 1.6, (q2d[0], yl), q2d)
trk('SW', F, 1.6, q2d, (q2d[0], yl))                                              # Q2 drain -> snubber -> L1
trk('SW', F, 2.0, (q2d[0], yl), r6s, l1s)
# v8 gate drive: VS goes U3 pin 6 -> C3 -> straight up to a via on the SW link next to Q1's source;
# LO -> R4 -> D5 -> Q2 gate is a short straight run beside it.
vs, c3s, r4lo, r4g, d5g, q2g = pad('U3', '6'), pad('C3', '2'), pad('R4', '1'), pad('R4', '2'), pad('D5', '1'), pad('Q2', '1')
trk('SW', F, 0.8, vs, c3s, (c3s[0], yl))
v = pcbnew.PCB_VIA(board); v.SetPosition(pcbnew.VECTOR2I(mm(c3s[0]), mm(yl))); v.SetWidth(mm(1.2)); v.SetDrill(mm(0.6))
v.SetLayerPair(F, B); v.SetNet(nets['SW']); v.SetLocked(True); board.Add(v)
trk('LO', F, 0.7, pad('U3', '5'), r4lo)
trk('G2', F, 0.7, r4g, d5g, q2g)
trk('VB', F, 0.7, pad('U3', '8'), pad('C3', '1'))
# Kelvin taps: the sense nets touch the shunt only at its own pads
trk('VOUT', F, 0.5, pad('R9', '1'), pad('NT2', '1'))
trk('VSH', F, 0.5, pad('R9', '2'), pad('NT3', '1'))

# keep refs readable, values off copper
for fp in board.GetFootprints():
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); fp.Reference().SetTextThickness(mm(0.15))
    fp.Value().SetVisible(False)

# title text
t = pcbnew.PCB_TEXT(board); t.SetText('42V BENCH PSU v8 DRAFT - UNREVIEWED - DO NOT ORDER'); t.SetLayer(pcbnew.F_SilkS)
t.SetPosition(pcbnew.VECTOR2I(mm(48), mm(64))); t.SetTextSize(pcbnew.VECTOR2I(mm(2), mm(2))); t.SetTextThickness(mm(0.3)); board.Add(t)

path = f'{OUT}/{NAME}.kicad_pcb'
board.Save(path)
print('saved', path, len(fps), 'footprints', len(nets_all), 'nets')
