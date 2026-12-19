#!/usr/bin/env python3
"""Validate frame comparison with synthetic images, never game evidence."""
import json,tempfile
from pathlib import Path
from PIL import Image
from compare_frames import compare

with tempfile.TemporaryDirectory(prefix='frame-test-') as d:
    root=Path(d); a=root/'a.png';b=root/'b.png'
    base=Image.new('RGBA',(4,3),(10,20,30,255));base.save(a);base.save(b)
    same=compare(a,b,root/'same',{'fixture':'synthetic'})
    assert same['changed_pixels']==0 and same['mean_absolute_difference_rgba']==[0,0,0,0]
    base.putpixel((2,1),(14,20,30,254));base.save(b)
    changed=compare(a,b,root/'changed',{'fixture':'synthetic'})
    assert changed['changed_pixels']==1 and changed['max_absolute_difference_rgba']==[4,0,0,1]
    assert Image.open(root/'changed/difference-alpha.png').getpixel((2,1))==1
    Image.new('RGBA',(3,3)).save(b)
    try:compare(a,b,root/'bad',{})
    except ValueError:pass
    else:raise AssertionError('different dimensions must fail')
    protected=root/'difference-rgb.png'; Image.new('RGBA',(4,3)).save(protected)
    try:compare(protected,a,root,{})
    except ValueError:pass
    else:raise AssertionError('input frame overwrite must fail')
result={'schema':'frame-comparison-test-v1','cases':['identical','one RGB and alpha difference','reject dimension mismatch','reject input overwrite'],
        'limits':'Synthetic pixels only; no original-game or recreation frame is tested.'}
Path('research/tests/frame-comparison-results.json').write_text(json.dumps(result,indent=2)+'\n')
print('4 synthetic frame comparison checks passed')
