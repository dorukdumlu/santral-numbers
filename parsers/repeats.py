"""When a caller says the same long number again later in the call, are the words the same? Human transcripts, punctuation ignored.
python -X utf8 parsers/repeats.py > out/repeats.txt"""
import collections, json, pathlib, re, sys
from numbers_in import FILLER, RUN, fold
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'scripts'))
import score
from two_readings import PRICE

score.STRICT = False; refs, _ = score.load(); calls = collections.defaultdict(list); c = collections.Counter()
raw = {r['segment_id']: r['text'] for r in map(json.loads, open(ROOT / 'data/hf/data/test/metadata.jsonl', encoding='utf-8'))}
for r in refs:
    call, turn = r['segment_id'].rsplit('_U', 1); want = [x for x in score.runs(r['text']) if len(x) >= 5]
    if want and r['segment_id'] != PRICE: calls[call].append((int(turn), want[0], {w for w in RUN.findall(re.sub('[,.]', '', FILLER.sub(' ', fold(raw[r['segment_id']])))) if len(w.split()) > 2}, raw[r['segment_id']]))
for call, turns in calls.items():
    turns.sort()
    for a, first in enumerate(turns):
        again = next((t for t in turns[a + 1:] if t[1] == first[1]), None)
        if not again: continue
        same = 'the same words' if first[2] & again[2] else 'other words'; c['pairs'] += 1; c[same] += 1; c['next number turn'] += again is turns[a + 1]; c['calls', call] += 1
        print(f'  {call} U{first[0]:03} and U{again[0]:03}: {same} | {first[3][:80]} | {again[3][:80]}')
print({k: v for k, v in c.items() if isinstance(k, str)}, 'calls', sum(isinstance(k, tuple) for k in c))
