# Question 4 in detail: what agreement buys over one system, what it costs, and what an agreed error looks like.
#   python -X utf8 scripts/agreement.py
import itertools, math, sys
sys.path.insert(0, 'scripts')
import score
score.STRICT = False
refs, hyps = score.load()
long = lambda x: [n for n in x if len(n) >= score.LONG]
R = [score.runs(r['text']) for r in refs]
H = {s: [long(score.runs_like(R[k], h.get(r['segment_id'], ''))) for k, r in enumerate(refs)] for s, h in hyps.items()}
L = [long(x) for x in R]; T = [k for k in range(len(refs)) if L[k]]


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return f'{100 * (c - w) / d:.1f}-{100 * (c + w) / d:.1f}'


# references that five or more systems contradict with one and the same other number (score.py, reference check)
SUSPECT = {k for k in T if any(sum(H[s][k] == v for s in H) >= 5 for v in [H[s][k] for s in H] if v and v != L[k])}
print(len(T), 'turns with a long number;', len(SUSPECT), 'where five or more systems agree on another number:')
for k in sorted(SUSPECT): print('   ', refs[k]['segment_id'], L[k], refs[k]['text'][:80])
print('\nOne system: turns where every long number is right')
for s in H:
    n = sum(H[s][k] == L[k] for k in T); extra = sum(bool(H[s][k]) for k in range(len(refs)) if not L[k]); said = sum(bool(H[s][k]) for k in range(len(refs)))
    print(f'    {s:13}{n} of {len(T)}; wrote a long number in {said} turns, {n} of them right ({100 * n / said:.1f}%, {wilson(n, said)}); {extra} turns without one in the reference')
a, b = 'soniox', 'deepgram'
same = [k for k in range(len(refs)) if H[a][k] and H[a][k] == H[b][k]]; ok = [k for k in same if H[a][k] == L[k]]
print(f'\n{a} + {b}: agree {len(same)}, right {len(ok)} ({100 * len(ok) / len(same):.1f}%, Wilson {wilson(len(ok), len(same))})')
for k in same:
    if k not in ok: print('    agreed and wrong:', refs[k]['segment_id'], 'ref', L[k], 'both', H[a][k], '|', refs[k]['text'], '|', hyps[a][refs[k]['segment_id']], '|', hyps[b][refs[k]['segment_id']])
rest = [k for k in T if k not in same]
g = lambda s, k: H[s][k] == L[k]
print(f'    the other {len(rest)} turns: both wrong {sum(not g(a, k) and not g(b, k) for k in rest)}, only {a} right {sum(g(a, k) and not g(b, k) for k in rest)}, only {b} right {sum(g(b, k) and not g(a, k) for k in rest)}')
either = [k for k in range(len(refs)) if H[a][k] or H[b][k]]; ask = [k for k in either if k not in set(same)]
print(f'    either wrote a long number in {len(either)} turns; ask again in {len(ask)}: {b} right in {sum(bool(L[k]) and g(b, k) for k in ask)}, {a} right in {sum(bool(L[k]) and g(a, k) for k in ask)}')
for c in ('standard', 'challenging'):
    t = [k for k in T if refs[k]['condition'] == c]; s = [k for k in same if refs[k]['condition'] == c]
    print(f'    {c}: agree in {len(s)} of {len(t)} turns, right {sum(g(a, k) for k in s)}')
flat = [n for k in T for n in L[k]]; pair_ok = {n for k in ok for n in L[k]}
print(f'    {len(flat)} long numbers, {len(set(flat))} different ones; the agreed and right turns hold {len(pair_ok)} different ones')
print(f'    speakers unknown; calls with an agreed turn: {len({refs[k]["call_id"] for k in same})}')
for k in rest: print('      ', L[k], '|', a, H[a][k], '|', b, H[b][k])
print('\nAll pairs: agreed, right, wrong, wrong without the suspect references')
rows = []
for x, y in itertools.combinations(H, 2):
    s = [k for k in range(len(refs)) if H[x][k] and H[x][k] == H[y][k]]; w = [k for k in s if H[x][k] != L[k]]
    rows.append((len(w) / len(s), x, y, len(s), len(w), len([k for k in w if k not in SUSPECT]), len([k for k in s if k not in SUSPECT])))
for r in sorted(rows): print(f'    {r[1]:13}{r[2]:13}{r[3]:4}{r[3] - r[4]:5}{r[4]:4}{r[5]:4}   {100 - 100 * r[0]:.1f}%   without suspects {100 - 100 * r[5] / r[6]:.1f}%')
print('\nWrong long numbers with the right length, all systems:', end=' ')
import json
D = [json.loads(l) for l in open('out/numbers.jsonl', encoding='utf-8')]; w = [d for d in D if len(d['ref']) >= 5 and not d['right']]
print(sum(len(d['heard']) == len(d['ref']) for d in w), 'of', len(w))
