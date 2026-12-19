#!/usr/bin/env python3
"""Cross-check independent choice indexes against original Lua preprocessing."""
import argparse
import hashlib
import json
from pathlib import Path
from choice_targets import init_lua, load_story, select_view, index_view, original_view_index

ROOT=Path('/tmp/ss-lua-research/Lua/Game/UI/Avg')
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,default=ROOT)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
lua=init_lua(a.root/'AvgPanel.lua')
load=lua.eval('function(s) return assert(load(s,"synthetic","t",{}))() end')
cases=[]
def verify(name,story,head='',group=None):
    expected=index_view(select_view(lua,story,head,group))
    actual=original_view_index(lua,story,head,group)
    if actual != expected:
        raise AssertionError(f'{name}: source={actual!r}; independent={expected!r}')
    return expected

synthetic=load('''return {
 {cmd='SetChoiceBegin',param={'g'}},
 {cmd='SetChoiceJumpTo',param={'g',1}},
 {cmd='SetChoiceJumpTo',param={'g','1'}},
 {cmd='SetChoiceJumpTo',param={'g','1'}},
 {cmd='SetMajorChoice',param={2}},
 {cmd='SetMajorChoiceJumpTo',param={2,'a'}},
 {cmd='SetPhoneMsgChoiceEnd',param={'p'}},
 {cmd='SetPersonalityChoiceEnd',param={'x'}},
 {cmd='End'},
 {cmd='SetChoiceEnd',param={'g'}},
 {cmd='SetChoiceBegin',param={'after'}} }''')
r=verify('typed and first end',synthetic)
assert r['first_end']==9
ordinary=r['families']['ordinary'][0]
assert ordinary['end']==0 and ordinary['targets']==[
 {'option':{'type':'number','value':1},'ordinal':2},
 {'option':{'type':'string','value':'1'},'ordinal':4}]
cases.append({'case':'distinct numeric/string keys, duplicate target, four families and first End','passed':True})
# Reusing a panel differs from an index constructed from a fresh panel.
reused=lua.eval('setmetatable({sAvgId="same"},{__index=AvgPanel})')
lua.globals().storyFixture=load("return {{cmd='SetChoiceBegin',param={'old'}},{cmd='SetPhoneMsgChoiceBegin',param={'old'}},{cmd='End'}}")
reused.RequireAndPreProcAvgConfig(reused,'fixture','',None)
lua.globals().storyFixture=load("return {{cmd='End'}}")
reused.RequireAndPreProcAvgConfig(reused,'fixture','',None)
assert reused['tbChoiceTarget']['same']['old']['nBeginCmdId']==1
assert reused['tbPhoneMsgChoiceTarget']['old'] is None
cases.append({'case':'reused panel retains ordinary targets but resets phone targets','passed':True})
commission=load_story(lua,a.root/'_en/Config/DP_multi01.lua')
for group in ['1','2','PLAY_ALL_PLAY_ALL','missing']:
    r=verify('commission '+group,commission,'DP',group)
    cases.append({'case':'commission filtered group '+group,'passed':True,'first_end':r['first_end']})
files=sorted(a.root.glob('_*/Config/*.lua'))
failures=[]; successful=0; with_choices=0
for path in files:
    try:
        story=load_story(lua,path)
        r=verify(str(path.relative_to(a.root)),story)
        successful+=1
        with_choices+=any(r['families'].values())
    except Exception as exc:
        failures.append({'file':str(path.relative_to(a.root)),'error':str(exc).splitlines()[0]})
report={'schema':'avg-choice-index-check-v1','source_sha256':hashlib.sha256((a.root/'AvgPanel.lua').read_bytes()).hexdigest(),
        'lua_version':lua.eval('_VERSION'),'synthetic_and_filtered_cases':cases,
        'corpus':{'glob':'_*/Config/*.lua','files':len(files),'matches':successful,'files_with_indexed_choices':with_choices,'failures':failures},
        'limits':'Fresh panel per story; original Lua preprocessing and independent Python indexing compared for four choice maps only. '
                 'Trusted source evaluation under Lua 5.5; no running game, control flow or visuals.'}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(f'{len(cases)} synthetic/filtered checks; {successful}/{len(files)} corpus files matched; {len(failures)} failures')
if failures: print('First failures:',failures[:5])
