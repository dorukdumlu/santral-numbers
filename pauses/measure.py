# Rules: pauses/PROTOCOL.md.
#   data/venv/Scripts/python -X utf8 pauses/measure.py times      zipformer word times, to data/word_times.jsonl
#   python -X utf8 pauses/measure.py                              the test
import collections, difflib, json, pathlib, re, sys, wave

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
Z, OUT = ROOT / 'data/zipformer/offline-full-context', ROOT / 'data/word_times.jsonl'
UNIT = 'bir iki üç dört beş altı yedi sekiz dokuz'.split()
TENS = 'on yirmi otuz kırk elli altmış yetmiş seksen doksan'.split()
NUMBER = {*UNIT, *TENS, 'yüz', 'sıfır'}                                     # "bin" is left out: "iki bin" may be one or two groups
turns = [json.loads(l) for l in open(ROOT / 'data/hf/data/test/metadata.jsonl', encoding='utf-8')]


def words(text):
    """Lower-case words of a text, and whether punctuation follows each."""
    text = re.sub(r'\bIki', 'İki', text).replace('I', 'ı').replace('İ', 'i').lower()
    return [(m[1], bool(re.match(r'[,.;:?!…]', m[2]))) for m in re.finditer(r"([\wçğıöşüâî']+)(\W*)", text)]


def boundary(a, b, c_after):
    """Does a new number have to start between a and b? True, False, or None when the words fit both."""
    if 'sıfır' in (a, b): return True
    if b == 'yüz': return None if a in UNIT[1:] else True                   # "dört yüz": decided by joints() from what is before
    if b in TENS: return a != 'yüz'                                         # "yüz yirmi" is one group
    return None if c_after == 'yüz' and b != 'bir' and (a in TENS or a == 'yüz') else a in UNIT     # "yirmi dört yüz" fits both


def joints(run):
    """One answer per joint of a run of number words."""
    out = [boundary(a, b, run[i + 2] if i + 2 < len(run) else None) for i, (a, b) in enumerate(zip(run, run[1:]))]
    for i, b in enumerate(run[1:]):
        if b == 'yüz' and out[i] is None:                                   # unit + "yüz": one group, unless the unit may belong to the left
            out[i] = None if i and out[i - 1] is None else False
    return out


def runs(ws):
    """Runs of number words: [(first index, [words])]."""
    out, cur = [], []
    for i, (w, _) in enumerate(ws + [('', False)]):
        if w in NUMBER: cur.append(i)
        elif cur: out.append((cur[0], [ws[j][0] for j in cur])); cur = []
    return out


def times():
    import sherpa_onnx
    from concurrent.futures import ThreadPoolExecutor
    local = [sherpa_onnx.OfflineRecognizer.from_transducer(tokens=str(Z / 'tokens.txt'), encoder=str(Z / 'encoder.int8.onnx'), decoder=str(Z / 'decoder.int8.onnx'),
             joiner=str(Z / 'joiner.int8.onnx'), num_threads=1, sample_rate=16000, feature_dim=80, decoding_method='greedy_search') for _ in range(4)]

    def one(job):
        k, t = job
        with wave.open(str(ROOT / 'data/hf/data/test' / t['file_name'])) as w:
            rate, x = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
        s = local[k].create_stream(); s.accept_waveform(rate, x[:38 * rate]); local[k].decode_stream(s); out = []
        for tok, at in zip(s.result.tokens, s.result.timestamps):
            if tok[0] in ' ▁' or not out: out.append([tok.strip(' ▁'), round(at, 2), round(at, 2)])
            else: out[-1][0] += tok; out[-1][2] = round(at, 2)
        return dict(segment_id=t['segment_id'], words=out)
    todo = [t for t in turns if any(len(r) >= 3 for _, r in runs(words(t['text'])))]
    with ThreadPoolExecutor(4) as pool:
        parts = pool.map(lambda k: [one((k, t)) for t in todo[k::4]], range(4))
        with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
            n = 0
            for part in parts:
                for r in part: f.write(json.dumps(r, ensure_ascii=False) + '\n'); n += 1
    print(n, 'turns')


def triples():
    heard = {r['segment_id']: r['words'] for r in map(json.loads, open(OUT, encoding='utf-8'))}; out, skipped = [], collections.Counter()
    for t in turns:
        if t['segment_id'] not in heard: continue
        ws, hs = words(t['text']), heard[t['segment_id']]; same = {}
        for m in difflib.SequenceMatcher(None, [w for w, _ in ws], [h[0] for h in hs], autojunk=False).get_matching_blocks():
            for d in range(m.size): same[m.a + d] = m.b + d
        for first, run in runs(ws):
            js = joints(run)
            for i in range(len(run) - 2):
                x, y = js[i], js[i + 1]
                if x is None or y is None: skipped['fits two numbers'] += 1; continue
                if x == y: continue
                k = [same.get(first + i + d) for d in range(3)]
                if None in k or k[1] != k[0] + 1 or k[2] != k[1] + 1: skipped['not heard as written'] += 1; continue
                p, q, r = (hs[j] for j in k)
                out.append(dict(call=t['call_id'], turn=t['segment_id'], words=run[i:i + 3], first=x, d1=p and round(q[1] - p[2], 2), d2=round(r[1] - q[2], 2),
                                mark=ws[first + i][1] or ws[first + i + 1][1]))
    return out, skipped


