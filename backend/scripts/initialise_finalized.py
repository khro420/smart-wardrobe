"""Use normal SQLite initialization and registration; retain existing accounts."""
from pathlib import Path
import json,sys,sqlite3
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'backend'))

def initialise():
    from app.infrastructure.environment import load_local_environment
    load_local_environment()
    from app.infrastructure.persistence import postgresql_repository as db
    path=Path(db.DATABASE_PATH).resolve();existing=path.is_file()
    if existing:
        backup=path.parent/'backups'/('before-finalized-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.db')
        backup.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as source,sqlite3.connect(backup) as target:source.backup(target)
    db.initialise_database()
    created=False
    if not existing:
        from app.application.account.account_service import register
        register('demo@smartwardrobe.local','Wardrobe-Local-Demo-2026!','Disposable development account','Wardrobe-Local-Demo-2026!')
        created=True
    print(json.dumps(dict(database=str(path),schema='current additive SQLite initialization; PostgreSQL migrations are separate',
      existing_records_preserved=True,disposable_demo_created=created,
      sign_in='demo@smartwardrobe.local / Wardrobe-Local-Demo-2026!' if created else 'Use your existing credentials; none were reset.',
      wardrobe='New installs contain no private source-machine data. Set your wearer information and add your own clothing.')))

if __name__=='__main__':initialise()
