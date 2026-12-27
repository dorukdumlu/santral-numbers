# The waiting rule for an agent that knows the length of the number, on the stored live streams. Rules: LENGTH.md.
#   python -X utf8 streaming/length.py
import collections, json

import numpy as np

import client
import wait_live as live
from reader import score
from wait import numbers, on_number

BASE, V, LONG_WAIT, OFTEN = 0.5, 1.0, 2.0, 3


def blind(words):
    return V if on_number(words) else BASE


def knows(lengths):
    def silence(words):
        if not on_number(words):
            return BASE
        found = score.runs(' '.join(words))
        n = len(found[-1]) if found else 0
        return BASE if n == max(lengths) else V if n in lengths or n > max(lengths) else LONG_WAIT
    return silence


def ends(messages, silence):
    """(time, words so far) of every end that stays an end when the turn needs `silence(words)` and not 0.5 s"""
    turn, seen, out = client.Turn(), 0, []
    for k, (t, m) in enumerate(messages):
        client.Nova.read(turn, m, t)
        if len(turn.ends) == seen:
            continue
        seen, now = len(turn.ends), live.words(turn.whole())
        hold = silence(now) - BASE
        if hold and any(u <= t + hold and (x.get('type') == 'SpeechStarted' or (x.get('type') == 'Results' and x['channel']['alternatives'][0]['transcript'].strip()))
                        for u, x in messages[k + 1:]):
            continue
        out.append((t, now))
    return out, live.words(turn.whole())


def look(messages, silence):
    """(split number, wait at the end)"""
    E, whole = ends(messages, silence)
    full = numbers(' '.join(whole))
    return any(len(now) < len(whole) and numbers(' '.join(now)) + numbers(' '.join(whole[len(now):])) != full for _, now in E), silence(whole)


def verdict(new, old, high):
    return 'WORKS' if new <= old and high < 0 else 'DOES NOT WORK'


def main():
    T = live.turns()
    true, of = {}, collections.defaultdict(collections.Counter)
    for name, _, g in T:
        true[name] = {len(n) for n in numbers(' '.join(r['text'] for r in g))}
        of[g[0]['scenario']].update(len(n) for n in numbers(' '.join(r['text'] for r in g)))
    may = {s: {n for n, k in c.items() if k >= OFTEN} for s, c in of.items()}
    print('Possible lengths:', '; '.join(f'{s} {sorted(v)}' for s, v in sorted(may.items())))
    rules = {'0.5 s for everyone': lambda n, g: lambda w: BASE, '1.0 s after a number word': lambda n, g: blind,
             'knows the length': lambda n, g: knows(true[n]), 'knows the possible lengths': lambda n, g: knows(may[g[0]['scenario']]),
             'expects one digit too many': lambda n, g: knows({k + 1 for k in true[n]})}
    got = {k: [] for k in rules}
    for k in range(1, live.ROUNDS + 1):
        raw = {r['segment_id']: r['messages'] for r in map(json.loads, open(live.HERE / f'nova_500_{k}.jsonl', encoding='utf-8'))}
        for name, rule in rules.items():
            got[name].append([look(raw[n], rule(n, g)) for n, _, g in T])
    got = {k: np.array(v, float) for k, v in got.items()}
    print(f'{len(T)} turns with a long number, {live.ROUNDS} rounds\n{"":30} split numbers   average wait    0.5 s  1.0 s  2.0 s')
    for k, v in got.items():
        print(f'    {k:28} {int(v[0, :, 0].sum()):3} and {int(v[1, :, 0].sum()):2}       {v[:, :, 1].mean():.3f} s     ', '  '.join(f'{np.mean(v[:, :, 1] == s):4.0%} ' for s in (BASE, V, LONG_WAIT)))
    names, inv = np.unique([c for _, c, _ in T], return_inverse=True)
    pick = np.random.default_rng(0).integers(0, len(names), size=(2000, len(names)))
    size = np.bincount(inv)
    a = got['1.0 s after a number word']
    for k in ('knows the length', 'knows the possible lengths', 'expects one digit too many'):
        d = np.bincount(inv, weights=(got[k][:, :, 1] - a[:, :, 1]).mean(0))
        x, y = np.percentile(d[pick].sum(1) / size[pick].sum(1), [2.5, 97.5])
        new, old = int(got[k][:, :, 0].sum()), int(a[:, :, 0].sum())
        print(f'    {k}: splits {new} against {old}, wait {d.sum() / size.sum():+.3f} s [{x:+.3f} to {y:+.3f}]' + (f'  {verdict(new, old, y)}' if k == 'knows the length' else ''))
    print('Splits, both rounds')
    for k in ('1.0 s after a number word', 'knows the length', 'knows the possible lengths'):
        print(f'    {k}:', ', '.join(f'{n} (round {r + 1})' for r in range(live.ROUNDS) for i, (n, _, _) in enumerate(T) if got[k][r, i, 0]) or 'none')


if __name__ == '__main__':
    main()
