#!/usr/bin/env python3
"""Probe original SetTalk mode routing and link it to extracted prefab assets.

Runs trusted pinned Lua with stubs; does not render or emulate Unity.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime

root=Path('/tmp/ss-lua-research/Lua/Game/UI/Avg')
controller=root/'Avg_4_TalkCtrl.lua'
panel=root/'AvgPanel.lua'
components=Path('research/assets/viewer-ui/viewer-ui-components.json')
sprites=Path('research/assets/viewer-ui/sprites-manifest.json')
stories={'fleeting':root/'_en/Config/CG_disc4055.lua','commission':root/'_en/Config/DP_multi01.lua'}
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
s=controller.read_text(encoding='utf8')
a=s.index('function Avg_4_TalkCtrl:SetTalk(tbParam)')
b=s.index('  canvasGroup.transform:SetAsLastSibling()',a)
# Return the locals at the routing boundary. Remaining SetTalk behavior is not run.
fragment=s[a:b]+'''  return {group=canvasGroup.name, text=self.curTMP.name,
   name=txtName and txtName.name or nil, nameBackground=imgNameBg and imgNameBg.name or nil,
   waiting=trWaitingParent.name, logType=self.tbLogData.nType,
   white=self.bWhite==true, inL2DTalk=self.bInL2DTalk==true,
   pageSound=self.bNeedPlayPageSound==true, delay=nDelayTime, fixTextY=bFixTmpPosY==true}
end\n'''
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute('''Avg_4_TalkCtrl={}; AllEnum={AvgLogType={Talk='Talk',Thought='Thought',Voiceover='Voiceover'}}
function AdjustMainRoleAvgCharId(s) return s end
function ProcAvgTextContentFallback(_,_,_,_,_,f,_) return f or '' end
function ProcAvgTextContent(s) return s end
function makeCtrl()
 local n=setmetatable({}, {__index=function(t,k)
   local v={name=k,transform={name=k..'.transform'},SetActive=function() end}; rawset(t,k,v); return v end})
 return {_mapNode=n,_panel={sTxtLan='EN',sVoLan='JP',bIsPlayerMale=false,nCurLanguageIdx=1},
   gameObject={transform={name='rootTransform'}},sAutoParagraphSignal='==AUTO==',
   sCenterBgOff='==CENTERBG_OFF==',sNone='',nContentTextDelay_1=0.03,nContentTextDelay_2=0.06,
   _CheckLogBtnForceDisable=function() end}
end
'''+fragment)
probe=lua.eval('''function(i) local o=makeCtrl(); return Avg_4_TalkCtrl.SetTalk(o,{i,'avg1_160','',0,'',false,'','sample',''}) end''')
expected=['Talk','SayThink','SayThink','Film','Dialog_1L','Dialog_1R','Dialog_2L','Dialog_2R','Center','CGTalk','FS','CGTalk']
# Translate source controller fields to asset prefab names; the assignment itself is explicit.
asset_node={'Talk':'----Talk----','SayThink':'----SayThink----','Film':'----Film----','Dialog_1L':'----Dialog_1L----',
'Dialog_1R':'----Dialog_1R----','Dialog_2L':'----Dialog_2L----','Dialog_2R':'----Dialog_2R----',
'Center':'----Center----','CGTalk':'----CGTalk----','FS':'----FullScreen----'}
prefab=json.loads(components.read_text(encoding='utf8'))['prefabs']['avg_4_talk']['nodes']
manifest=json.loads(sprites.read_text(encoding='utf8'))
modes=[]
for i,name in enumerate(expected):
    actual=probe(i)
    assert actual['group']=='canvasGroup_'+name, (i,actual['group'])
    found=[n for n in prefab if n['name']==asset_node[name]]
    assert len(found)==1, (i,name,len(found))
    node=found[0]; prefix=node['path']+'/'
    dependencies=[]
    for sp in manifest:
        uses=[use for use in sp.get('uses',[]) if use.startswith(prefix)]
        if uses:
            dependencies.append({'name':sp.get('name'), 'dependency':sp.get('dep'), 'path_id':sp.get('path_id'),
                'exported':sp.get('exported'), 'unresolved':sp.get('unresolved',False), 'uses':sorted(uses)})
    dependencies.sort(key=lambda d:(str(d['name']),str(d['dependency']),str(d['path_id'])))
    modes.append({'type':i,'controller_fields':{k:actual[k] for k in ['group','text','name','nameBackground','waiting','logType','white','inL2DTalk','pageSound','delay','fixTextY']},
        'prefab_node':node['path'],'serialized_active':node['active'],'transform':node.get('transform'), 'sprite_dependencies':dependencies})
# Examine raw requested slice and actual group-selection view, preserving their distinct ordinals.
p=panel.read_text(encoding='utf8');start=p.index('function AvgPanel:ParseGroup(');end=p.index('\nfunction AvgPanel:FindCmdProcFunc',start)
lua.execute('AvgPanel={}\n'+p[start:end])
load=lua.eval('function(s) local f,e=load(s,"fixture","t",{}); if not f then error(e) end; return f() end')
fixture_results={}
for name,path in stories.items():
    cfg=load(path.read_text(encoding='utf8'))
    if name=='commission':
        cfg=lua.globals().AvgPanel.ParseGroup(lua.globals().AvgPanel,cfg,'DP','1'); first=1; last=len(cfg)
        scope='DP group 1 selected execution view'
    else:
        first=357; last=635; scope='raw source ordinals 357–635 inclusive'
    rows=[]
    for i in range(first,last+1):
        row=cfg[i]
        if row and row['cmd']=='SetTalk': rows.append({'ordinal':i,'type':row['param'][1]})
    fixture_results[name]={'scope':scope,'count':len(rows),'types':dict(sorted(Counter(str(r['type']) for r in rows).items())), 'rows':rows}
report={'schema':'avg-talk-mode-probe-v1','source_sha256':hashlib.sha256(controller.read_bytes()).hexdigest(),
 'panel_sha256':hashlib.sha256(panel.read_bytes()).hexdigest(), 'prefab_export_sha256':hashlib.sha256(components.read_bytes()).hexdigest(),
 'sprite_manifest_sha256':hashlib.sha256(sprites.read_bytes()).hexdigest(),
 'fixture_sha256':{k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in stories.items()},
 'lua_version':lua.eval('_VERSION'),'modes':modes,'fixtures':fixture_results,
 'limits':'Executes the routing prefix of source SetTalk with stubbed UI and constants; joins installed prefab by node name. '
 'Fixture counts are inventories, not played traces. No runtime visual, Unity layout, or source/build version equivalence verified.'}
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('12 source mode routes checked;',fixture_results['fleeting']['count'],'Fleeting SetTalk rows;',fixture_results['commission']['count'],'commission SetTalk rows')
