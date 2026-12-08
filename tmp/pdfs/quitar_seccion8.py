from pypdf import PdfReader,PdfWriter
from pypdf.generic import ContentStream
src=r'C:/Users/Usuario/Desktop/Kairo/AVANCE 1/Avance1_grupo5_INFORME.pdf'
out=r'C:/ProyectoKairo/output/pdf/Avance1_grupo5_INFORME_sin_seccion_8.pdf'
r=PdfReader(src); w=PdfWriter();w.clone_document_from_reader(r)
p=w.pages[6];s=ContentStream(p.get_contents(),w);result=[]; y=0; removed=0
for args,op in s.operations:
 if op==b'Tm': y=float(args[5])
 if op in [b'Tj',b'TJ',b"'",b'"'] and 420<y<540:
  removed+=1;continue
 result.append((args,op))
s.operations=result;p.replace_contents(s);w.write(out)
f=PdfReader(out);t=f.pages[6].extract_text();assert 'ORDENAMIENTO GENERAL' not in t;assert 'ros2_ws/' not in t;assert '7. EVIDENCIA' in t and '9. Anexos' in t
for i in range(len(r.pages)):
 if i!=6: assert r.pages[i].get_contents().get_data()==f.pages[i].get_contents().get_data()
print('Removed',removed,'text operations; all other pages unchanged.');print(out)
