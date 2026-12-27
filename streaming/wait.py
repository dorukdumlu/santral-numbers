# Waiting longer after a number word, simulated on the stored nova run. Rules: WAIT.md.
#   python -X utf8 streaming/wait.py
import collections, functools, hashlib, json

import numpy as np

from client import DATA
from reader import long_numbers, score

NUMBER = set(score.WORDS)
JOIN, OFFSET, BASE = 1.0, 0.3, 0.5
CHOICES, BUDGET = (0.75, 1.0, 1.25, 1.5, 2.0), 0.6
numbers = functools.lru_cache(None)(lambda text: tuple(long_numbers(text)))


def on_number(words):
    """Is the last word a number word? "bir" only after another one."""
    return bool(words) and words[-1] in NUMBER and (words[-1] != 'bir' or (len(words) > 1 and words[-2] in NUMBER))


def splits(words, k):
    """Does a turn that ends after k words break a long number?"""
    return numbers(' '.join(words[:k])) + numbers(' '.join(words[k:])) != numbers(' '.join(words))


class Turn:
    def __init__(self, call, words, reference):
        """words: (word, start, end) in call time"""
        self.call, self.words = call, [w[0] for w in words]
        self.long = bool(numbers(reference))
        self.end_on_number = on_number(self.words)
        self.gaps = []                                                # (seconds, after a number word, breaks a long number)
        for k in range(1, len(words)):
            g = words[k][1] - words[k - 1][2]
            if g >= OFFSET:
                self.gaps.append((g, on_number(self.words[:k]), self.long and splits(self.words, k)))

    def broken(self, base, after_number):
        return any(s and g >= OFFSET + (after_number if n else base) for g, n, s in self.gaps)

    def early(self, base, after_number):
        return any(g >= OFFSET + (after_number if n else base) for g, n, _ in self.gaps)

    def wait(self, base, after_number):
        return after_number if self.end_on_number else base


def load(join=JOIN):
    refs, _ = score.load()
    heard = {}
    for r in map(json.loads, open(DATA / 'streaming/full/nova.jsonl', encoding='utf-8')):
        heard[r['segment_id']] = [(w['word'], w['start'], w['end']) for _, m in r['messages'] if m.get('type') == 'Results' and m['is_final']
                                  for w in m['channel']['alternatives'][0]['words']]
    calls = collections.defaultdict(list)
    for r in refs:
        calls[r['call_id']].append(r)
    out = []
    for call, rows in calls.items():
        rows.sort(key=lambda r: r['start'])
        groups = [[rows[0]]]
        for a, b in zip(rows, rows[1:]):
            groups[-1].append(b) if b['start'] - a['end'] < join else groups.append([b])
        for g in groups:
            words = [(w, r['start'] + s, r['start'] + e) for r in g for w, s, e in heard[r['segment_id']]]
            out.append(Turn(call, words, ' '.join(r['text'] for r in g)))
    return out


def half(call):
    return hashlib.sha1(call.encode()).digest()[0] % 2


def choose(turns):
    fits = [v for v in CHOICES if np.mean([t.wait(BASE, v) for t in turns]) <= BUDGET]
    return min(fits, key=lambda v: (sum(t.broken(BASE, v) for t in turns), v)) if fits else None


def verdict(rule, fixed, high):
    return 'DOES NOT WORK' if rule >= fixed else 'WORKS' if 2 * rule <= fixed and high < 0 else 'IN BETWEEN'


def main():
    T = load()
    L = [t for t in T if t.long]
    print(f'{len(T)} turns after joining, {len(L)} with a long number, {sum(t.end_on_number for t in T)} end on a number word')
    S = [t for t in load(join=0) if t.long]
    print(f'Not joined, 0.5 s for everyone: {sum(t.broken(BASE, BASE) for t in S)} split numbers in {len(S)} turns')
    print('\nThe same wait for everyone\n    wait    split numbers   ends before the last word, all turns')
    for w in (0.3, 0.4, 0.5, 0.6, 0.75, 1.0, 1.25, 1.5, 2.0):
        print(f'    {w:.2f} s  {sum(t.broken(w, w) for t in L):3} of {len(L)}      {sum(t.early(w, w) for t in T):4} of {len(T)}')
    print('\n0.5 s, longer after a number word (all calls, for reading only)')
    for v in CHOICES:
        print(f'    {v:.2f} s  {sum(t.broken(BASE, v) for t in L):3} of {len(L)}      {sum(t.early(BASE, v) for t in T):4} of {len(T)}      average wait {np.mean([t.wait(BASE, v) for t in T]):.3f} s')

    print('\nTest: V chosen on one half of the calls, counted on the other')
    hit = []                                                          # call, rule, fixed
    for h in (0, 1):
        there, here = [t for t in T if half(t.call) != h], [t for t in T if half(t.call) == h]
        v = choose(there)
        if v is None:
            print('    no V fits the budget')
            return
        w = float(np.mean([t.wait(BASE, v) for t in here]))
        rows = [(t.call, t.broken(BASE, v), t.broken(w, w)) for t in here if t.long]
        hit += rows
        print(f'    V {v} s, average wait {w:.3f} s: {sum(r[1] for r in rows)} split of {len(rows)}, with {w:.3f} s for everyone {sum(r[2] for r in rows)}')
    names, inv = np.unique([t.call for t in T], return_inverse=True)
    where = {n: k for k, n in enumerate(names)}
    d = np.zeros(len(names))
    for c, a, b in hit:
        d[where[c]] += int(a) - int(b)
    pick = np.random.default_rng(0).integers(0, len(names), size=(2000, len(names)))
    lo, hi = np.percentile(d[pick].sum(1), [2.5, 97.5])
    a, b = sum(r[1] for r in hit), sum(r[2] for r in hit)
    print(f'    together: rule {a}, fixed {b} of {len(hit)}; difference {a - b} [{lo:.0f} to {hi:.0f}]  {verdict(a, b, hi)}')


if __name__ == '__main__':
    main()
