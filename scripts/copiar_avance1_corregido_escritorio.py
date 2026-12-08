"""Instala la entrega terminada en una carpeta nueva; nunca pisa la recibida."""
from pathlib import Path,PurePosixPath
import hashlib,json,shutil,zipfile

archive=Path('C:/ProyectoKairo/ProyectoKairo_AVANCE1_CORREGIDO.zip')
target=Path('C:/Users/Usuario/Desktop/Kairo/ProyectoKairo_AVANCE1_CORREGIDO').resolve()
assert target.parent==Path('C:/Users/Usuario/Desktop/Kairo').resolve()
if target.exists():raise FileExistsError('El destino ya existe; no sobrescribirlo')
verification=json.loads(Path('C:/ProyectoKairo/VERIFICACION_AVANCE1_CORREGIDO.json').read_text())
assert hashlib.sha256(archive.read_bytes()).hexdigest()==verification['zip_sha256']
target.mkdir()
with zipfile.ZipFile(archive) as stream:
    for info in stream.infolist():
        rel=PurePosixPath(info.filename)
        if rel.is_absolute() or '..' in rel.parts or rel.parts[0]!='ProyectoKairo_AVANCE1':
            raise ValueError('Entrada ZIP fuera de la carpeta de entrega')
        dest=target.joinpath(*rel.parts[1:]).resolve()
        if not dest.is_relative_to(target):raise ValueError('Ruta fuera del destino')
        if info.is_dir():dest.mkdir(parents=True,exist_ok=True);continue
        dest.parent.mkdir(parents=True,exist_ok=True)
        with stream.open(info) as source,dest.open('wb') as output:shutil.copyfileobj(source,output,1024*1024)
manifest=json.loads((target/'MANIFEST_ENTREGA.json').read_text())
for name,digest in manifest.items():
    if hashlib.sha256((target/name).read_bytes()).hexdigest()!=digest:raise ValueError(f'Copia distinta: {name}')
Path('C:/ProyectoKairo/VERIFICACION_COPIA_ESCRITORIO.json').write_text(json.dumps({
    'destino':str(target),'archivos_comprobados':len(manifest),'hashes_correctos':True,
    'carpeta_recibida_sin_modificar':True},indent=2)+'\n')
print('Copia y hashes verificados:',target)
