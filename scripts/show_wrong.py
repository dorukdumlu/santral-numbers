# Raw text next to every long number that a system got wrong
import json, sys, collections
sys.path.insert(0, 'scripts'); import score
refs, hyps = score.load(); text = {r['segment_id']: r['text'] for r in refs}
D = [json.loads(l) for l in open('out/numbers.jsonl', encoding='utf-8')]
by = collections.defaultdict(list)
for d in D:
    if len(d['ref']) >= 5 and not d['right']: by[d['segment'], d['index'], d['ref']].append(d)
import re
def around(t, n=95):
    ws = [m.start() for m in re.finditer(r'\d|yüz|sıfır|kırk|elli|doksan|yetmiş|seksen|altmış|bin', t.lower())]
    a = max(0, (ws[0] if ws else 0) - 12); return t[a:a + n]
print(len(by), 'long numbers wrong in at least one system')
for (seg, i, ref), ds in sorted(by.items(), key=lambda x: -len(x[1])):
    print(f'{seg[-14:]} REF {ref} | {around(text[seg], 130)}')
    g = collections.defaultdict(list)
    for d in ds: g[d['heard']].append(d['system'][:4])
    for h, s in sorted(g.items(), key=lambda x: -len(x[1])): 
        full = next(d['system'] for d in ds if d['heard'] == h); print(f'     {h or "-":14} {",".join(s):30} {around(hyps[full].get(seg, ""), 80)}')
