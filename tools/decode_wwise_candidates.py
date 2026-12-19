#!/usr/bin/env python3
"""Decode unambiguous wwiser candidates in an isolated temporary bank layout."""
import argparse,hashlib,json,re,shutil,subprocess,tempfile,wave
from pathlib import Path

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

ap=argparse.ArgumentParser()
ap.add_argument('--manifest',type=Path,required=True)
ap.add_argument('--bank',type=Path,required=True)
ap.add_argument('--vgmstream',type=Path,required=True)
ap.add_argument('--media-dir',type=Path,help='optional directory of streamed numeric WEM files')
ap.add_argument('--output-dir',type=Path,required=True)
args=ap.parse_args()
events=json.loads(args.manifest.read_text(encoding='utf8'))['events']
args.output_dir.mkdir(parents=True,exist_ok=True)
report=[]
with tempfile.TemporaryDirectory(prefix='avg-audio-') as d:
    work=Path(d); (work/'txtp').mkdir()
    shutil.copyfile(args.bank,work/'AVG.bnk')
    for event in events:
        name=event['name']; matches=event['matches']
        if len(matches)!=1:
            report.append({'name':name,'status':'no unique candidate','candidate_count':len(matches)})
            continue
        # Generated file is copied into the standard adjacent-bank directory layout.
        src=Path(matches[0]['file'])
        if sha(src)!=matches[0]['sha256']:
            raise ValueError(f'candidate hash mismatch: {src}')
        txtp=work/'txtp'/src.name; shutil.copyfile(src,txtp)
        media=[]
        if args.media_dir:
            for filename in sorted(set(re.findall(r'(?i)\bwem/(\d+\.wem)',src.read_text(encoding='utf8',errors='replace')))):
                original=args.media_dir/filename
                if original.is_file():
                    (work/'txtp'/'wem').mkdir(exist_ok=True)
                    shutil.copyfile(original,work/'txtp'/'wem'/filename)
                    media.append({'name':filename,'sha256':sha(original)})
        dest=args.output_dir/(name+'.wav')
        if not name.replace('_','').isalnum(): raise ValueError('unsupported event name')
        proc=subprocess.run([str(args.vgmstream.resolve()),str(txtp),'-o',str(dest.resolve())],capture_output=True,text=True)
        if proc.returncode:
            report.append({'name':name,'status':'decode failed','returncode':proc.returncode,'diagnostic':proc.stderr.replace(str(work),'<work>')[-1000:]})
            continue
        with wave.open(str(dest),'rb') as wav:
            info={'channels':wav.getnchannels(),'rate':wav.getframerate(),'frames':wav.getnframes(),'sample_width':wav.getsampwidth()}
        entry={'name':name,'status':'decoded','source_txtp_sha256':sha(src),'wav':str(dest),'sha256':sha(dest),**info}
        if media: entry['media']=media
        report.append(entry)
result={'schema':'wwise-candidate-decode-v1','bank_sha256':sha(args.bank),'decoder_sha256':sha(args.vgmstream),
        'manifest_sha256':sha(args.manifest),'events':report,
        'limits':'Decoder output from isolated bank copy, not evidence of in-game mix, ordering, random selection, loop behavior or audible fidelity.'}
(args.output_dir/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
print(f'{sum(x["status"]=="decoded" for x in report)}/{len(report)} candidates decoded')
