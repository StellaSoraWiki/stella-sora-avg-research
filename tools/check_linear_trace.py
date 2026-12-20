#!/usr/bin/env python3
"""Check the linear replay clock and report timing assertions without scene payloads."""
import argparse
import json
from pathlib import Path

from trace_scene import trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path('/tmp/ss-lua-research'))
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    avg = args.repo / 'Lua/Game/UI/Avg'
    clips = Path('research/assets/avg-clip-times.json')
    fixture = Path('research/tests/fixtures/linear-clock.lua')

    def replay(story, start, hold=2):
        return trace(story, avg, clips, start, hold, {}, 2160)

    synthetic = replay(fixture, 2)
    assert synthetic == replay(fixture, 2)
    assert [e['relativeUs'] for e in synthetic['events']] == [-250000, 0, 2000000, 2125000, 2825000]
    assert replay(fixture, 2, 0)['events'][-1]['relativeUs'] == 825000

    story = replay(avg / '_en/Config/CG_disc4055.lua', 357)
    assert story == replay(avg / '_en/Config/CG_disc4055.lua', 357)
    rows = {e['row']: e for e in story['events']}
    assert len(story['events']) == 635
    assert len(story['checkpoints']) == 148
    assert rows[356]['relativeUs'] == rows[357]['relativeUs'] == 0
    assert [layer['finish'] - rows[356]['at'] for layer in rows[356]['layers']] == [330000, 330000]
    assert 'fade' in story['checkpoints']['357']['actors'][str(rows[356]['actor'])]
    assert [rows[i]['cmd'] for i in range(381, 385)] == ['SetTalk', 'Wait', 'CtrlChar', 'SetGoOn']
    assert rows[381]['page']['kind'] == 'Wait'
    assert rows[384]['page']['kind'] == 'Paragraph'
    assert rows[382]['wait'] == 500000
    assert rows[383]['at'] == rows[384]['at'] == rows[382]['at'] + rows[382]['wait']
    assert [rows[i]['wait'] for i in (26, 31, 628)] == [666667, 333333, 666667]
    assert rows[523]['result'] == 0 and rows[523]['at'] == rows[524]['at']
    assert rows[524]['wait'] == 700000
    assert rows[635]['gate'] == 'end'
    results = {
        'clock': story['clock'],
        'lua': story['lua'],
        'sources': story['sources'],
        'profile': story['profile'],
        'syntheticRelativeUs': [e['relativeUs'] for e in synthetic['events']],
        'referenceRows': {str(i): {k: rows[i][k] for k in ('cmd', 'relativeUs', 'wait') if k in rows[i]}
                          for i in (26, 31, 356, 357, 381, 382, 383, 384, 523, 524, 628, 635)},
        'checks': [
            'identical replay on two runs for each fixture',
            'authored fixture advances with both two-second and zero-second external holds',
            'prior-row face fade still active at requested boundary',
            'page suspension resumes via intervening Wait and CtrlChar',
            'head-frame waits use clip lengths',
            'background request overlaps the preset transition',
            '635 commands and 148 checkpoints before replay terminates',
        ],
    }
    args.output.write_text(json.dumps(results, indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    main()
