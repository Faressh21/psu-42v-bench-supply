import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from netlist import POWER, MID
OUT = sys.argv[1]; NAME = 'PSU42V_v8_draft'; mm = pcbnew.FromMM
pcbf = f'{OUT}/{NAME}.kicad_pcb'
# persist classes as patterns in the project file
pro = json.load(open(f'{OUT}/{NAME}.kicad_pro'))
pro['net_settings']['netclass_patterns'] = [{"netclass": "POWER", "pattern": n} for n in sorted(POWER)] + [{"netclass": "MID", "pattern": n} for n in sorted(MID)]
json.dump(pro, open(f'{OUT}/{NAME}.kicad_pro', 'w'), indent=1)

b = pcbnew.LoadBoard(pcbf)
ns = b.GetDesignSettings().m_NetSettings
def mk(name, w, clr, vd, vdr):
    nc = pcbnew.NETCLASS(name); nc.SetTrackWidth(mm(w)); nc.SetClearance(mm(clr)); nc.SetViaDiameter(mm(vd)); nc.SetViaDrill(mm(vdr))
    ns.m_NetClasses[name] = nc; return nc
d = ns.m_DefaultNetClass; d.SetTrackWidth(mm(0.35)); d.SetClearance(mm(0.25)); d.SetViaDiameter(mm(0.9)); d.SetViaDrill(mm(0.45))
cls = {'POWER': mk('POWER', 1.5, 0.4, 1.6, 0.8), 'MID': mk('MID', 0.7, 0.3, 1.0, 0.5)}
for n, ni in b.GetNetsByName().items():
    n = str(n)
    if n in POWER: ni.SetNetClass(cls['POWER'])
    elif n in MID: ni.SetNetClass(cls['MID'])
print('SW class:', b.FindNet('SW').GetNetClassName())
assert pcbnew.ExportSpecctraDSN(b, f'{OUT}/board.dsn')
