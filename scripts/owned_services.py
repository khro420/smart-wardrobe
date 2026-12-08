"""Windows launcher ownership from identity + cwd + executable + exact service args.

An independently restarted service can be adopted only from its verified listener.
No process-name allowlist, port-only kill or unverified descendant termination.
"""
import argparse,json,os,re,shutil,sqlite3
from pathlib import Path
import psutil


def same_path(a,b):return os.path.normcase(str(Path(a).resolve()))==os.path.normcase(str(Path(b).resolve()))


def service_kind(process,root):
    args=process.cmdline();exe=process.exe();cwd=process.cwd()
    if not args:return None
    # Start-Process may create a console host for its hidden venv/Node launcher.
    # Bind the real Windows binary to that verified parent and creation window;
    # its process name alone never grants ownership.
    if (same_path(exe,Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/conhost.exe')
            and len(args)==2 and re.fullmatch(r'0x[0-9a-fA-F]+',args[1])):
        parent=process.parent()
        if parent and 0<=process.create_time()-parent.create_time()<2:
            return service_kind(parent,root)
        return None
    if same_path(cwd,root/'backend'):
        cfg=(root/'backend/.venv/pyvenv.cfg').read_text(encoding='utf-8')
        home=next((line.split('=',1)[1].strip() for line in cfg.splitlines() if line.startswith('home =')),None)
        permitted=[root/'backend/.venv/Scripts/python.exe']+([Path(home)/'python.exe'] if home else [])
        tail=args[1:];tail=tail[1:] if tail[:1]==['-B'] else tail
        if any(same_path(exe,p) for p in permitted) and len(tail)==7 and tail[:6]==['-m','uvicorn','app.main:app','--host','127.0.0.1','--port'] and tail[6].isdigit():return 'backend'
    if same_path(cwd,root/'frontend') and len(args)>1 and same_path(exe,shutil.which('node.exe') or shutil.which('node') or ''):
        target=Path(args[1]).resolve();package=(root/'frontend/node_modules/next').resolve()
        if target.is_relative_to(package) and target.is_file():return 'frontend'
    return None


def identity(process,kind):
    return dict(pid=process.pid,created_epoch=process.create_time(),argv=process.cmdline(),exe=process.exe(),cwd=process.cwd(),kind=kind)


def matches(process,entry):
    return (abs(process.create_time()-entry['created_epoch'])<.0001 and process.cmdline()==entry['argv']
            and same_path(process.exe(),entry['exe']) and same_path(process.cwd(),entry['cwd']))


def discover(root,ports,backend_only=False):
    selected={ports[0]:'backend',**({} if backend_only else {ports[1]:'frontend'})}
    held={};listeners=[]
    for connection in psutil.net_connections(kind='tcp'):
        if connection.status!='LISTEN' or connection.laddr.port not in selected:continue
        process=psutil.Process(connection.pid);kind=selected[connection.laddr.port]
        if service_kind(process,root)!=kind:raise RuntimeError(f'Port {connection.laddr.port} has an unverified owner; nothing was stopped')
        listeners.append(dict(port=connection.laddr.port,pid=process.pid,kind=kind))
        family=[process];parent=process.parent()
        while parent and service_kind(parent,root)==kind:
            family.append(parent);parent=parent.parent()
        for member in list(family):
            for child in member.children(recursive=True):
                if service_kind(child,root)!=kind:raise RuntimeError('An active or unverified child worker exists; finish/cancel its task before stopping')
                family.append(child)
        for member in family:held[member.pid]=identity(member,kind)
    return list(held.values()),listeners


def discover_stable(root,ports,backend_only=False):
    # A short-lived child can exit between enumeration and identity inspection.
    # Restart the complete discovery; never accept a partial or unverified set.
    for attempt in range(3):
        try:
            return discover(root,ports,backend_only)
        except psutil.NoSuchProcess:
            if attempt == 2:raise


def stop_verified(entries):
    # Validate the entire captured set before touching any process.
    for entry in entries:
        if not matches(psutil.Process(entry['pid']),entry):raise RuntimeError('Service identity changed; nothing was stopped')
    for entry in entries:
        try:
            process=psutil.Process(entry['pid'])
            if not matches(process,entry):raise RuntimeError('Service identity changed during cleanup')
            process.terminate();process.wait(timeout=10)
        except psutil.NoSuchProcess:pass  # A verified launcher may exit with its child.


def ensure_idle(root):
    settings={}
    environment=root/'backend/.env'
    if environment.is_file():
        for line in environment.read_text(encoding='utf-8-sig').splitlines():
            if line.strip() and not line.lstrip().startswith('#') and '=' in line:
                k,v=line.split('=',1);settings[k.strip()]=v.strip().strip('"').strip("'")
    data=Path(os.getenv('SMART_WARDROBE_DATA_DIR',settings.get('SMART_WARDROBE_DATA_DIR',root/'storage')))
    database=Path(os.getenv('SMART_WARDROBE_DATABASE',settings.get('SMART_WARDROBE_DATABASE',data/'smart_wardrobe.db')))
    if not database.is_absolute():database=(root/'backend'/database).resolve()
    if not database.is_file():return
    with sqlite3.connect(database.as_uri()+'?mode=ro',uri=True) as conn:
        conn.execute('BEGIN')
        tables={row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for name in ('processing_jobs','visualisations','group_visualisations'):
            if name in tables and conn.execute('SELECT COUNT(*) FROM '+name+" WHERE status IN ('queued','processing')").fetchone()[0]:
                raise RuntimeError('Active processing or try-on jobs exist; complete/cancel them before stopping services')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True);parser.add_argument('--backend-port',type=int,default=8000);parser.add_argument('--frontend-port',type=int,default=3000)
    parser.add_argument('--stop',action='store_true');parser.add_argument('--register',action='store_true');parser.add_argument('--backend-only',action='store_true')
    args=parser.parse_args();root=args.root.resolve();record=root/'storage/launcher/processes.private.json'
    entries,listeners=discover_stable(root,(args.backend_port,args.frontend_port),args.backend_only)
    if record.is_file():
        saved=json.loads(record.read_text(encoding='utf-8-sig'))
        if not same_path(saved['root'],root):raise RuntimeError('Foreign launcher record; nothing stopped')
    if args.stop:
        ensure_idle(root)
        stop_verified(entries)
        remaining=[c.laddr.port for c in psutil.net_connections(kind='tcp') if c.status=='LISTEN' and c.laddr.port in ([args.backend_port] if args.backend_only else [args.backend_port,args.frontend_port])]
        if remaining:raise RuntimeError('Cleanup incomplete: requested ports are still occupied')
        print(json.dumps(dict(stopped=len(entries),remaining_requested_listeners=remaining,verified_only=True)))
    elif args.register:
        record.parent.mkdir(parents=True,exist_ok=True)
        # Existing Start-Windows fields stay readable; this version records both
        # listeners and venv/Next launcher identities, not only original parents.
        value=dict(version=2,root=str(root),parents=[],services=entries,listeners=listeners,backend_port=args.backend_port,frontend_port=args.frontend_port)
        temporary=record.with_suffix('.pending');temporary.write_text(json.dumps(value,indent=2),encoding='utf-8');temporary.replace(record)
        print(json.dumps(dict(registered=len(entries),listeners=listeners)))
    else:print(json.dumps(dict(verified_services=entries,listeners=listeners)))


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,psutil.Error,sqlite3.Error,RuntimeError) as error:raise SystemExit(str(error))
