"""The turns where Deepgram's words fit two numbers: what does each way to choose between them give?
python -X utf8 parsers/choose.py > out/choose.txt     (reads out/pauses.txt)"""
import collections, pathlib, re, sys
from readings import GROUPS, fold, readings
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'scripts'))
import score
from two_readings import PRICE

score.STRICT = False; refs, heard = score.load()
word = '|'.join(sorted({w for g in GROUPS for w in g.split()}, key=len, reverse=True)); run = re.compile(rf'\b(?:{word})\b(?:[,.]? (?:{word})\b)*')
pause = dict(re.findall(r'^  (AJ_\S+) .*\| (.*)', (ROOT / 'out/pauses.txt').read_text(encoding='utf-8').split('The turns whose')[1].split('\nWrong')[0], re.M))
join = lambda x: x.replace(' ', '')
longer = max  # both have the same number of digits, and a longer first group ("yirmi dört", not "yirmi") is the larger number
c = collections.defaultdict(collections.Counter); turns = 0
for r in refs:
    want, i = [x for x in score.runs(r['text']) if len(x) >= 5], r['segment_id']
    if not want or i == PRICE: continue
    turns += 1; two = [w for m in run.findall(fold(heard['deepgram'].get(i, ''))) if len(w := readings(m)) > 1 and len(join(w[0])) > 4]
    if not two: continue
    assert len(two) == 1 and len(two[0]) == 2; ways = two[0]
    right = [w for w in ways if want[0].endswith(join(w)) or join(w).endswith(want[0])]; assert len(right) == 1, i; right = right[0]; row = []
    c['longer number']['right' if longer(ways) == right else 'wrong'] += 1
    for s in heard:
        text = heard[s].get(i, ''); digits = re.sub(r'(?<=\d)\D{1,3}(?=\d)', '', text); has = [w for w in ways if join(w) in digits]
        got = 'words' if re.search(r'\byüz\b', text, re.I) else 'neither' if len(has) != 1 else 'right' if has[0] == right else 'wrong'; c[s][got] += 1
        if got != 'words': row.append(f'{s} {got}')
    p = pause.get(i, ''); got = 'too close' if 'under' in p else p.split()[-1]; c['longer pause'][got] += 1
    print(f"  {i} {' or '.join(ways)}, right {right}; longer {'right' if longer(ways) == right else 'wrong'}; pause {got}; {', '.join(row)}")
n = sum(c['longer number'].values()); print(f'\n{n} of {turns} turns with a long number, {n / turns:.1%}: asking costs one more question there')
for k, v in c.items(): print(f'  {k}: {dict(v)}')
