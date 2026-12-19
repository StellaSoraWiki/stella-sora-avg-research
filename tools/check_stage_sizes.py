#!/usr/bin/env python3
"""Execute stage-size source with synthetic canvas sizes, without Unity."""
import hashlib, json
from pathlib import Path
from lupa import LuaRuntime

path=Path('/tmp/ss-lua-research/Lua/Game/UI/Avg/Avg_0_Stage.lua')
src=path.read_text(encoding='utf8')
start=src.index('function Avg_0_Stage:_GetStageSize(')
end=src.index('\nfunction Avg_0_Stage:_DelayHideFrontObj(',start)
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute('Avg_0_Stage={}; Settings={}; PanelId={AvgEditor=7}; Vector2=function(x,y) return {x=x,y=y} end\n'+src[start:end])
fn=lua.globals().Avg_0_Stage._GetStageSize
settings=lua.globals().Settings
results=[]
for width in (1440,2160,2400):
    settings.CURRENT_CANVAS_FULL_RECT_WIDTH=width
    settings.CURRENT_CANVAS_FULL_RECT_HEIGHT=1080
    for editor in (False,True):
        ctrl=lua.table_from({'_panel':lua.table_from({'_nPanelId':7 if editor else 8})})
        row=[]
        for i in range(1,8):
            d=fn(ctrl,i)
            def pair(key):
                v=d[key]
                return [v.x,v.y] if v else None
            row.append({'index':i,'preferred':pair('v2PreferredSize'),'size_in':pair('v2SizeIn'),
                        'size_out':pair('v2SizeOut'),'pos_in':pair('v2PosIn'),'pos_out':pair('v2PosOut')})
        w=2160 if editor else width
        assert row[1]['preferred']==[w,1080] and row[3]['preferred']==[1200,1080]
        assert row[5]['size_in']==[2500,400] and row[6]['size_out']==[2500,0]
        results.append({'synthetic_canvas':[width,1080],'editor':editor,'stages':row})
out={'schema':'stage-size-source-probe-v1','source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
     'lua_version':lua.eval('_VERSION'),'results':results,
     'limits':'Synthetic canvas units, not actual viewport-derived canvas sizes; no Unity layout or pixel validation.'}
Path('research/tests/stage-size-results.json').write_text(json.dumps(out,indent=2)+'\n')
print('six source size configurations passed')
