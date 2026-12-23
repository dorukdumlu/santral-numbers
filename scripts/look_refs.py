# Reference side only: which number runs exist after the dataset authors' own normalization?
import sys, re, json, collections, csv, pathlib
sys.path.insert(0, 'data/code'); from santral.normalization import normalize
f = next(p for p in pathlib.Path('data/hf').rglob('metadata*')); rows = list(csv.DictReader(open(f, encoding='utf-8'))) if f.suffix == '.csv' else [json.loads(l) for l in open(f, encoding='utf-8')]
print(f, len(rows), list(rows[0])); runs = []
for r in rows:
    for m in re.finditer(r'(?<!\S)\d+(?: \d+)*(?!\S)', normalize(r['text'])): runs.append((m.group().replace(' ', ''), r))
c = collections.Counter(len(x) for x, _ in runs); print('runs', len(runs), 'segments with a run', len({r['segment_id'] for _, r in runs}), 'by length', sorted(c.items()))
tag = [r for r in rows if str(r['has_number']).lower() == 'true']; have = {r['segment_id'] for _, r in runs}; print('tagged', len(tag), 'tagged without a run', sum(r['segment_id'] not in have for r in tag))
for r in [r for r in tag if r['segment_id'] not in have][:8]: print('  no run:', r['text'][:110], '=>', normalize(r['text'])[:110])
import random; random.seed(1)
for lo, hi in ((1, 1), (2, 4), (5, 9), (10, 30)):
    for x, r in random.sample([y for y in runs if lo <= len(y[0]) <= hi], 6): print(f'  {lo}-{hi}', x, '|', r['text'][:150])
