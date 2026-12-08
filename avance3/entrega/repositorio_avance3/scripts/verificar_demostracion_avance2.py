"""Audita el contenido de la demostración; no sustituye una revisión de navegador."""
import json,math
from html.parser import HTMLParser
from pathlib import Path
import sys


class Page(HTMLParser):
    def __init__(self):super().__init__();self.ids=[];self.external=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:self.ids.append(attrs['id'])
        if tag in ('script','link','img','iframe') and (attrs.get('src') or attrs.get('href')):
            self.external.append(attrs.get('src') or attrs.get('href'))


def main():
    project=Path(sys.argv[1]);delivery=project/'avance2/entrega'
    delivery.mkdir(exist_ok=True)
    source=delivery/'demostracion.html'
    if not source.exists():source=project/'demostracion.html'
    html=source.read_text(encoding='utf-8')
    page=Page();page.feed(html)
    assert len(page.ids)==len(set(page.ids)) and not page.external
    assert {'case','play','restart','speed','seek','before','after','status1','status2','time'}<=set(page.ids)
    data,_=json.JSONDecoder().raw_decode(html.split('const DATA=',1)[1])
    cases=json.loads((project/'avance2/evaluacion/casos.json').read_text())['casos']
    assert set(data)=={c['nombre'] for c in cases} and len(data)==24
    count=0
    for version in ('v1','v2'):
        actual=json.loads((project/f'avance2/evaluacion/{version}_validado/progreso.json').read_text())
        for row in actual['episodios']:
            demo=data[row['caso']][version]
            assert demo['outcome']==row['resultado'] and demo['duration']==row['tiempo_simulado_s']
            assert demo['trap']==row['atrapamiento'] and len(demo['poses'])>1 and demo['actions']
            assert all(len(p)==4 and all(math.isfinite(x) for x in p) for p in demo['poses'])
            for samples in (demo['poses'],demo['actions']):
                assert all(a[0]<=b[0] for a,b in zip(samples,samples[1:]))
            assert all(0<=a[1]<=.15 and abs(a[2])<=1.5 for a in demo['actions'])
            count+=1
    review=delivery/'revision_demo';review.mkdir(exist_ok=True)
    (review/'demostracion.js').write_text(html.split('<script>',1)[1].split('</script>',1)[0],encoding='utf-8')
    result={'casos':len(data),'ejecuciones':count,'datos_coinciden_con_evaluacion':True,
        'recursos_externos':False,'revision_navegador_realizada':False,
        'limitacion':'La política del navegador de verificación bloqueó file://; se auditó el contenido y la sintaxis por separado.'}
    (delivery/'verificacion_demostracion.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
