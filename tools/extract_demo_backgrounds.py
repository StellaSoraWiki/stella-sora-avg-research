#!/usr/bin/env python3
"""Locate and extract selected original background textures from installed bundles."""
import argparse, glob, hashlib, json, pathlib, UnityPy
p=argparse.ArgumentParser(); p.add_argument('--bundles', default='/srv/StellaSora/Persistent_Store/AssetBundles'); p.add_argument('--out',required=True); a=p.parse_args()
out=pathlib.Path(a.out); out.mkdir(parents=True,exist_ok=True)
wanted={'beach_wasteland_daylight','view_sea_daylight','view_sea_underwater'}; result={}; errors=[]
for name in sorted(glob.glob(a.bundles+'/imageavg-*.unity3d')):
 try:
  env=UnityPy.load(name)
  for obj in env.objects:
   if obj.type.name!='Texture2D': continue
   data=obj.read()
   if data.m_Name in wanted:
    target=out/(data.m_Name+'.png'); data.image.save(target)
    result[data.m_Name]={'bundle':name,'bundle_sha256':hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest(),'path_id':obj.path_id,'image':str(target),'size':list(data.image.size)}
  if wanted <= result.keys(): break
 except Exception as exc: errors.append({'bundle':name,'error':str(exc)})
(out/'manifest.json').write_text(json.dumps({'assets':result,'errors':errors,'missing':sorted(wanted-result.keys())},indent=2)+'\n')
print(json.dumps({'found':list(result),'missing':sorted(wanted-result.keys()),'errors':len(errors)}))
