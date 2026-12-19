"""Sample a single non-looping pass of a resolved story motion and encode a review MP4."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('models', type=Path)
    ap.add_argument('libs', type=Path)
    ap.add_argument('audit', type=Path)
    ap.add_argument('story')
    ap.add_argument('row',type=int)
    ap.add_argument('output',type=Path)
    args = ap.parse_args()
    rows = json.loads(args.audit.read_text())['rows']
    request, = [r for r in rows if r['story']==args.story and r['row']==args.row]
    if request['match']!='all':
        raise ValueError('Motion is absent or ambiguous in the audit')
    manifest = json.loads((args.models/'manifest.json').read_text())
    actor, = [a for a in manifest['actors'] if a['actor']==request['actor']]
    motion, = [c for c in actor['clips'] if c['slot'].startswith('clips[') and c['name']==request['request']]
    for name,entry in actor['resources'].items():
        if hashlib.sha256((args.models/actor['actor']/name).read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError('Resource changed: '+name)
    count = math.ceil(motion['motionSeconds']*30)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['node', Path(__file__).with_name('sample_cubism.cjs'), args.models, args.libs,
                        tmp, actor['actor'], motion['name'], ','.join(str(2*i) for i in range(count))],check=True)
        report = json.loads(next(Path(tmp).glob('*.json')).read_text())
        if [f['frame'] for f in report['frames']]!=list(range(0,count*2,2)):
            raise ValueError('Incomplete frame sequence')
        for i,frame in enumerate(report['frames']):
            (Path(tmp)/frame['file']).rename(Path(tmp)/f'{i:06}.png')
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i',
                        'color=c=0x36415B:s=768x768:r=30','-framerate','30','-i',Path(tmp)/'%06d.png',
                        '-filter_complex','[0:v][1:v]overlay=shortest=1:format=auto,format=yuv420p',
                        '-frames:v',str(count),'-c:v','libx264','-crf','15','-movflags','+faststart',args.output],check=True)
        report.update(request=request, clip=motion, playbackFPS=30, background='#36415B',
                      sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())
        args.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
