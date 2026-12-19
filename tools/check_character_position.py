#!/usr/bin/env python3
"""Check character position formula against the original Lua using synthetic widths."""
import argparse
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', type=Path, default=Path('/tmp/ss-lua-research'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    path = args.repo / 'Lua/Game/UI/Avg/Avg_2_CharCtrl.lua'
    source = path.read_text(encoding='utf8')
    start = source.index('function Avg_2_CharCtrl:PosPercentToV2(')
    end = source.index('\nfunction Avg_2_CharCtrl:LoadPresetShake()', start)
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('Avg_2_CharCtrl={}; Vector2=function(x,y) return {x=x,y=y} end; Settings={}\n'+source[start:end])
    settings = lua.globals().Settings
    settings.DESIGN_SCREEN_RESOLUTION_WIDTH = 2160
    settings.DESIGN_SCREEN_RESOLUTION_HEIGHT = 1080
    ctrl = lua.globals().Avg_2_CharCtrl
    results = []
    for width in (1440, 2160, 2400):
        settings.CURRENT_CANVAS_FULL_RECT_WIDTH = width
        for x in (-0.1, 0, 0.25, 0.5, 0.75, 1, 1.1):
            p = ctrl.PosPercentToV2(ctrl, x, 0.5)
            expected = width*(x-0.5) if x <= 0 else width*(x-0.5) if x >= 1 else 2160*(x-0.5)
            assert abs(p.x-expected) < 1e-8 and p.y == 0
            results.append({'canvas_width': width, 'x': x, 'y': 0.5, 'result': [p.x,p.y]})
        current = lua.table_from({'x': 123, 'y': 456})
        p = ctrl.ParseTargetPos(ctrl, None, 0.5, current)
        assert p.x == 123 and p.y == 0
    report = {'schema':'character-position-check-v1', 'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
              'lua_version': lua.eval('_VERSION'), 'limits':'Widths are synthetic canvas units, not measured viewport widths.',
              'results':results, 'partial_nil_check':'passed for all widths'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n',encoding='utf8')
    print(f'{len(results)} position cases and 3 partial-coordinate cases passed')


if __name__ == '__main__':
    main()
