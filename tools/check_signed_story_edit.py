#!/usr/bin/env python3
"""Verify signed numeric source edits on the real story and synthetic cases."""
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime
from story_document import StoryDocument, DocumentError

story = Path('/tmp/ss-lua-research/Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua')
source = story.read_bytes()
doc = StoryDocument(source)
node = doc.argument(522, 16)
assert source[node.start_byte:node.end_byte] == b'-40.0'
edited = doc.replace(node, -25.5)
assert edited[:node.start_byte] == source[:node.start_byte] and edited.endswith(source[node.end_byte:])
lua = LuaRuntime()
original, changed = lua.execute(source.decode()), lua.execute(edited.decode())
assert original[522].param[16] == -40 and changed[522].param[16] == -25.5
# It must remain editable after the replacement.
again = StoryDocument(edited)
output = again.replace(again.argument(522,16), 10)
assert lua.execute(output.decode())[522].param[16] == 10
for text in (b'return {{param={-foo()}}}', b'return {{param={- --keep\n 40}}}'):
    d = StoryDocument(text)
    try:
        d.replace(d.argument(1,1), 0)
    except DocumentError:
        continue
    raise AssertionError('unsafe expression or comment should be rejected')
report = {'schema':'signed-story-edit-check-v1', 'fixture_sha256':hashlib.sha256(source).hexdigest(),
          'row':522,'argument':16,'before':-40,'after':-25.5,
          'checks':['source span preservation','Lua value','subsequent edit','reject function call','reject embedded comment'],
          'limits':'Lua 5.5 and selected cases only; game loader and full corpus unverified.'}
Path('research/tests/signed-story-edit-results.json').write_text(json.dumps(report,indent=2)+'\n')
print('5 signed literal checks passed')
