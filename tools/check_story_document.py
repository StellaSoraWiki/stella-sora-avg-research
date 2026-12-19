#!/usr/bin/env python3
"""Exercise byte-preserving story edits and survey the localized config corpus."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime
from story_document import DocumentError, StoryDocument


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', type=Path, default=Path('/tmp/ss-lua-research'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    lua = LuaRuntime(unpack_returned_tuples=True)
    cases = []
    for name, row, arg in [('CG_disc4055',381,8), ('DP_multi01',4,8)]:
        path = args.repo / 'Lua/Game/UI/Avg/_en/Config' / (name+'.lua')
        source = path.read_bytes()
        doc = StoryDocument(source)
        node = doc.argument(row,arg)
        replacement = 'Edited "dialogue" \\ test\n海\x00end'
        output = doc.replace(node,replacement)
        before, after = source[:node.start_byte], source[node.end_byte:]
        assert output.startswith(before) and output.endswith(after)
        reloaded = StoryDocument(output)
        assert len(reloaded.rows)==len(doc.rows)
        evaluated = lua.execute(output.decode('utf8'))  # trusted fixture and generated literal only
        assert evaluated[row]['param'][arg] == replacement
        assert doc.source == source
        cases.append({'name':name,'rows':len(doc.rows),'row':row,'argument':arg,
                      'input_sha256':sha(source),'output_sha256':sha(output), 'passed':True})
    source = ('-- header\r\nreturn {\r\n'
              ' {cmd="Mystery", param={nil, "nil", false, 0, "a", --keep\r\n'
              ' [=[long\nstring]=]}, extra={thing=true}}, -- tail\r\n}\r\n').encode()
    doc=StoryDocument(source)
    node=doc.argument(1,5)
    output=doc.replace(node,'quote" slash\\\n世界\x01')
    assert output[:node.start_byte] == source[:node.start_byte]
    assert output.endswith(source[node.end_byte:])
    tbl=lua.execute(output.decode())
    assert tbl[1].param[1] is None and tbl[1].param[2]=='nil' and tbl[1].param[3] is False
    assert tbl[1].param[5]=='quote" slash\\\n世界\x01' and tbl[1].extra.thing is True
    cases.append({'name':'comments, CRLF, long strings, nil holes, unknown fields and Unicode','passed':True})
    def rejected(source, row=1, arg=1, do_replace=False):
        try:
            doc=StoryDocument(source)
            node=doc.argument(row,arg)
            if do_replace: doc.replace(node,'x')
        except DocumentError:
            return
        raise AssertionError('expected explicit rejection')
    rejected(b'return {{cmd="X",param={[1]=2}}}')
    rejected(b'return {{cmd="X",param={foo()}}}', do_replace=True)
    rejected(b'return {{cmd="X",param={1}, ["param"]={2}}}')
    rejected(b'local x=1; return {{cmd="X",param={1}}}')
    rejected(b'return {{cmd="X",param={1}}')
    cases.append({'name':'keyed parameters, computed row keys, expressions, executable module and syntax errors rejected','passed':True})
    errors=Counter(); samples={}; total=0; parsed=0
    for path in sorted((args.repo / 'Lua/Game/UI/Avg').glob('_*/Config/*.lua')):
        total+=1
        try:
            StoryDocument(path.read_bytes())
            parsed+=1
        except (DocumentError,UnicodeError) as e:
            key=str(e); errors[key]+=1; samples.setdefault(key,str(path.relative_to(args.repo)))
    report={'schema':'story-document-check-v1','lua_version':lua.eval('_VERSION'),
            'cases':cases,'corpus':{'files':total,'accepted':parsed,'rejected':total-parsed,
                                   'reasons':dict(sorted(errors.items())),'samples':samples},
            'limits':'Syntactic acceptance only; no full-corpus semantic, edit, export, runtime, or installed-game loader verification. Real fixture Lua is trusted; edits remain in memory.'}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(f'{len(cases)} case groups passed; corpus {parsed}/{total} accepted, {total-parsed} rejected')


if __name__=='__main__':
    main()
