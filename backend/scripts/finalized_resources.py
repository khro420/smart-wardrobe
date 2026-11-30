"""Pinned download, byte verification and model-only offline transfer. No models load."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,urllib.request,urllib.parse,zipfile
BACKEND=Path(__file__).resolve().parents[1]
MANIFEST=BACKEND/'models/finalized.manifest.json'

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        redirected=super().redirect_request(req,fp,code,msg,headers,newurl)
        if redirected and urllib.parse.urlsplit(req.full_url).netloc!=urllib.parse.urlsplit(newurl).netloc:
            redirected.remove_header('Authorization')
        return redirected

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(8*1024**2),b''):h.update(block)
    return h.hexdigest()

def records(scope):
    value=json.loads(MANIFEST.read_text(encoding='utf8'))
    if value['version']!='finalized-resources-1.0.0':raise ValueError('Unknown resource manifest')
    rows=[v for v in value['files'] if scope=='full' or set(v['components'])&{'student1','nlp'}]
    for v in rows:
        path=(BACKEND/v['path']).resolve()
        if not path.is_relative_to(BACKEND) or Path(v['path']).is_absolute():raise ValueError('Invalid resource path')
    return rows

def matches(path,row):return path.is_file() and path.stat().st_size==row['bytes'] and digest(path)==row['sha256']

def verify(scope,download=False):
    rows=records(scope);missing=[]
    for row in rows:
        path=BACKEND/row['path']
        if path.exists():
            if not matches(path,row):raise ValueError('Existing resource differs; no overwrite: '+row['path'])
            continue
        if not download or 'url' not in row:missing.append(row['path']);continue
        path.parent.mkdir(parents=True,exist_ok=True)
        if shutil.disk_usage(path.parent).free<row['bytes']+1024**3:raise ValueError('Insufficient disk space: '+row['path'])
        part=path.with_name(path.name+'.download-part')
        if part.exists():raise ValueError('A previous partial download exists; inspect it before explicitly retrying: '+str(part))
        headers={'User-Agent':'Smart-Wardrobe-pinned-setup'}
        # Optional user-owned download credential is never written to a file.
        if os.getenv('HF_TOKEN'):headers['Authorization']='Bearer '+os.environ['HF_TOKEN']
        request=urllib.request.Request(row['url'],headers=headers)
        print('Downloading pinned resource: '+row['path']+' ('+str(row['bytes'])+' bytes)',flush=True)
        try:
            with urllib.request.build_opener(SafeRedirect()).open(request,timeout=120) as source,part.open('xb') as target:
                size=0
                while block:=source.read(8*1024**2):
                    size+=len(block)
                    if size>row['bytes']:raise ValueError('Oversized resource: '+row['path'])
                    target.write(block)
            if not matches(part,row):raise ValueError('Downloaded resource failed byte/hash verification: '+row['path'])
            part.replace(path)
        except BaseException:
            # Retain failed evidence; do not retry or substitute a model.
            raise
    if missing:raise ValueError('Missing pinned resources; use --download or --import-bundle: '+', '.join(missing))
    print(json.dumps(dict(scope=scope,verified=len(rows),model_loading=False,bytes=sum(v['bytes'] for v in rows))))

def export_bundle(path,scope):
    verify(scope);rows=records(scope);path=Path(path).resolve()
    if path.exists():raise ValueError('Transfer destination exists; no overwrite')
    path.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(path.parent).free<sum(v['bytes'] for v in rows)+1024**3:raise ValueError('Insufficient transfer disk space')
    with zipfile.ZipFile(path,'x',zipfile.ZIP_STORED,allowZip64=True) as archive:
        archive.writestr('MODEL_TRANSFER.json',json.dumps(dict(version='finalized-model-transfer-1.0.0',manifest_sha256=digest(MANIFEST),scope=scope)))
        for row in rows:archive.write(BACKEND/row['path'],row['path'])
    print(json.dumps(dict(bundle=str(path),bytes=path.stat().st_size,sha256=digest(path),contains='allowlisted model files only; no database, credentials or media')))

def import_bundle(path,scope):
    rows=records(scope)
    with zipfile.ZipFile(path) as archive:
        meta=json.loads(archive.read('MODEL_TRANSFER.json'))
        if meta['version']!='finalized-model-transfer-1.0.0' or meta['manifest_sha256']!=digest(MANIFEST):raise ValueError('Transfer model identity differs')
        allowed={r['path'] for r in records(meta['scope'])}|{'MODEL_TRANSFER.json'}
        if len(archive.namelist())!=len(set(archive.namelist())) or set(archive.namelist())!=allowed:raise ValueError('Unexpected transfer content')
        for row in rows:
            if row['path'] not in allowed:raise ValueError('Transfer does not include requested scope')
            info=archive.getinfo(row['path'])
            if info.file_size!=row['bytes']:raise ValueError('Transfer size differs')
            target=BACKEND/row['path']
            if target.exists():
                if not matches(target,row):raise ValueError('Existing resource differs; no overwrite: '+row['path'])
                continue
            target.parent.mkdir(parents=True,exist_ok=True)
            if shutil.disk_usage(target.parent).free<row['bytes']+1024**3:raise ValueError('Insufficient import disk space')
            part=target.with_name(target.name+'.import-part')
            with archive.open(info) as source,part.open('xb') as output:shutil.copyfileobj(source,output,8*1024**2)
            if not matches(part,row):raise ValueError('Transfer hash differs: '+row['path'])
            part.replace(target)
    verify(scope)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--scope',choices=('core','full'),default='full')
    actions=ap.add_mutually_exclusive_group();actions.add_argument('--download',action='store_true');actions.add_argument('--export-bundle',type=Path);actions.add_argument('--import-bundle',type=Path);a=ap.parse_args()
    if a.export_bundle:export_bundle(a.export_bundle,a.scope)
    elif a.import_bundle:import_bundle(a.import_bundle,a.scope)
    else:verify(a.scope,a.download)
