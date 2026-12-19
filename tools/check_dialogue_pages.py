#!/usr/bin/env python3
"""Compare portable page segmentation against the pinned original Lua code."""
import argparse
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime
from dialogue_pages import segment_pages

root=Path('/tmp/ss-lua-research/Lua')
ctrl=root/'Game/UI/Avg/Avg_4_TalkCtrl.lua'
functions=root/'functions.lua'
stories={'fleeting':root/'Game/UI/Avg/_en/Config/CG_disc4055.lua',
         'commission':root/'Game/UI/Avg/_en/Config/DP_multi01.lua'}
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
f=functions.read_text(encoding='utf8');fs=f[f.index('function string.split('):f.index('\nfunction string.ltrim(')]
s=ctrl.read_text(encoding='utf8'); start=s.index('    local tb_P = string.split(sContent, self.sParagraphSignal)');end=s.index('    self.sPartialContent = self.sNone',start)
block=s[start:end]
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute(fs+'\nfunction source_pages(sContent,nType)\nlocal self={tbPage={},sParagraphSignal="==P==",sBreakSignal="==B==",sWaitSignal="==W=="}\n'+block+'\nreturn self.tbPage\nend')
source=lua.globals().source_pages

def check(content,kind):
    result=source(content,kind)
    actual=[{'text':result[i][1],'kind':result[i][2]} for i in range(1,len(result)+1)]
    expected=segment_pages(content,kind)
    assert actual==expected, {'content':content,'type':kind,'source':actual,'portable':expected}
    return actual

examples=['','==P==','==B====W==','A==W==B==B==C==P==D','==W==tail','head==W==','a==P====P==b','水==W==beach']
cases=[{'input':v,'type':kind,'pages':check(v,kind)} for v in examples for kind in (0,10)]
load=lua.eval('function(s) return assert(load(s,"fixture","t",{}))() end')
fixtures={}
for name,path in stories.items():
    data=load(path.read_text(encoding='utf8')); count=0; examples_out=[]
    for i in range(1,len(data)+1):
        row=data[i]
        if row['cmd']!='SetTalk':continue
        param=row['param']; kind=param[1]
        if kind in (3,8):continue
        # Raw localized text fields test segmentation only, before substitutions.
        for field in (3,7,8,9):
            text=param[field]
            if not isinstance(text,str):continue
            pages=check(text,kind);count+=1
            if name=='fleeting' and i==381 and field==8:
                examples_out.append({'row':i,'field':field,'text':text,'pages':pages})
    fixtures[name]={'checked_string_fields':count,'examples':examples_out}
report={'schema':'avg-dialogue-page-check-v1','sources':{str(x.relative_to(root)):hashlib.sha256(x.read_bytes()).hexdigest() for x in (ctrl,functions,*stories.values())},
 'lua_version':lua.eval('_VERSION'),'synthetic':cases,'fixtures':fixtures,
 'limits':'Source split loop compared to independent Python implementation. Fixture fields are raw, not full localization/substitution or execution. Subtitle types, audio and actual reveal/timers excluded.'}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(len(cases),'synthetic checks;',sum(v['checked_string_fields'] for v in fixtures.values()),'fixture text-field comparisons')
