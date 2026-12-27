# After the result of smart.py, for reading only. Rules: SMART.md, "After the result".
#   python -X utf8 streaming/smart_more.py
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import smart
from smart import BASE, STOP, V, count, on_number


def ends(parts, after, quick):
    """Like smart.ends. quick: speech cancels the end when it starts, not 0.2 s later when the VAD is sure of it."""
    return smart.ends([(a - quick, b) for a, b in parts], lambda first, over: after(first + quick, over))


def main():
    T = smart.turns()
    with ProcessPoolExecutor(8) as pool:
        got = list(pool.map(smart.run, T, [0] * len(T), chunksize=8))
    keep = [(t, p, s) for t, (p, s) in zip(T, got) if p]
    for quick in (0.0, 0.2):
        print(f'\nSpeech that goes on is noticed {"0.2 s after it starts, as in Pipecat" if not quick else "at once"}')
        print(f'{"":36} split numbers   ended early, all   wait: average  median  90%')
        for name in ('0.3 s for everyone', '0.5 s for everyone', '0.5 s, 1.0 s after a number word', 'Smart Turn 1.2', 'Smart Turn 1.2 and the rule', 'Smart Turn 3', 'Smart Turn 3 and the rule'):
            rows = []
            for (_, _, _, words, long), p, said in keep:
                last = lambda over: on_number([w for w, s in words if s < over - 0.1])

                def after(first, over):
                    if 'everyone' in name:
                        return float(name[:3])
                    if name.startswith('0.5'):
                        return V if last(over) else BASE
                    s = STOP if said[min(said, key=lambda k: (k[1] != over, abs(k[0] - first)))] else STOP + float(name.split()[2])
                    return max(s, V if 'rule' in name and last(over) else 0)
                rows.append(count(words, long, ends(p, after, quick), p))
            v = np.array(rows, float)
            print(f'    {name:32} {int(v[:, 0].sum()):4} of {sum(t[4] for t, _, _ in keep)}   {int(v[:, 1].sum()):6} of {len(v)}     {v[:, 2].mean():8.3f} {np.median(v[:, 2]):7.2f} {np.percentile(v[:, 2], 90):6.2f}')


if __name__ == '__main__':
    main()
