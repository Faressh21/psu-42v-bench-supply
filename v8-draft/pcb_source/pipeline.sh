#!/bin/bash
set -e
cd "$(dirname "$0")"
rm -rf out && python3 make_board.py out && python3 route.py out
(cd out && timeout 1200 xvfb-run -a java -jar ../freerouting.jar -de board.dsn -do board.ses -mp ${MP:-60} -dct 0 > fr.log 2>&1)
python3 finish.py out
python3 -c "
import pcbnew
b=pcbnew.LoadBoard('out/PSU42V_v8_draft.kicad_pcb'); pcbnew.WriteDRCReport(b,'out/drc.rpt',pcbnew.EDA_UNITS_MILLIMETRES,True)"
grep -E "Found" out/drc.rpt; grep -E "^\[" out/drc.rpt | sed 's/\].*/]/' | sort | uniq -c
