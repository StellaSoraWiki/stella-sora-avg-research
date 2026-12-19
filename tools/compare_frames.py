#!/usr/bin/env python3
"""Compare equal-sized RGBA reference and recreation frames without alignment or resizing."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()

def compare(reference,recreation,outdir,metadata):
    protected={reference.resolve(),recreation.resolve()}
    if any((outdir/name).resolve() in protected for name in ('difference-rgb.png','difference-alpha.png','comparison.json')):
        raise ValueError('output paths must not overwrite input frames')
    r=Image.open(reference).convert('RGBA'); c=Image.open(recreation).convert('RGBA')
    if r.size!=c.size:raise ValueError(f'dimensions differ: {r.size} versus {c.size}; no resize or alignment applied')
    diff=ImageChops.difference(r,c)
    # Alpha is included in the numerical mismatch; RGB difference is shown separately.
    channels=diff.split()
    mask=channels[0]
    for ch in channels[1:]:mask=ImageChops.lighter(mask,ch)
    histogram=mask.histogram(); total=r.width*r.height
    changed=total-histogram[0]
    rgb=Image.merge('RGB',channels[:3])
    outdir.mkdir(parents=True,exist_ok=True)
    output=outdir/'difference-rgb.png'; rgb.save(output)
    alpha=outdir/'difference-alpha.png'; channels[3].save(alpha)
    stats=ImageStat.Stat(diff)
    report={'schema':'frame-comparison-v1','reference':{'path':str(reference),'sha256':sha(reference)},
            'recreation':{'path':str(recreation),'sha256':sha(recreation)},'dimensions':list(r.size),
            'pixels':total,'changed_pixels':changed,'changed_fraction':changed/total,
            'mean_absolute_difference_rgba':stats.mean,'max_absolute_difference_rgba':[b[1] for b in stats.extrema],
            'difference_rgb':{'path':str(output),'sha256':sha(output)},
            'difference_alpha':{'path':str(alpha),'sha256':sha(alpha)},'capture_metadata':metadata,
            'limits':'Exact decoded RGBA channel comparison without alignment or resize. No color-management conversion, temporal/audio analysis or perceptual equivalence; caller must establish matching game state and capture conditions.'}
    (outdir/'comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return report

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--reference',type=Path,required=True);ap.add_argument('--recreation',type=Path,required=True)
    ap.add_argument('--outdir',type=Path,required=True);ap.add_argument('--metadata',type=Path,required=True)
    a=ap.parse_args(); metadata=json.loads(a.metadata.read_text(encoding='utf8'))
    if not isinstance(metadata,dict):ap.error('metadata must be a JSON object')
    try:result=compare(a.reference,a.recreation,a.outdir,metadata)
    except ValueError as e:ap.error(str(e))
    print(f"{result['changed_pixels']}/{result['pixels']} pixels differ")
if __name__=='__main__':main()
