#!/usr/bin/env python3
"""Find straightforward source editor field reads and candidate prefab paths."""
import argparse,hashlib,json,re
from pathlib import Path

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser()
ap.add_argument('--source',type=Path,required=True)
ap.add_argument('--forms',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
a=ap.parse_args()
lines=a.source.read_text(encoding='utf8').splitlines()
forms=json.loads(a.forms.read_text(encoding='utf8'))['forms']
matches=[]; active=None
start=re.compile(r'^function CmdInfo\.ParseParam_(\w+)\(')
assign=re.compile(r'^\s*tbParam\[(\d+)\]\s*=\s*ctrl:(\w+)\(tr,\s*"([^"]+)"')
for line_no,line in enumerate(lines,1):
    m=start.match(line)
    if m: active=m.group(1); continue
    if line.startswith('function '): active=None
    m=assign.match(line) if active else None
    if not m: continue
    index,getter,path=int(m.group(1)),m.group(2),m.group(3)
    candidates=[]
    for form in forms:
        if form['name']!=active: continue
        for control in form['controls']:
            if control['path'].endswith('/'+path):
                candidates.append({'grid':form['grid'],'form_path':form['path'],'control':control})
    matches.append({'command':active,'index':index,'source_line':line_no,'getter':getter,
                    'relative_path':path,'candidate_controls':candidates})
output={'schema':'editor-field-candidates-v1','source_sha256':sha(a.source),'forms_sha256':sha(a.forms),
        'assignments':matches,'limits':'Line-pattern scan of direct assignments only; conditional branches, helper methods, nested or dynamic paths and multiple languages may be missed. Suffix matches are candidates, not proof of binding. Installed prefab and source may differ.'}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(f'{len(matches)} direct field reads; {sum(bool(x["candidate_controls"]) for x in matches)} with prefab candidates')
