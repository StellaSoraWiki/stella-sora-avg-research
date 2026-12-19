#!/usr/bin/env python3
"""Visualize mapped prefab sprite dependencies; this does not render a game UI."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--mapping',type=Path,default=Path('research/assets/viewer-ui/talk-modes.json'))
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
mapping=json.loads(a.mapping.read_text(encoding='utf8'))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',21)
canvas=Image.new('RGB',(1800,1520),(21,27,38)); draw=ImageDraw.Draw(canvas)
draw.text((22,12),'SetTalk modes: linked prefab assets',font=bold,fill='white')
draw.text((22,40),'Asset inventory, not a game screenshot or a layout reconstruction',font=font,fill=(180,194,211))
for mode in mapping['modes']:
    i=mode['type']; x=(i%2)*900; y=70+(i//2)*240
    draw.rounded_rectangle((x+8,y+3,x+892,y+230),radius=8,fill=(37,45,59))
    fields=mode['controller_fields']; text=f"Type {i}   {fields['group'].removeprefix('canvasGroup_')}   |   {fields['text']}"
    draw.text((x+20,y+14),text,font=bold,fill=(242,246,252))
    deps=mode['sprite_dependencies']
    if not deps:
        draw.text((x+20,y+90),'No sprite dependencies recorded for this prefab subtree.',font=font,fill=(195,203,214))
    for j,dep in enumerate(deps):
        xx=x+20+j*170; yy=y+49
        for cy in range(yy,yy+125,14):
            for cx in range(xx,xx+155,14):
                fill=(76,83,95) if ((cy-yy)//14+(cx-xx)//14)%2 else (100,107,119)
                draw.rectangle((cx,cy,min(cx+13,xx+154),min(cy+13,yy+124)),fill=fill)
        path=a.mapping.parent/dep['exported'] if dep['exported'] else None
        if path and path.is_file():
            with Image.open(path) as im:
                im=im.convert('RGBA');im.thumbnail((155,125),Image.Resampling.LANCZOS)
                canvas.paste(im,(xx+(155-im.width)//2,yy+(125-im.height)//2),im)
        else: draw.text((xx+6,yy+52),'not exported',font=font,fill=(240,210,180))
        label=dep['name'] or 'unresolved'
        while draw.textlength(label,font=font)>155 and len(label)>4:label=label[:-1]
        draw.text((xx,yy+130),label,font=font,fill=(220,227,237))
a.output.parent.mkdir(parents=True,exist_ok=True)
canvas.save(a.output,optimize=True)
print('wrote',a.output,'sha256',hashlib.sha256(a.output.read_bytes()).hexdigest())
