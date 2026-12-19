#!/usr/bin/env python3
"""Produce a candidate inventory from source text; not a Lua parser."""
import argparse, collections, hashlib, json, pathlib, re
p=argparse.ArgumentParser(); p.add_argument('--repo', default='/tmp/ss-lua-research'); p.add_argument('--output', required=True); a=p.parse_args()
root=pathlib.Path(a.repo); avg=root/'Lua/Game/UI/Avg'; define=avg/'AvgCmdDefine.lua'; editor=avg/'Editor/CmdInfo.lua'; story=avg/'_en/Config/CG_disc4055.lua'
s=define.read_text(); section=s.split('local AvgCmdDefine = {',1)[1].split('\nlocal ',1)[0]
defs={m.group(1):s[:s.find('local AvgCmdDefine = {')+m.start()].count('\n')+1 for m in re.finditer(r'^  ([A-Za-z][\w]*) = \{',section,re.M)}
# Lines are located separately because the section begins partway through the file.
for name in defs:
 defs[name]=next(i for i,line in enumerate(s.splitlines(),1) if re.match(r'  '+re.escape(name)+r' = \{',line))
methods=collections.defaultdict(list)
for i,line in enumerate(editor.read_text().splitlines(),1):
 m=re.match(r'function CmdInfo\.(VisualizedCmd|TbDataToCfgStr|ParseParam)_(\w+)\(',line)
 if m: methods[m.group(2)].append({'kind':m.group(1),'line':i})
handlers=collections.defaultdict(list)
for f in sorted(avg.glob('*.lua')):
 for i,line in enumerate(f.read_text().splitlines(),1):
  m=re.match(r'function\s+[\w_.]+:(\w+)\(',line)
  if m: handlers[m.group(1)].append({'file':str(f.relative_to(root)), 'line':i})
counts=collections.Counter(); files=0
for f in avg.glob('_*/Config/*.lua'):
 files+=1; counts.update(re.findall(r'\bcmd\s*=\s*["\']([\w]+)["\']',f.read_text(errors='replace')))
lines=story.read_text().splitlines(); occurrences=[{'line':i,'name':m.group(1)} for i,line in enumerate(lines,1) for m in [re.search(r'\bcmd\s*=\s*["\']([\w]+)["\']',line)] if m]
sl=[x for x in occurrences if x['line']>=4449]; sc=collections.Counter(x['name'] for x in sl)
names=sorted(set(defs)|set(methods)|set(counts)); output={'method':'regex candidate extraction; not a Lua parser, excludes dynamically constructed command names; handler names are candidates only','repo_commit':'3992508e999f96ea1bde3585d6a1c232d03a3d15','inputs':{'AvgCmdDefine.lua':hashlib.sha256(define.read_bytes()).hexdigest(),'CmdInfo.lua':hashlib.sha256(editor.read_bytes()).hexdigest(),'CG_disc4055.lua':hashlib.sha256(story.read_bytes()).hexdigest()},'config_files_scanned':files,'slice_start_line':4449,'slice_command_count':len(sl),'slice_occurrences':sl,'commands':[{'name':n,'definition_line':defs.get(n),'editor_methods':methods[n], 'candidate_handlers':handlers[n], 'corpus_occurrences':counts[n], 'demo_occurrences':sc[n]} for n in names]}
pathlib.Path(a.output).write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n')
print('configs',files,'definitions',len(defs),'distinct names',len(names),'slice',len(sl),'slice names',len(sc))
print('story names absent definition:', ', '.join(n for n in counts if n not in defs))
