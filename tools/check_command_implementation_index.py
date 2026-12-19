#!/usr/bin/env python3
"""Check pinned method locators and selected forwarding joins in generated index."""
import hashlib
import json
from pathlib import Path

root=Path('/tmp/ss-lua-research')
index=json.loads(Path('research/commands/implementation-index.json').read_text())
catalog=json.loads(Path('research/commands/reconciled-commands.json').read_text())
assert [v['name'] for v in index['commands']]==[v['name'] for v in catalog['commands']]
checked=0
for cmd in index['commands']:
    h=cmd['runtime_handler']
    if not h:continue
    assert h['status']=='method_found'
    lines=(root/h['path']).read_bytes().splitlines(keepends=True)
    begin=h['start_line']-1;end=h['end_line']
    body=b''.join(lines[begin:end]).rstrip(b'\r\n')
    assert lines[begin].startswith(('function '+h['symbol']+'(').encode()),cmd['name']
    assert hashlib.sha256(body).hexdigest()==h['function_sha256'],cmd['name']
    checked+=1
byname={c['name']:c for c in index['commands']}
assert checked==70
assert byname['SetBg']['runtime_handler']['lexical_forwarded_tbParam_calls']==['_RemapCmdProcFunc']
assert byname['CtrlBg']['runtime_handler']['lexical_forwarded_tbParam_calls']==['_RemapCmdProcFunc']
assert byname['SetTalk']['runtime_handler']['lexical_tbParam_indices']==list(range(1,10))
assert byname['Wait']['runtime_handler']['lexical_forwarded_tbParam_calls']==[]
assert {n for n,c in byname.items() if c['runtime_handler'] is None}=={'SetBubble','SetBubbleUIType'}
assert all(len(byname[n]['separate_bubble_player_evidence'])==2 for n in ('SetBubble','SetBubbleUIType'))
report={'schema':'command-implementation-index-check-v1','index_sha256':hashlib.sha256(Path('research/commands/implementation-index.json').read_bytes()).hexdigest(),
 'checks':['catalog command order and count','70 pinned function header and body hashes','selected forwarding and parameter hints','two bubble-player cross references'],
 'limits':'File/line and selected metadata consistency only; method semantics, runtime availability, source/game equivalence and exhaustive lexical matches are not proven.'}
Path('research/tests/command-implementation-index-results.json').write_text(json.dumps(report,indent=2)+'\n')
print('70 method spans and selected command joins passed')
