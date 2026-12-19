#!/usr/bin/env python3
"""Reconcile extracted editor form hierarchy with the source command catalog."""
import argparse,hashlib,json
from pathlib import Path

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser()
ap.add_argument('--hierarchy',type=Path,required=True)
ap.add_argument('--catalog',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
a=ap.parse_args()
h=json.loads(a.hierarchy.read_text(encoding='utf8'))
c=json.loads(a.catalog.read_text(encoding='utf8'))
nodes={}
def walk(n,path):
    path=path+'/'+n['name']; nodes[path]=n
    for child in n.get('children',[]):walk(child,path)
walk(h['tree'],'')
grids={'command_config':'/AvgEditorUI/goCmdConfig/svCmdList/grid',
       'full_parameter':'/AvgEditorUI/goFullParam/trCmdFullRoot/grid_full'}
controls={'TMP_Dropdown','Dropdown','TMP_InputField','InputField','Toggle','Button','Slider'}
forms=[]
for kind,path in grids.items():
    for form in nodes[path].get('children',[]):
        found=[]
        def scan(node,rel):
            rel=rel+'/'+node['name']
            for comp in node.get('components',[]):
                typ=comp.get('script_name') or comp.get('script') or comp.get('type')
                if typ in controls:found.append({'path':rel,'type':typ})
            for child in node.get('children',[]):scan(child,rel)
        scan(form,'')
        forms.append({'grid':kind,'name':form['name'],'path':path+'/'+form['name'],
                      'has_parse_component':any(x.get('script')=='AvgEditorParseCmd' for x in form.get('components',[])),
                      'controls':found})
names={x['name'] for x in c['commands']}
for f in forms:f['in_source_catalog']=f['name'] in names
res={'schema':'editor-prefab-reconciliation-v1','hierarchy_sha256':sha(a.hierarchy),'catalog_sha256':sha(a.catalog),
     'bundle':h.get('bundle'),'asset':h.get('asset'),'forms':forms,
     'limits':'Hierarchy names and selected component classes only; source and installed prefab versions may differ. Form presence does not prove editor access, valid handlers, labels, behavior or visual appearance.'}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(f'{len(forms)} direct grid children; {sum(x["has_parse_component"] for x in forms)} have AvgEditorParseCmd')
