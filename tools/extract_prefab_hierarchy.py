#!/usr/bin/env python3
"""Extract transform hierarchy and component names from local Unity bundles (UnityPy)."""
import argparse, json, pathlib, UnityPy
p=argparse.ArgumentParser(); p.add_argument('bundle'); p.add_argument('asset_suffix'); p.add_argument('output'); a=p.parse_args()
e=UnityPy.load(a.bundle); matches=[(k,v) for k,v in e.container.items() if k.endswith(a.asset_suffix.lower())]
if len(matches)!=1: raise SystemExit(f'Expected one matching asset, got {len(matches)}')
k,obj=matches[0]; root=obj.read()
def vec(v): return None if v is None else {key:getattr(v,key) for key in ('x','y','z','w') if hasattr(v,key)}
def walk(go, depth=0):
 if depth>100: raise RuntimeError('Hierarchy too deep')
 data={'name':go.m_Name,'active':go.m_IsActive,'components':[]}; transform=None
 for pair in go.m_Component:
  try:
   c=pair.component.read(); ty=type(c).__name__; entry={'type':ty,'path_id':pair.component.path_id}
   if ty in ('Transform','RectTransform'): transform=c
   if ty=='MonoBehaviour':
    try:
     script=c.m_Script.read(); entry['script']=getattr(script,'m_ClassName',None); entry['script_name']=getattr(script,'m_Name',None)
    except Exception: entry['script']='unresolved'
   data['components'].append(entry)
  except Exception as ex: data['components'].append({'error':str(ex)})
 if transform:
  data['transform']={key:vec(getattr(transform,key,None)) for key in ('m_LocalPosition','m_LocalRotation','m_LocalScale','m_AnchorMin','m_AnchorMax','m_Pivot','m_SizeDelta','m_AnchoredPosition')}
  data['children']=[]
  for ptr in transform.m_Children:
   try: data['children'].append(walk(ptr.read().m_GameObject.read(),depth+1))
   except Exception as ex: data['children'].append({'error':str(ex)})
 return data
output={'bundle':a.bundle,'asset':k,'tree':walk(root)}
pathlib.Path(a.output).write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n')
print(k)
