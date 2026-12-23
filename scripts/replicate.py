# Questions 1 and 4 again with second_reader.py, which shares no number code with score.py;
# and what two spelling faults of the shared normalizer do to WER.
import itertools, re, sys
sys.path.insert(0, 'scripts')
import score, second_reader
from santral.normalization import align, normalize_pair
refs, hyps = score.load(); long = lambda x: [n for n in x if len(n) >= 5]
R = [second_reader.read(r['text']) for r in refs]; H = {s: [second_reader.read(h.get(r['segment_id'], '')) for r in refs] for s, h in hyps.items()}
total = sum(len(long(x)) for x in R); print('second reader:', total, 'long numbers')
for s in H:
    ok = sum(len(R[k][i]) >= 5 for k in range(len(refs)) for i in score.match(R[k], H[s][k])); print(f'  {s:13}{ok:4} {100 * ok / total:.1f}%')
rows = []
for a, b in itertools.combinations(H, 2):
    same = [k for k in range(len(refs)) if long(H[a][k]) and long(H[a][k]) == long(H[b][k])]; rows.append((sum(long(H[a][k]) == long(R[k]) for k in same), len(same), a, b))
print('  agreement:', [r for r in rows if {r[2], r[3]} == {'soniox', 'deepgram'}], f'range {100 * min(r[0] / r[1] for r in rows):.1f}-{100 * max(r[0] / r[1] for r in rows):.1f}% of {sum(1 for x in R if long(x))} turns')
fix = lambda t: re.sub(r'\b(\d{1,3}) bin ([1-9]\d{0,2})(?!\d)', lambda m: str(int(m[1]) * 1000 + int(m[2])), re.sub(r'\bIki', 'İki', t))
for s in H:
    e = [0, 0]; n = [0, 0]; hit = 0
    for r in refs:
        h = hyps[s].get(r['segment_id'], ''); f = fix(h); hit += f != h
        for j, x in enumerate((h, f)):
            if j and f == h: e[1] += last[0]; n[1] += last[1]; continue
            p, q = normalize_pair(r['text'], x); last = (sum(align(p.split(), q.split())) if p else len(q.split()), len(p.split())); e[j] += last[0]; n[j] += last[1]
    print(f'  WER {s:13}{100 * e[0] / n[0]:.2f} -> {100 * e[1] / n[1]:.2f}  ({hit} outputs)')