def report(name, rows):
    if not rows: print(f'{name}: none'); return
    calls, inv = np.unique([r['call'] for r in rows], return_inverse=True); pick = np.random.default_rng(0).integers(0, len(calls), size=(2000, len(calls)))
    per = lambda v: np.bincount(inv, weights=np.asarray(v, float), minlength=len(calls)); n = per(np.ones(len(rows)))
    right = [(r['d1'] > r['d2']) if r['first'] else (r['d2'] > r['d1']) for r in rows]; x = per(right)[pick].sum(1) / n[pick].sum(1); lo, hi = 100 * np.percentile(x, [2.5, 97.5])
    base = max(np.mean([r['first'] for r in rows]), 1 - np.mean([r['first'] for r in rows]))
    print(f'{name}: {sum(right)} of {len(rows)} right, {100 * np.mean(right):.1f}% [{lo:.1f}-{hi:.1f}], {len(calls)} calls; without sound {100 * base:.1f}%')
    for m in (.08, .16):
        keep = [k for k, r in enumerate(rows) if abs(r['d1'] - r['d2']) >= m - 1e-9]
        print(f'    difference of {m:.2f} s or more: {sum(right[k] for k in keep)} of {len(keep)} right, {100 * np.mean([right[k] for k in keep]):.1f}%, covers {100 * len(keep) / len(rows):.0f}%')


def open_places():
    """The places where the words fit two numbers, in turns with a long number (out/two_readings.txt). Seen before the test."""
    sys.path.insert(0, str(ROOT / 'scripts')); import score
    listed = set(re.findall(r'^  (AJ_\S+) longest', open(ROOT / 'out/two_readings.txt', encoding='utf-8').read(), re.M)); n = collections.Counter()
    heard = {r['segment_id']: r['words'] for r in map(json.loads, open(OUT, encoding='utf-8'))}; print('\nThe turns whose words fit two numbers')
    for t in turns:
        if t['segment_id'] not in listed: continue
        fixed = score.REFS.get(t['segment_id']); ws = words(t['text'].replace(*fixed[:2]) if fixed else t['text']); hs = heard[t['segment_id']]; w = [x for x, _ in ws]
        for i in range(len(w) - 2):
            if not (w[i] in (*TENS, 'yüz') and w[i + 1] in UNIT[1:] and w[i + 2] == 'yüz'): continue
            at = [j for j in range(len(hs) - 2) if [h[0] for h in hs[j:j + 3]] == w[i:i + 3]]; split = ws[i][1]
            if len(at) != 1: n['not heard as written'] += 1; print(f"  {t['segment_id']} {' '.join(w[i:i + 3])}: not heard as written"); continue
            p, q, s = hs[at[0]:at[0] + 3]; d1, d2 = round(q[1] - p[2], 2), round(s[1] - q[2], 2); ok = d1 > d2 if split else d2 > d1; sure = abs(d1 - d2) >= .08 - 1e-9
            n['right' if ok else 'wrong'] += 1; n['silent' if not sure else 'sure, right' if ok else 'sure, wrong'] += 1
            print(f"  {t['segment_id']} {' '.join(w[i:i + 3]):18} | {d1:.2f} {d2:.2f} | {'two groups after the first word' if split else 'longest number':32} {'right' if ok else 'wrong'}{'' if sure else ', under 0.08 s'}")
    print('  ', dict(n))


def self_test():
    f = lambda t: joints(t.split())
    assert f('beş yüz yirmi yedi dokuz yüz on dört') == [False, False, False, True, False, False, False]
    assert f('yirmi dört yüz elli') == [None, None, False] and f('kırk bir seksen üç sıfır yedi') == [False, True, False, True, True]
    assert f('otuz altı yüz') == [None, None] and f('beş yüz iki yüz') == [False, None, None] and f('elli bir yüz') == [False, True]


if __name__ == '__main__':
    self_test()
    if 'times' in sys.argv: times(); sys.exit()
    rows, skipped = triples(); clean = [r for r in rows if not r['mark']]
    print(len(rows), 'triples with one boundary;', dict(skipped))
    report('All, no punctuation', clean)
    report('With "yüz" second or third', [r for r in clean if 'yüz' in r['words'][1:]])
    report('Punctuation at a joint', [r for r in rows if r['mark']])
    open_places()
    print('\nWrong, no punctuation')
    for r in clean:
        if not ((r['d1'] > r['d2']) if r['first'] else (r['d2'] > r['d1'])): print(f"  {r['turn']} {' '.join(r['words'])} | {r['d1']:.2f} {r['d2']:.2f} | boundary {'first' if r['first'] else 'second'}")
