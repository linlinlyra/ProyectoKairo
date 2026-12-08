import json
from pathlib import Path
from types import SimpleNamespace
from kairo_control.monitor_episodios import minimo_centro

root=Path(__file__).resolve().parents[1]/'avance2/diagnostico_inicio'
data=json.loads((root/'diagnostico.json').read_text());rows=[]
for sample in data:
    scan=SimpleNamespace(ranges=sample['ranges'],range_min=.01,range_max=3.5,
        angle_min=sample['angle_min'],angle_increment=sample['angle_increment'])
    raw=minimo_centro(scan)[0];validated=minimo_centro(scan,filtrar_aislados=True)[0]
    expected=min(1-abs(sample['pose_mundo'][0]),1-abs(sample['pose_mundo'][1]))
    rows.append({'yaw':sample['yaw'],'min_centro_crudo_m':raw,'min_centro_validado_m':validated,
        'distancia_geometrica_pared_m':expected,'error_validado_m':abs(validated-expected)})
if max(r['error_validado_m'] for r in rows)>=.003:raise AssertionError('No coincide con la geometría de pared')
(root/'verificacion.json').write_text(json.dumps({'casos':rows,'cumple_3mm':True},indent=2)+'\n')
print(json.dumps(rows,indent=2))
