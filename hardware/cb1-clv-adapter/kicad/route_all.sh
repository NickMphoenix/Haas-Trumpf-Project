set -e
cd /home/claude/pcb && python3 build_board.py
cd out && python3 - <<'PY'
import json, pcbnew
p='cb1_clv_adapter.kicad_pro'; j=json.load(open(p)); ns=j['net_settings']
d=[c for c in ns['classes'] if c['name']=='Default'][0]
pw=dict(d); pw.update(name='Power', track_width=0.8, clearance=0.35, via_diameter=1.2, via_drill=0.6)
ns['classes']=[c for c in ns['classes'] if c['name']!='Power']+[pw]
ns['netclass_patterns']=[{'netclass':'Power','pattern':n} for n in ['+24V_IN','+24V_F','+24V','AC24','NETZ_EIN','NA_1','NA_MID','NA_2']]
json.dump(j,open(p,'w'),indent=2)
b=pcbnew.LoadBoard('cb1_clv_adapter.kicad_pcb')
pcbnew.WriteDRCReport(b,'pre.rpt',pcbnew.EDA_UNITS_MILLIMETRES,False)
pcbnew.ExportSpecctraDSN(b,'r.dsn')
PY
grep -E "^\[(clearance|courtyards)" pre.rpt || true
timeout 500 xvfb-run -a java -jar ../tools/freerouting.jar -de r.dsn -do r.ses -mp 100 > fr.log 2>&1 || true
python3 ../import_ses.py cb1_clv_adapter.kicad_pcb r.ses routed.kicad_pcb
