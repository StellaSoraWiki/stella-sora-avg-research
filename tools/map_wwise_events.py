#!/usr/bin/env python3
"""Match literal story sound-event names to wwiser TXTP event identifiers."""
import argparse, hashlib, json, re
from pathlib import Path

def event_id(name):
    h=2166136261
    for b in name.lower().encode('utf8'):
        h=((h*16777619)&0xffffffff)^b
    return h

ap=argparse.ArgumentParser()
source=ap.add_mutually_exclusive_group(required=True)
source.add_argument('--inventory',type=Path)
source.add_argument('--preroll',type=Path,help='pre-roll inventory from inventory_preroll.py')
ap.add_argument('--txtp-dir',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args()
source_path=args.inventory or args.preroll
data=json.loads(source_path.read_text(encoding='utf8'))
if args.preroll:
    names=set()
    for row in data['rows']:
        if row['cmd']!='SetAudio' or row['param'] is None: continue
        params={x['key']:x['value'] for x in row['param']['entries']}
        if params.get(1)==0 and isinstance(params.get(2),str) and params[2]: names.add(params[2])
    names=sorted(names)
else:
    names=sorted({x['param'][1] for x in data['asset_commands'] if x['cmd']=='SetAudio' and x['param'][0]==0 and x['param'][1]})
lookup={}
for path in sorted(args.txtp_dir.glob('*.txtp')):
    content=path.read_text(encoding='utf8',errors='replace')
    for found in re.findall(r'CAkEvent\[\d+\]\s+(\d+)',content):
        lookup.setdefault(int(found),[]).append({'file':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
matches=[{'name':n,'event_id':event_id(n),'matches':lookup.get(event_id(n),[])} for n in names]
result={'schema':'wwise-event-candidates-v1','inventory_sha256':hashlib.sha256(source_path.read_bytes()).hexdigest(),
        'txtp_count':len(list(args.txtp_dir.glob('*.txtp'))),'events':matches,
        'limits':'Name-derived IDs matched against wwiser output; not proof of audible asset, unique runtime behavior or successful decoding. Stop events may have no playable output.'}
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print(f'{len(names)} names, {sum(bool(x["matches"]) for x in matches)} with TXTP candidates')
