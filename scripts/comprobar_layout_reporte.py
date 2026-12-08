import ast
from pathlib import Path
from reportlab.platypus import Paragraph
import reporte_avance2 as report

tree=ast.parse(Path(__file__).with_name('reporte_avance2.py').read_text(encoding='utf-8'))
calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='para']
parity=report.read(Path(__file__).resolve().parents[1]/'avance2/diseno/verificacion_v2.json')
abstract=next(ast.literal_eval(n.args[1]) for n in calls if isinstance(n.args[1],ast.Constant) and str(n.args[1].value).startswith('Se diseñó un controlador'))
p=Paragraph(abstract,report.styles['body']);height=p.wrap(report.W-2*report.M,1000)[1]
top=report.H-84-height-5-8
y=top
for n in sorted(calls,key=lambda n:n.lineno):
    if len(n.args)>2 and isinstance(n.args[2],ast.Name) and n.args[2].id=='x2':
        text=eval(compile(ast.Expression(n.args[1]),'<layout>','eval'),{'parity':parity})
        style=ast.literal_eval(n.args[5]) if len(n.args)>5 else 'body'
        p=Paragraph(text,report.styles[style]);height=p.wrap(report.CW,1000)[1];y-=height+5
        print(text[:48],round(height,1))
print('y final con figura:',round(y-116,1),'mínimo 43')
