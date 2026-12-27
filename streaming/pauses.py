# Smart Turn at every pause inside a long number, whether or not the turn would have ended before it.
# The same count as in github.com/pipecat-ai/smart-turn/issues/47. Written after the results of SMART.md.
#   python -X utf8 streaming/pauses.py
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import smart
import wait


def answers(turn, shift=0):
    """[(the pause is inside a number, Smart Turn says finished)] for every piece of speech. The last one is the end of the turn."""
    x = smart.audio(turn[2], 0)
    parts, words, out = smart.speech(x), [w for w, _ in turn[3]], []
    for j, (_, over) in enumerate(parts):
        k = sum(s < over - 0.1 for _, s in turn[3])
        inside = j + 1 < len(parts) and 0 < k < len(words) and wait.splits(words, k)
        out.append((bool(inside), smart.judge(x, parts[0][0], over, 0.0, shift)))
    return out


def main():
    T = [t for t in smart.turns() if t[4]]
    print(f'{len(T)} turns with a long number, from {len({t[1] for t in T})} calls')
    with ProcessPoolExecutor(8) as pool:
        for shift in (0, 80, 160):
            R = list(pool.map(answers, T, [shift] * len(T), chunksize=4))
            inside = [[said for i, said in r if i] for r in R]
            paused = [(t[1], any(s)) for t, s in zip(T, inside) if s]
            cut, end = sum(c for _, c in paused), sum(r[-1][1] for r in R)
            print(f'audio starts {shift // 8} ms later: finished at {sum(map(sum, inside))} of {sum(map(len, inside))} pauses inside a number; '
                  f'at any of them in {cut} of {len(paused)} numbers with a pause ({len({c for c, _ in paused})} calls), {cut / len(T):.0%} of all; '
                  f'at the end of the turn in {end} of {len(R)} ({end / len(R):.0%})')


if __name__ == '__main__':
    main()
