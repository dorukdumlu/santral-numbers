# Scores the stored streaming runs. Rules: PROTOCOL.md.
#   python -X utf8 streaming/measure.py [--trial]
import json, sys

import numpy as np

from client import ARMS, DATA, replay
from reader import long_numbers, score

DRAWS, SEED = 2000, 0


def load_arm(path, arm):
    """segment -> first, whole, wait (seconds from the last speech chunk to the last end), ended, tries"""
    out = {}
    for r in map(json.loads, open(path, encoding='utf-8')):
        turn = replay(arm, r['messages'])
        ends, whole = turn.ends, turn.whole()
        out[r['segment_id']] = dict(whole=whole, first=ends[0][1] if ends else whole, ended=bool(ends),
                                    wait=ends[-1][0] - r['spoken'] if ends else None, tries=len(r['errors']) + 1)
    return out


def interval(hit, base, calls):
    """Bootstrap over calls for sum(hit) / sum(base)."""
    names, inv = np.unique(calls, return_inverse=True)
    h, b = (np.bincount(inv, weights=np.asarray(x, float), minlength=len(names)) for x in (hit, base))
    pick = np.random.default_rng(SEED).integers(0, len(names), size=(DRAWS, len(names)))
    lo, hi = np.percentile(h[pick].sum(1) / np.maximum(1, b[pick].sum(1)), [2.5, 97.5])
    return f'[{100 * lo:.1f}-{100 * hi:.1f}]'


def pair(a, b, L, calls):
    """a, b: long numbers per turn. Returns agreed turns and right turns."""
    same = [bool(x) and x == y for x, y in zip(a, b)]
    right = [s and x == l for s, x, l in zip(same, a, L)]
    n, k = sum(same), sum(right)
    return n, k, f'agree {n}, right {k}' + (f' ({100 * k / n:.1f}% {interval(right, same, calls)})' if n else '')


def verdict(agree, right):
    if not agree or right / agree < .93 or agree < 97:
        return 'BREAKS'
    return 'HOLDS' if right / agree >= .96 and agree >= 113 else 'IN BETWEEN'


def cuts(first, whole, first_text, turns):
    """Of the given turns: the long numbers at the first end are not the ones of the whole turn."""
    cut = [k for k in turns if first[k] != whole[k]]
    inside = [k for k in cut if score.runs(first_text[k])]
    return cut, inside


def spread(x):
    return f'median {np.median(x):.2f} s, 90th percentile {np.percentile(x, 90):.2f} s, {len(x)} turns' if len(x) else 'no turns'


def main():
    score.self_test()
    refs, hyps = score.load()
    ids, calls = [r['segment_id'] for r in refs], [r['call_id'] for r in refs]
    R = [score.runs(r['text']) for r in refs]
    L = [[n for n in x if len(n) >= score.LONG] for x in R]
    T = [k for k in range(len(refs)) if L[k]]
    nums = lambda text: [long_numbers(text(i), R[k]) for k, i in enumerate(ids)]
    file = {'soniox': nums(lambda i: hyps['soniox'].get(i, '')), 'nova': nums(lambda i: hyps['deepgram'].get(i, ''))}
    file['flux'] = file['flux16'] = file['nova']                                       # another model: its difference is not a cost of streaming
    n, k, line = pair(file['soniox'], file['nova'], L, calls)
    assert (len(T), n, k) == (162, 128, 126), (len(T), n, k)          # the published result, from the same code
    print(f'File outputs: {len(T)} turns with a long number; soniox + nova: {line}')

    folder = DATA / 'streaming' / ('trial' if '--trial' in sys.argv else 'full')
    S = {a: load_arm(folder / f'{a}.jsonl', a) for a in ARMS if (folder / f'{a}.jsonl').exists()}
    if '--trial' in sys.argv:
        text = {r['segment_id']: r['text'] for r in refs}
        for a, d in S.items():
            for i, v in d.items():
                print(f'\n{a} {i} tries {v["tries"]} ended {v["ended"]} wait {v["wait"]}\n  ref   {text[i]}\n  whole {v["whole"]}\n  first {v["first"]}')
        return
    missing = {a: len(ids) - len(d) for a, d in S.items()}
    print('Turns without a result:', missing, '| retried:', {a: sum(v['tries'] > 1 for v in d.values()) for a, d in S.items()})
    get = lambda a, i, f: S[a].get(i, {}).get(f) or ''
    W = {a: nums(lambda i, a=a: get(a, i, 'whole')) for a in S}
    F = {a: nums(lambda i, a=a: get(a, i, 'first')) for a in S}

    print('\nQ1 pair rule')
    for b in [x for x in ('nova', 'flux') if x in S and 'soniox' in S]:
        for name, X in (('whole', W), ('first', F)):
            n, k, line = pair(X['soniox'], X[b], L, calls)
            print(f'    soniox + {b}, {name}: {line}' + (f'  {verdict(n, k)}' if (b, name) == ('nova', 'whole') else ''))
    for b in [x for x in ('flux', 'flux16') if x in S and 'nova' in S]:
        for name, X in (('whole', W), ('first', F)):
            print(f'    nova + {b} (one provider), {name}: {pair(X["nova"], X[b], L, calls)[2]}')
    print('    one system, whole:', ', '.join(f'{a} right in {sum(W[a][k] == L[k] for k in T)} of {len(T)}, '
          f'a long number nobody said in {sum(bool(W[a][k]) for k in range(len(refs)) if not L[k])}' for a in S))

    print('\nQ2 cuts')
    for a in S:
        cut, inside = cuts(F[a], W[a], [get(a, i, 'first') for i in ids], T)
        no_end = sum(not S[a].get(ids[k], {}).get('ended') for k in T)
        print(f'    {a}: {len(cut)} of {len(T)} {interval([k in set(cut) for k in range(len(refs))], [bool(x) for x in L], calls)}, '
              f'{len(inside)} after some digits, {len(cut) - len(inside)} before any; no end {no_end}{"  PROBLEM" if len(cut) >= 17 else ""}')

    print('\nQ3 against the file')
    for a in S:
        f, w = [file[a][k] == L[k] for k in T], [W[a][k] == L[k] for k in T]
        print(f'    {a}{" (against the nova file)" if a.startswith("flux") else ""}: file {sum(f)}, streaming {sum(w)}; only in the file {sum(x and not y for x, y in zip(f, w))}, '
              f'only in streaming {sum(y and not x for x, y in zip(f, w))}'
              + ('  COSTS ACCURACY' if not a.startswith('flux') and sum(f) - sum(w) >= 8 else ''))

    print('\nQ4 waiting time after the last speech chunk')
    for a in S:
        print(f'    {a}:', spread([S[a][ids[k]]['wait'] for k in T if S[a].get(ids[k], {}).get('ended')]))
    for b in [x for x in ('nova', 'flux') if x in S and 'soniox' in S]:
        both = [k for k in range(len(refs)) if W['soniox'][k] and W['soniox'][k] == W[b][k] and all(S[x][ids[k]]['ended'] for x in ('soniox', b))]
        x, y = (np.array([S[s][ids[k]]['wait'] for k in both]) for s in ('soniox', b))
        print(f'    both, against soniox alone: +{spread(np.maximum(x, y) - x)}\n    both, against {b} alone: +{spread(np.maximum(x, y) - y)}')


if __name__ == '__main__':
    main()
