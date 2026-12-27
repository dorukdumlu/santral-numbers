# Where Flux's errors on the phone sit: by length and loudness of the turn. Exploratory, looked at after the results.
#   python -X utf8 streaming/why.py
import json, wave

import numpy as np

import clean, measure
from client import DATA, replay
from reader import score
from santral.normalization import align, normalize_pair


def errors(pairs):
    out = []
    for x, y in pairs:
        x, y = normalize_pair(x, y)
        out.append((sum(align(x.split(), y.split())), len(x.split())))
    return np.array(out)


def table(title, key, edges, E, other):
    print('\n' + title)
    for lo, hi in zip(edges, edges[1:]):
        k = (key >= lo) & (key < hi)
        if k.sum():
            print(f'    {lo:>4} to {hi:<4} {k.sum():5} turns  ' + '  '.join(f'{a} {100 * e[k, 0].sum() / max(1, e[k, 1].sum()):5.1f}%' for a, e in E.items())
                  + f'  other language in {100 * other[k].mean():.0f}% (flux)')


refs, _ = score.load()
S = {a: measure.load_arm(DATA / f'streaming/full/{a}.jsonl', a) for a in ('nova', 'flux')}
E = {a: errors([(r['text'], S[a][r['segment_id']]['whole']) for r in refs]) for a in S}


def foreign(path):
    return {r['segment_id']: any(set(m.get('languages') or []) - {'tr'} for _, m in r['messages'] if m.get('event') == 'EndOfTurn')
            for r in map(json.loads, open(path, encoding='utf-8'))}


o = foreign(DATA / 'streaming/full/flux.jsonl')
other = np.array([o[r['segment_id']] for r in refs])
level = []
for r in refs:
    with wave.open(str(DATA / 'hf/data/test' / r['file_name'])) as w:
        level.append(clean.level(np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768))
table('Phone, by words in the reference', E['nova'][:, 1], [1, 3, 6, 11, 21, 999], E, other)
table('Phone, by loudness of the turn, dB below full scale', np.array(level), [-90, -40, -35, -30, -25, -20, 0], E, other)
for c in ('standard', 'challenging'):
    k = np.array([r['condition'] == c for r in refs])
    print(f'\n{c}: other language in {100 * other[k].mean():.0f}% of {k.sum()} turns')
R = clean.rows()
C = {a: {r['segment_id']: replay(a, r['messages']).whole() for r in map(json.loads, open(clean.HERE / f'streaming/{a}.jsonl', encoding='utf-8'))} for a in ('nova', 'flux')}
E = {a: errors([(r['text'], C[a][r['segment_id']]) for r in R]) for a in C}
o = foreign(clean.HERE / 'streaming/flux.jsonl')
table('Clean at 8 kHz, by words in the reference', E['nova'][:, 1], [1, 11, 21, 999], E, np.array([o[r['segment_id']] for r in R]))
