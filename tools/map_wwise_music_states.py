#!/usr/bin/env python3
"""Map story music state names to wwiser descriptions and local streamed media."""
import argparse, hashlib, json, re
from pathlib import Path
def event_id(name):
    h=2166136261
    for b in name.lower().encode('utf8'):
        h=((h*16777619)&0xffffffff)^b
    return h

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

ap=argparse.ArgumentParser()
ap.add_argument('--inventory',type=Path,required=True)
ap.add_argument('--txtp-dir',type=Path,required=True)
ap.add_argument('--media-dir',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args()
data=json.loads(args.inventory.read_text(encoding='utf8'))
names=sorted({x['param'][3] for x in data['asset_commands'] if x['cmd']=='SetBGM' and x['param'][0]==0 and x['param'][3]})
files=sorted(args.txtp_dir.glob('*.txtp'))
result=[]
for name in names:
    ident=event_id(name); matches=[]
    for path in files:
        if not re.search(r'\(\d+='+str(ident)+r'\)',path.name): continue
        text=path.read_text(encoding='utf8',errors='replace')
        media=[]
        for n in sorted(set(re.findall(r'(?i)\bwem/(\d+\.wem)',text))):
            f=args.media_dir/n
            media.append({'name':n,'exists':f.is_file(),'sha256':sha(f) if f.is_file() else None})
        matches.append({'txtp':str(path),'sha256':sha(path),'media':media})
    result.append({'name':name,'state_id':ident,'candidates':matches})
out={'schema':'wwise-music-candidates-v1','inventory_sha256':sha(args.inventory),'txtp_count':len(files),'states':result,
     'limits':'Filename state mapping from wwiser output; no proof of runtime state group, mixing, random choice, loop duration or installed-build equivalence.'}
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print(f'{len(result)} states, {sum(bool(x["candidates"]) for x in result)} with candidates')

