#!/usr/bin/env python3
"""Check original text-language fallback on selected cases and real story rows."""
import hashlib, json
from pathlib import Path
from lupa import LuaRuntime

root=Path('/tmp/ss-lua-research/Lua')
utils=root/'utils.lua'
src=utils.read_text(encoding='utf8')
start=src.index('function ProcAvgTextContentFallback(')
end=src.index('\nfunction AdjustMainRoleAvgCharId(',start)
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute('AllEnum={Language={CN="CN",JP="JP",TW="TW",EN="EN",KR="KR"}}; MULTI_LANGUAGE_GENDER_TEXT_COMPATIBLE=false\n'+src[start:end])
fn=lua.globals().ProcAvgTextContentFallback
cases=[]
for text,voice,male,compat,expected in [
 ('EN','JP',False,False,'jf'),('EN','JP',True,False,'jm'),
 ('EN','CN',False,False,'cf'),('EN','CN',True,False,'cm'),
 ('CN','JP',True,False,'jm'),('JP','CN',True,False,'jm'),
 ('ZZ','JP',False,False,''),
]:
 lua.globals().MULTI_LANGUAGE_GENDER_TEXT_COMPATIBLE=compat
 actual=fn(text,voice,male,'cf','cm','jf','jm')
 assert actual==expected
 cases.append({'text':text,'voice':voice,'male':male,'compat':compat,'result':actual})
lua.globals().MULTI_LANGUAGE_GENDER_TEXT_COMPATIBLE=True
assert fn('EN','JP',True,'cf','cm','','')=='cm'
assert fn('JP','JP',False,'cf','cm','','')=='cf'
cases.extend([{'case':'EN compatibility fallback to male CN','result':'cm'}, {'case':'JP compatibility fallback to female CN','result':'cf'}])
fixtures=[]
for file,row in [('CG_disc4055.lua',381),('DP_multi01.lua',4)]:
 p=root/'Game/UI/Avg/_en/Config'/file
 data=lua.execute(p.read_text(encoding='utf8')); item=data[row]; a=item.param
 chosen=fn('EN','JP',False,a[3],a[7],a[8],a[9])
 assert chosen==a[8] and chosen!=''
 fixtures.append({'file':file,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'row':row,'selected_argument':8,'text':chosen})
out={'schema':'dialogue-fallback-check-v1','utils_sha256':hashlib.sha256(utils.read_bytes()).hexdigest(),
     'lua_version':lua.eval('_VERSION'),'cases':cases,'fixtures':fixtures,
     'limits':'Selected source-method cases in Lua 5.5; game locale constants, text substitutions, voice playback, page timing and installed build are not verified.'}
Path('research/tests/dialogue-fallback-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(f'{len(cases)} fallback cases and {len(fixtures)} fixture selections passed')
