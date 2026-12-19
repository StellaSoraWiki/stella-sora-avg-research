#!/usr/bin/env python3
"""Inventory pre-boundary rows, including candidate state-setting commands.

Executes trusted Lua; this does not replay control flow or calculate state.
"""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
from lupa import LuaRuntime,lua_type

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def convert(v):
    if lua_type(v)=='table':
        keys=sorted(v.keys(),key=lambda x:(type(x).__name__,str(x)))
        return {'entries':[{'key':convert(k),'value':convert(v[k])} for k in keys]}
    if isinstance(v,(str,int,float,bool)) or v is None:return v
    raise ValueError(f'unsupported Lua type {lua_type(v)}')

ap=argparse.ArgumentParser()
ap.add_argument('--story',type=Path,required=True);ap.add_argument('--boundary',type=int,required=True)
ap.add_argument('--output',type=Path,required=True)
a=ap.parse_args();lua=LuaRuntime(unpack_returned_tuples=True)
load=lua.eval('function(s) local f,e=load(s,"trusted_story","t",{}); if not f then error(e) end; return f() end')
rows=load(a.story.read_text(encoding='utf8'))
if a.boundary<1 or a.boundary>len(rows):raise ValueError('boundary outside story')
out=[]; counts=Counter(); controls=[]
for i in range(1,a.boundary):
    row=rows[i]; cmd=row['cmd'];counts[cmd]+=1
    out.append({'row_1based':i,'cmd':cmd,'param':convert(row['param'])})
    if cmd in ('Jump','IfTrue','EndIf','IfUnlock','IfUnlockElse','IfUnlockEnd','SetGroupId','End',
               'SetChoiceBegin','SetChoiceJumpTo','SetMajorChoice','SetMajorChoiceJumpTo'):
        controls.append({'row_1based':i,'cmd':cmd})
result={'schema':'preroll-inventory-v1','story':str(a.story),'story_sha256':sha(a.story),
        'boundary_row_1based':a.boundary,'preroll_rows':len(out),'lua_version':lua.eval('_VERSION'),
        'counts':dict(sorted(counts.items())),'candidate_control_flow':controls,'rows':out,
        'limits':'Linear evaluated-table inventory only, not a replay, snapshot, execution path or proof of initial state. Lua values lose source comments, syntax and explicit nils. Control-flow list is not exhaustive.'}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(f'{len(out)} pre-boundary rows; {len(controls)} candidate control-flow rows')
