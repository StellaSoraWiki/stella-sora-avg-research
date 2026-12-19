#!/usr/bin/env python3
"""Decode a single non-looping pass of uniquely mapped music-state candidates."""
import argparse,hashlib,json,shutil,subprocess,tempfile,wave
from pathlib import Path

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''): h.update(block)
    return h.hexdigest()

ap=argparse.ArgumentParser()
for name in ('manifest','media-dir','vgmstream','output-dir'): ap.add_argument('--'+name,type=Path,required=True)
a=ap.parse_args(); a.output_dir.mkdir(parents=True,exist_ok=True)
states=json.loads(a.manifest.read_text(encoding='utf8'))['states']; out=[]
with tempfile.TemporaryDirectory(prefix='avg-music-') as temp:
    root=Path(temp); (root/'wem').mkdir()
    for state in states:
        name=state['name']; candidates=state['candidates']
        if not name.isalnum() or len(candidates)!=1:
            out.append({'name':name,'status':'no unique candidate or unsupported name'}); continue
        c=candidates[0]; source=Path(c['txtp'])
        if sha(source)!=c['sha256']: raise ValueError('TXTP changed')
        for media in c['media']:
            src=a.media_dir/media['name']
            if not src.is_file() or sha(src)!=media['sha256']: raise ValueError('media missing or changed')
            shutil.copyfile(src,root/'wem'/src.name)
        desc=root/source.name; shutil.copyfile(source,desc)
        dest=a.output_dir/(name+'.wav')
        p=subprocess.run([str(a.vgmstream.resolve()),'-i',str(desc),'-o',str(dest.resolve())],capture_output=True,text=True)
        if p.returncode:
            out.append({'name':name,'status':'failed','diagnostic':p.stderr[-1000:]}); continue
        with wave.open(str(dest),'rb') as w:
            out.append({'name':name,'status':'decoded','wav':str(dest),'sha256':sha(dest),'channels':w.getnchannels(),
                        'rate':w.getframerate(),'frames':w.getnframes(),'sample_width':w.getsampwidth()})
report={'schema':'wwise-music-decode-v1','manifest_sha256':sha(a.manifest),'decoder_sha256':sha(a.vgmstream),
        'states':out,'limits':'vgmstream -i ignores loop information; output is not a game mix or verified playback timing.'}
(a.output_dir/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'{sum(x["status"]=="decoded" for x in out)}/{len(out)} music candidates decoded')
