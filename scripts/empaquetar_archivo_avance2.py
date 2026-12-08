import hashlib,json,zipfile
from pathlib import Path
import sys
from pypdf import PdfReader


def main():
    project=Path(sys.argv[1]);delivery=project/'avance2/entrega';repo=delivery/'repositorio_avance2'
    if not (repo/'.git').exists():raise ValueError('Falta inicializar el repositorio local')
    pdf=delivery/'Avance2_Kairo.pdf'
    if len(PdfReader(pdf).pages)!=2:raise ValueError('El reporte no tiene dos páginas')
    manifest=json.loads((repo/'MANIFEST_SHA256.json').read_text())
    for name,digest in manifest.items():
        if hashlib.sha256((repo/name).read_bytes()).hexdigest()!=digest:raise ValueError(f'Archivo alterado: {name}')
    archive=delivery/'Avance2_Kairo_entrega.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as stream:
        for file in repo.rglob('*'):
            if file.is_file() and '__pycache__' not in file.parts and file.suffix!='.pyc':
                stream.write(file,Path(repo.name)/file.relative_to(repo))
    with zipfile.ZipFile(archive) as stream:
        if stream.testzip() is not None:raise ValueError('Falló el CRC del ZIP')
    result={'pdf_paginas':2,'archivos_manifest':len(manifest),'zip_crc_correcto':True,
        'zip_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'zip_bytes':archive.stat().st_size,
        'repositorio_local':True,'publicado_o_enviado':False}
    (delivery/'verificacion_empaquetado.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
