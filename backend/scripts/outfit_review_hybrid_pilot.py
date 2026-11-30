"""Offline CPU preparation/evaluation only. This script cannot start inference.

Prepare: python scripts/outfit_review_hybrid_pilot.py prepare <new-output-dir>
Audit:   python scripts/outfit_review_hybrid_pilot.py evaluate R01 <raw-json-file>
         <new-output-dir> [--review-ledger <independent-reviewer-file>]
Review files are trusted operator input, never model supplied. No live APIs or DB.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.application.outfit_review import hybrid_offline as h
from app.application.outfit_review.confirmation_v11 import parse_confirmation
from app.application.outfit_review.occasion import Occasion

BANK = BACKEND/'tests/fixtures/outfit_review_hybrid_sources.v01.json'


def save(folder, name, value):
    path = folder/name
    if path.exists():
        raise ValueError('Never replace retained experiment evidence')
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf-8')


def sources(row):
    for name, value in row['sources'].items():
        if sha256(value['raw_utf8'].encode()).hexdigest() != value['sha256']:
            raise ValueError('Frozen source bytes changed: '+name)
    return (parse_confirmation(row['sources']['PROOF.json']['raw_utf8']),
            Occasion.model_validate_json(row['sources']['OCCASION.json']['raw_utf8']))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('output',type=Path)
    ev=sub.add_parser('evaluate');ev.add_argument('case',choices=['R01','A01','W01','M01','U01','S01'])
    ev.add_argument('raw',type=Path);ev.add_argument('output',type=Path)
    ev.add_argument('--review-ledger',type=Path,help='Separate trusted offline reviewer records, not Qwen self-evaluation or model-generated metadata')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    bank=json.loads(BANK.read_text(encoding='utf-8'))
    if args.command=='prepare':
        for row in bank['cases']:
            folder=args.output/row['id'];folder.mkdir()
            p,o=sources(row)
            save(folder,'CONTEXT.json',h.compile_context(p,o))
            save(folder,'MESSAGES.json',h.messages(p,o))
            save(folder,'SCHEMA.json',h.decoding_schema(p,o))
            save(folder,'SOURCE_IDENTITIES.json',{name:v['sha256'] for name,v in row['sources'].items()})
            if 'exposed_qualitative_negative' in row:
                save(folder,'RETAINED_NEGATIVE_AUDIT.json',h.evaluate(p,o,row['exposed_qualitative_negative']['raw']))
        save(args.output,'PROTOCOL.json',dict(version=h.VERSION,validator=h.VALIDATOR,model_calls=0,
            modes='Offline CPU preparation or audit only; no model worker, live API, database, scores, activation or environment loading.',
            semantic_boundary='Only exact canonical source statements pass automatically. Arbitrary natural text requires separately trusted exact-text source review. Valid refs never establish prose entailment or fashion accuracy.',
            future_gpu_scope=dict(separate_user_approval_required=True,games_closed_confirmation_required=True,
                cases=['R01','A01'],max_calls=2,retries=0,vision=False,
                preload_ram_gib=8,runtime_ram_gib=2,free_vram_mib=512,
                quiet_gpu_and_student1_job_checks='Unchanged existing guard required before and during EACH call',
                runtime='Cached Qwen4B;16 text GPU layers;no projector;ctx6144;--fit off;--cache-ram0;existing sampling unchanged'),
            acceptance='Evaluate usefulness and factual grounding separately. No score generation, no automatic repair, no complete-assessment or fashion-accuracy claim. Retain all rejected/pending claims and raw outputs.'))
    else:
        row=next(r for r in bank['cases'] if r['id']==args.case);p,o=sources(row)
        if args.raw.stat().st_size>16384:
            raise ValueError('Bounded hybrid raw JSON file must not exceed16KiB; preserve oversized raw separately')
        raw=args.raw.read_text(encoding='utf-8')
        reviews=()
        if args.review_ledger:
            if args.review_ledger.stat().st_size>65536:raise ValueError('Review ledger exceeds capacity')
            reviews=tuple(h.SemanticDecision.model_validate_json(json.dumps(r)) for r in json.loads(args.review_ledger.read_text(encoding='utf-8')))
        save(args.output,'EVALUATION.json',h.evaluate(p,o,raw,semantic_reviews=reviews))
    files={str(p.relative_to(args.output)).replace('\\','/'):sha256(p.read_bytes()).hexdigest() for p in args.output.rglob('*.json')}
    files['source_bank_sha256']=sha256(BANK.read_bytes()).hexdigest()
    save(args.output,'FREEZE.json',files)
    print(json.dumps(dict(command=args.command,output=str(args.output),model_calls=0,files=len(files)-1)))


if __name__=='__main__':
    main()
