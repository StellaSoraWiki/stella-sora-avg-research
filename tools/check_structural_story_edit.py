#!/usr/bin/env python3
"""Check source-preserving structural edits on trusted fixtures and synthetic Lua."""
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime
from story_document import StoryDocument, DocumentError

lua=LuaRuntime(unpack_returned_tuples=True)
equal=lua.eval('''function(a,b)
 local function eq(x,y)
  if type(x) ~= type(y) then return false end
  if type(x) ~= 'table' then return x==y end
  for k,v in pairs(x) do if not eq(v,y[k]) then return false end end
  for k,_ in pairs(y) do if x[k]==nil then return false end end
  return true
 end
 return eq(a,b)
end''')
load=lua.eval('function(s) return assert(load(s,"fixture","t",{}))() end')
def rows(source):
    data=load(source.decode('utf8')); return [data[i] for i in range(1,len(data)+1)]
def same(a,b):
    assert len(a)==len(b),(len(a),len(b))
    for i,(x,y) in enumerate(zip(a,b),1):assert equal(x,y),f'row {i} differs'

testrow=b'{cmd="Unknown_\\xe6\\xb5\\xb7", param={nil, "nil", false, 0}, extra={z=9}}'
newrow=rows(b'return {'+testrow+b'}')[0]
root=Path('/tmp/ss-lua-research/Lua/Game/UI/Avg/_en/Config')
paths=[root/'CG_disc4055.lua',root/'DP_multi01.lua']
cases=[]
for path in paths:
    source=path.read_bytes(); doc=StoryDocument(source); original=rows(source); n=len(original)
    for index in sorted({1,n//2,n}):
        result=doc.delete_row(index)
        same(rows(result),original[:index-1]+original[index:])
        assert len(StoryDocument(result).rows)==n-1
    for before in sorted({1,n//2,n+1}):
        result=doc.insert_row(before,testrow)
        same(rows(result),original[:before-1]+[newrow]+original[before-1:])
    for index,before in [(1,n+1),(n,1),(n//2,2),(2,n//2)]:
        result=doc.move_row(index,before)
        reordered=original.copy(); item=reordered.pop(index-1)
        pos=before-1 if before<=index else before-2
        reordered.insert(pos,item)
        same(rows(result),reordered)
        assert StoryDocument(result).row_source(pos+1)==doc.row_source(index)
    cases.append({'fixture':path.name,'source_sha256':hashlib.sha256(source).hexdigest(),'rows':n,
                  'delete_positions':3,'insert_positions':3,'moves':4})

sources=[b'return {}',b'return {{cmd="a"}}',b'return {{cmd="a"},}',b'return {{cmd="a"};{cmd="b"}}',
         b'-- header\r\nreturn {\r\n --before\r\n {cmd="a", inner={nil, "nil"}}, --tail\r\n {cmd="b"} --before-sep\r\n ; --end\r\n}\r\n']
for src in sources:
    doc=StoryDocument(src); original=rows(src); n=len(original)
    for before in range(1,n+2):
        out=doc.insert_row(before,testrow);same(rows(out),original[:before-1]+[newrow]+original[before-1:])
    for i in range(1,n+1):
        out=doc.delete_row(i);same(rows(out),original[:i-1]+original[i:])
        if b'--before' in src:
            for comment in (b'-- header',b'--before',b'--tail',b'--before-sep',b'--end'):assert comment in out
    for i in range(1,n+1):
        for before in range(1,n+2):
            out=doc.move_row(i,before);expected=original.copy();v=expected.pop(i-1);pos=before-1 if before<=i else before-2;expected.insert(pos,v)
            same(rows(out),expected)
# Comments inside a moved row move with its exact row source; exterior comments do not move.
src=b'return {\n-- exterior A\n{cmd="A", -- interior A\n param={1}},\n-- exterior B\n{cmd="B"}\n}'
doc=StoryDocument(src);out=doc.move_row(1,3)
assert StoryDocument(out).row_source(2)==doc.row_source(1)
assert out.index(b'-- exterior A') < out.index(b'-- exterior B') < out.index(b'-- interior A')
for bad in [b'{cmd="x"},',b'{cmd="x"}, {cmd="y"}',b'--c\n{cmd="x"}',b'{cmd="x"} --trailer',b'foo()']:
    try: StoryDocument(b'return {}').insert_row(1,bad)
    except DocumentError: pass
    else: raise AssertionError(f'must reject {bad!r}')
for op in [lambda:StoryDocument(b'return {}').delete_row(1),lambda:StoryDocument(b'return {}').insert_row(0,testrow),
           lambda:StoryDocument(b'return {{}}').move_row(1,3)]:
    try:op()
    except DocumentError:pass
    else:raise AssertionError('expected range error')
report={'schema':'structural-story-edit-check-v1','lua_version':lua.eval('_VERSION'),'fixtures':cases,
 'synthetic_checks':['empty, single and multi-row tables','comma and semicolon separators','trailing separators',
 'external comments and CRLF','all short-list moves','internal row trivia moves; external comments stay','reject invalid insertions and ranges'],
 'limits':'Original and edited trusted Lua evaluated with Lua 5.5; selected fixtures and synthetic cases only. '
 'No arbitrary-code execution safety, full-corpus edit survey, game loader or stable row identities.'}
Path('research/tests/structural-story-edit-results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('20 real fixture structural edits and synthetic edge cases passed')
