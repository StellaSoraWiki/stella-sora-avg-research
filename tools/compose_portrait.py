#!/usr/bin/env python3
"""Compose two Unity sprites in their shared original-frame coordinate system.

Requires UnityPy and Pillow. See research/assets/stellasorabot.md for provenance
and limitations. This does not reproduce in-game positioning or animation.
"""
import argparse
import hashlib
import json
from pathlib import Path

import UnityPy
from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('bundle', type=Path)
    parser.add_argument('body')
    parser.add_argument('face')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    wanted = {args.body, args.face}
    sprites = {}
    for obj in UnityPy.load(str(args.bundle)).objects:
        if obj.type.name != 'Sprite':
            continue
        sprite = obj.read()
        if sprite.m_Name in wanted:
            sprites[sprite.m_Name] = (sprite.image.convert('RGBA'), obj.read_typetree())
    if set(sprites) != wanted:
        raise ValueError(f'Missing sprites: {wanted - set(sprites)}')
    body, body_data = sprites[args.body]
    face, face_data = sprites[args.face]
    b, f = body_data['m_RD']['textureRect'], face_data['m_RD']['textureRect']
    bf, ff = body_data['m_Rect'], face_data['m_Rect']
    x = round(f['x'] - b['x'] + (bf['width'] - ff['width']) / 2)
    y = round(body.height - face.height + b['y'] - f['y'] + (ff['height'] - bf['height']) / 2)
    canvas = Image.new('RGBA', body.size)
    canvas.alpha_composite(body)
    canvas.alpha_composite(face, (x, y))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.output)
    manifest = {'bundle': str(args.bundle), 'bundle_sha256': hashlib.sha256(args.bundle.read_bytes()).hexdigest(),
                'body': args.body, 'face': args.face, 'body_size': body.size,
                'face_size': face.size, 'face_offset_in_body': [x, y],
                'body_rect': b, 'face_rect': f, 'body_frame': bf, 'face_frame': ff,
                'limitation': 'Sprite composition only; no in-game placement, camera, effects, or reference validation.'}
    args.output.with_suffix('.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
