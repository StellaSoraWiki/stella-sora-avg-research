#!/usr/bin/env python3
"""Create deterministic labeled contact sheets for already-extracted images.

These sheets visualize source assets, not rendered game screens. Uses Pillow.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path,help='directory containing extracted PNGs (searched recursively)')
    p.add_argument('--output',type=Path,required=True,help='new or existing output directory outside input')
    p.add_argument('--columns',type=int,default=4)
    p.add_argument('--rows',type=int,default=4)
    p.add_argument('--cell-width',type=int,default=450)
    p.add_argument('--cell-height',type=int,default=330)
    p.add_argument('--title',default='Extracted assets')
    p.add_argument('--font',type=Path,default=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    a=p.parse_args()
    if min(a.columns,a.rows)<1 or a.cell_width<160 or a.cell_height<160:
        p.error('columns/rows must be positive and cell dimensions at least 160')
    if a.output.resolve()==a.input.resolve() or a.input.resolve() in a.output.resolve().parents:
        p.error('output must be outside the input directory')
    files=sorted(a.input.rglob('*.png'),key=lambda path:path.relative_to(a.input).as_posix())
    if not files: p.error('no PNG files found')
    a.output.mkdir(parents=True,exist_ok=True)
    font=ImageFont.truetype(str(a.font),16); title_font=ImageFont.truetype(str(a.font),24)
    page_size=a.columns*a.rows; pages=[]; records=[]
    for page_index in range(math.ceil(len(files)/page_size)):
        batch=files[page_index*page_size:(page_index+1)*page_size]
        sheet=Image.new('RGB',(a.columns*a.cell_width,60+a.rows*a.cell_height),(23,28,38))
        draw=ImageDraw.Draw(sheet)
        draw.text((18,10),f'{a.title}  |  {page_index+1}/{math.ceil(len(files)/page_size)}',font=title_font,fill=(244,247,252))
        draw.text((18,38),'Extracted assets; not an in-game screenshot',font=font,fill=(183,194,211))
        for n,path in enumerate(batch):
            col=n%a.columns; row=n//a.columns; x=col*a.cell_width; y=60+row*a.cell_height
            pad=10; label_height=49; left=x+pad; top=y+pad; w=a.cell_width-2*pad; h=a.cell_height-label_height-2*pad
            # Checkerboard makes transparency and opaque white assets identifiable.
            for yy in range(top,top+h,16):
                for xx in range(left,left+w,16):
                    color=(68,73,83) if ((xx-left)//16+(yy-top)//16)%2 else (91,97,108)
                    draw.rectangle((xx,yy,min(xx+15,left+w-1),min(yy+15,top+h-1)),fill=color)
            with Image.open(path) as original:
                rgba=original.convert('RGBA'); size=list(rgba.size)
                rgba.thumbnail((w,h),Image.Resampling.LANCZOS)
                sheet.paste(rgba,(left+(w-rgba.width)//2,top+(h-rgba.height)//2),rgba)
            rel=path.relative_to(a.input).as_posix()
            path_hash=digest(path)
            # Bundle-derived subdirectories distinguish duplicate asset names and bytes.
            prefix = f'{path.parent.name}/' if path.parent != a.input else ''
            filename = prefix + path.name
            suffix = f'  [{path_hash[:8]}]'
            label = filename + suffix
            while draw.textlength(label,font=font)>w and len(filename)>4:
                filename=filename[:-1]
                label=filename+'…'+suffix
            draw.text((left,top+h+4),label,font=font,fill=(245,247,252))
            draw.text((left,top+h+24),f'{size[0]} × {size[1]}',font=font,fill=(179,190,207))
            records.append({'input':rel,'sha256':path_hash,'original_size':size,'page':page_index+1,'cell':n+1})
        out=a.output/f'page-{page_index+1:03}.png'
        sheet.save(out,optimize=True)
        pages.append({'file':out.name,'sha256':digest(out),'size':list(sheet.size)})
    result={'schema':'asset-contact-sheet-v1','input':str(a.input),'title':a.title,
            'layout':{'columns':a.columns,'rows':a.rows,'cell_width':a.cell_width,'cell_height':a.cell_height},
            'font_sha256':digest(a.font),'pages':pages,'assets':records,
            'interpretation':'Extracted source assets on a checkerboard; not a game screenshot or runtime presentation.'}
    (a.output/'manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(f'{len(files)} assets -> {len(pages)} pages in {a.output}')

if __name__=='__main__':main()
