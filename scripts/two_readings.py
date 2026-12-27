# The same Turkish words can be two numbers: "yedi yüz yirmi dört yüz elli üç" is 720 453 or 724 153. How often does that
# happen here, which one is right, and what does it do to a system that writes numbers in words? (PROTOCOL.md, "Changes")
#   python -X utf8 scripts/two_readings.py          free/results/*.jsonl are included when they are there
import itertools, json, re
from concurrent.futures import ProcessPoolExecutor

import score

score.STRICT = False
SPOT = re.compile(rf'\b({score.TENS}|yüz)(\W+)(?=(?:{score.UNIT})\s+yüz\b)', re.I)       # the unit fits both sides
PRICE = 'AJ_eYDCXYaZLE4p_U010'                      # "bir iki yüz, üç yüz liralık": two or three hundred lira. The scoring rule joins it, but it is no long number
bare = lambda text: re.sub(r'\s+', ' ', re.sub(r'[,.;:?!]', ' ', text))     # the words alone. Until 24 December 2026 a comma after the unit ("sekiz, yüz") hid a turn
long = lambda x: tuple(n for n in x if len(n) >= score.LONG)


def readings(text, ref=()):
    """Every reading of the number words, the longest numbers first. A comma after the tens leaves only one."""
    text = (text or '').replace('Iki', 'İki'); spots = [m[2] for m in SPOT.finditer(text)]
    if len(spots) > 6: return [long(score.runs_like(ref, text))]
    out = []
    for way in itertools.product(*[(True,) if s.strip() else (False, True) for s in spots]):
        at = iter(way); out.append(long(score.runs_like(ref, SPOT.sub(lambda m: m[1] + (', ' if next(at) else m[2]), text))))
    return out


def one(job):
    score.STRICT = False
    return [readings(h, r) for r, h in zip(*job)]


def main():
    a = 'yedi yüz yirmi dört yüz elli üç on sekiz'
    assert readings(a) == [('72415318',), ('72045318',)] and readings(a.replace('yirmi', 'yirmi,')) == [('72045318',)] == readings('720 453 18')
    assert readings('beş yüz dört yüz on') == [('504110',), ('500410',)]
    raw = {r['segment_id']: r['text'] for r in map(json.loads, open(score.ROOT / 'data/hf/data/test/metadata.jsonl', encoding='utf-8'))}
    refs, hyps = score.load(); ids = [r['segment_id'] for r in refs]; published = list(hyps)
    for p in sorted((score.ROOT / 'free/results').glob('*.jsonl')):
        hyps[p.stem] = {r['segment_id']: r['text'] for r in map(json.loads, open(p, encoding='utf-8'))}
    R = [score.runs(r['text']) for r in refs]; true = [long(x) for x in R]; turns = [k for k in range(len(refs)) if true[k]]
    with ProcessPoolExecutor(6) as pool:
        got = dict(zip(hyps, pool.map(one, [(R, [h.get(i, '') for i in ids]) for h in hyps.values()])))

    spots = [k for k in turns if SPOT.search(bare(raw[ids[k]])) and ids[k] != PRICE]
    plain = {k: long(score.runs(bare(raw[ids[k]]))) for k in spots}
    print(f'{len(spots)} of {len(turns) - 1} turns with a long number, from {len({ids[k][:15] for k in spots})} calls, have words that fit two numbers when punctuation is ignored. In {sum(plain[k] != true[k] for k in spots)} the longest number is the wrong one. {PRICE}, a price range, is left out.')
    for k in spots:
        why = score.REFS[ids[k]][2] if ids[k] in score.REFS else 'comma in the transcript' if plain[k] != true[k] else 'the longest number'
        digits = [s for s in published if got[s][k][0] and not re.search(r'\byüz\b', hyps[s].get(ids[k], ''), re.I)]
        print(f'  {ids[k]} longest {plain[k]} right {true[k]} ({why}) | systems that write digits: {sum(got[s][k][0] == true[k] for s in digits)} of {len(digits)} have it | {raw[ids[k]][:90]}')

    print('\nTurns with a long number: right, and wrong although the words fit the right number')
    for s in hyps: print(f'  {s:13}{sum(got[s][k][0] == true[k] for k in turns):4}{sum(got[s][k][0] != true[k] and true[k] in got[s][k] for k in turns):4}')

    print('\nPairs: agreed, right with the longest number on both sides | accepted, right when exactly one number fits both | left open, two fit')
    for x, y in itertools.combinations(hyps, 2):
        same = [k for k in range(len(refs)) if got[x][k][0] and got[x][k][0] == got[y][k][0]]
        fit = {k: {n for n in got[x][k] if n} & set(got[y][k]) for k in range(len(refs))}; single = [k for k in fit if len(fit[k]) == 1]
        print(f'  {x:13}{y:13}{len(same):4}{sum(got[x][k][0] == true[k] for k in same):4}  | {len(single):4}{sum(true[k] in fit[k] for k in single):4}  | {sum(len(v) > 1 for v in fit.values()):3}')


if __name__ == '__main__':
    main()
