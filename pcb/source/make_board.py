import sys, json, math, os
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from netlist import P, F, POWER, MID

OUT = sys.argv[1]                       # output dir
os.makedirs(OUT, exist_ok=True)
NAME = 'PSU42V_v7_1'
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
 'Q3': (24, 8, 0), 'Q1': (62, 8, 0), 'Q2': (80, 8, 0), 'J5': (7, 18, 90), 'F3': (24, 24, 0),
 'J1': (7, 50, 90), 'F1': (26, 39, 0), 'D2': (26, 60, 0), 'C1': (48, 36, 0), 'C2': (58, 21, 0), 'C8': (70, 21, 0),
 'U3': (92, 30, 0), 'L1': (128, 22, 0), 'R6': (102, 14, 90), 'C4': (102, 26, 0),
 'C5': (152, 12, 0), 'C6': (168, 12, 0), 'C7': (160, 28, 0), 'R5': (158, 38, 0), 'F2': (158, 50, 0), 'D3': (158, 62, 0),
 'J2': (174, 78, 270), 'R9': (152, 86, 0), 'D6': (152, 96, 0), 'U5': (140, 106, 0), 'C16': (146, 106, 90), 'NT1': (164, 108, 0),
 'A1': (74, 104, 90), 'U6': (116, 82, 0), 'U7': (98, 78, 0), 'RV1': (128, 76, 0), 'U4': (118, 66, 0),
 'U2': (34, 80, 0), 'J3': (8, 72, 0), 'J4': (8, 84, 0), 'Q4': (36, 104, 0), 'J7': (8, 98, 0), 'J6': (8, 110, 0),
 'J8': (104, 114, 90), 'J9': (126, 114, 90),
 'H1': (4, 4, 0), 'H2': (176, 116, 0), 'H3': (4, 116, 0), 'H4': (176, 26, 0),
}
for r, (x, y, a) in FIXED.items(): place(r, x, y, a)

# ---- greedy placement of small parts near the parts they connect to ----
placed = [bbox(fps[r]) for r in FIXED]
def inflate(bb, d):
    b = pcbnew.BOX2I(bb.GetOrigin(), bb.GetSize()); b.Inflate(mm(d)); return b
def free(bb):
    if bb.GetLeft() < mm(1.5) or bb.GetTop() < mm(1.5) or bb.GetRight() > mm(W - 1.5) or bb.GetBottom() > mm(H - 1.5): return False
    ib = inflate(bb, 0.6)
    return not any(ib.Intersects(o) for o in placed)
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

# keep refs readable, values off copper
for fp in board.GetFootprints():
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); fp.Reference().SetTextThickness(mm(0.15))
    fp.Value().SetVisible(False)

# title text
t = pcbnew.PCB_TEXT(board); t.SetText('42V BENCH PSU v7.1  0-36V/3A/70W'); t.SetLayer(pcbnew.F_SilkS)
t.SetPosition(pcbnew.VECTOR2I(mm(48), mm(64))); t.SetTextSize(pcbnew.VECTOR2I(mm(2), mm(2))); t.SetTextThickness(mm(0.3)); board.Add(t)

path = f'{OUT}/{NAME}.kicad_pcb'
board.Save(path)
print('saved', path, len(fps), 'footprints', len(nets_all), 'nets')
