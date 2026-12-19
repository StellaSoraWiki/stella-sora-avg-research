#!/usr/bin/env python3
"""Segment already-processed ordinary AVG dialogue text; no Lua execution.

Does not handle subtitle modes (3/8), locale fallback, dynamic substitutions,
auto-paragraph semantics or playback. Preserve source text separately.
"""
import argparse
import json


def segment_pages(content, talk_type):
    if not isinstance(content,str):
        raise TypeError('content must be a string')
    if talk_type in (3,8):
        raise ValueError('subtitle modes 3 and 8 use a different source path')
    result=[]
    for paragraph in content.split('==P=='):
        breaks=paragraph.split('==B==')
        for bi,part in enumerate(breaks):
            waits=part.split('==W==')
            for wi,text in enumerate(waits):
                kind='Wait' if wi<len(waits)-1 else 'Break' if bi<len(breaks)-1 else 'Paragraph'
                result.append({'text':('<alpha=#FF>' if talk_type==10 else '')+text,'kind':kind})
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--text',required=True)
    p.add_argument('--type',type=int,required=True)
    args=p.parse_args()
    print(json.dumps({'type':args.type,'pages':segment_pages(args.text,args.type)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
