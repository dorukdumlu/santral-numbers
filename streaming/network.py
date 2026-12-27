# Did the uplink keep up, and did it change the results? Written after the clean run fell behind real time.
#   python -X utf8 streaming/network.py > streaming/network.txt
# Lag of a stream: the largest gap between the arrival of a message and the end of the audio it covers.
import json, wave

import numpy as np

import clean, measure
from client import DATA, replay
from reader import long_numbers, score
from santral.normalization import align, normalize_pair


def streams(path):
    return [json.loads(l) for l in open(path, encoding='utf-8')]


def covered(m):
    return m['start'] + m['duration'] if m['type'] == 'Results' else m.get('audio_window_end', m.get('last_word_end'))


def lag(r):
    return max([t - covered(m) for t, m in r['messages'] if m.get('type') in ('Results', 'TurnInfo')] or [0])


def quiet_around(path, at):
    """Longest quiet stretch, in seconds, from 1.5 s before to 1 s after `at`. Quiet: 25 dB under the loud parts, in 20 ms frames."""
    with wave.open(str(path)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float)
    e = 20 * np.log10(np.sqrt((x[:len(x) // 160 * 160].reshape(-1, 160) ** 2).mean(1)) + 1)
    q, k = e < np.percentile(e, 95) - 25, int(at / 0.02)
    best = run = 0
    for v in q[max(0, k - 75):k + 50]:
        run = run + 1 if v else 0
        best = max(best, run)
    return best * 0.02


def phone():
    refs = {r['segment_id']: r for r in score.load()[0]}
    N = {i: score.runs(r['text']) for i, r in refs.items()}
    T = [i for i in refs if any(len(n) >= score.LONG for n in N[i])]
    for a in ('nova', 'flux', 'flux16'):
        path = DATA / f'streaming/full/{a}.jsonl'
        S, raw = measure.load_arm(path, a), {r['segment_id']: r for r in streams(path)}
        L = {i: lag(r) for i, r in raw.items()}
        print(f'\nPhone, {a}: lag median {np.median(list(L.values())):.2f} s, over 2 s in {sum(v > 2 for v in L.values())} of {len(L)}')
        kept = [S[i]['wait'] for i in T if S[i]['ended'] and L[i] <= 1]
        print('    waiting time, streams with a lag of at most 1 s:', measure.spread(kept))
        pauses = []
        for i in T:
            if long_numbers(S[i]['first'], N[i]) != long_numbers(S[i]['whole'], N[i]):
                t0 = replay(a, raw[i]['messages']).ends[0][0]
                m = [m for t, m in raw[i]['messages'] if t == t0][-1]
                pauses.append(quiet_around(DATA / 'hf/data/test' / refs[i]['file_name'], covered(m)))
        print(f'    pauses in the recordings at the {len(pauses)} cuts: {sum(p >= .5 for p in pauses)} of 0.5 s or more; all:', ' '.join(f'{p:.2f}' for p in sorted(pauses)))


def read():
    R = {r['segment_id']: r for r in clean.rows()}
    print('\nClean run: word error rate of streams that kept up and streams that did not')
    for a in clean.RUN:
        G = streams(clean.HERE / 'streaming' / f'{a}.jsonl')
        line = []
        for name, some in (('lag up to 2 s', [r for r in G if lag(r) <= 2]), ('over 2 s', [r for r in G if lag(r) > 2])):
            P = [normalize_pair(R[r['segment_id']]['text'], replay(a, r['messages']).whole()) for r in some]
            line.append(f'{name}: {100 * sum(sum(align(x.split(), y.split())) for x, y in P) / max(1, sum(len(x.split()) for x, _ in P)):.1f}% of {len(some)} clips')
        print(f'    {a:7}', ' | '.join(line))


if __name__ == '__main__':
    phone()
    if all((clean.HERE / 'streaming' / f'{a}.jsonl').exists() and len(streams(clean.HERE / 'streaming' / f'{a}.jsonl')) == clean.CLIPS for a in clean.RUN):
        read()
    else:
        print('\nClean run: not complete yet')
