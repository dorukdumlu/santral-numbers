# Number accuracy of the eight published outputs. Rules: PROTOCOL.md.
#   python -X utf8 scripts/score.py            tables to stdout, details to out/
import collections, itertools, json, pathlib, re, sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'data' / 'code'))
from santral.normalization import align, normalize, normalize_pair  # noqa: E402

LONG, GROUP, DRAWS, SEED = 5, 4, 2000, 0
RUN = re.compile(r'(?<!\S)\d+(?: \d+)*(?!\S)')


# Spelling rules added after the first run, the same for both sides (PROTOCOL.md, "Changes").
WORDS = 'sıfır bir iki üç dört beş altı yedi sekiz dokuz on yirmi otuz kırk elli altmış yetmiş seksen doksan yüz bin'.split()
ANY = '|'.join(sorted(WORDS, key=len, reverse=True))
SUFFIX = r"(?:[ıiuü]?nc[ıiuü]|[dt][ae]n?|[yn]?[ıiuüae]|n?[ıiuü]n)"
SAFE = 'sıfır|iki|üç|dör[td]|beş|sekiz|dokuz|yirmi|otuz|kırk|elli|altmış|yetmiş|seksen|doksan'
F = re.IGNORECASE
GLUED = re.compile(rf"\b(?:{ANY}){{2,}}\b", F)
TAIL = re.compile(rf"(?:(?<=\d)|(?<=\d\W)|(?<=\d\W\W)|(?:\b(?:{ANY})\W{{1,2}}))((?:{SAFE})(?={SUFFIX}\b)|(?:bir|on|altı|yedi)(?=(?:[ıiuü]?nc[ıiuü]|[dt][ae])\b)){SUFFIX}\b", F)
STRICT = True

# Correction of 23 December 2026 (PROTOCOL.md, "Changes"). The same words can be two numbers: "yirmi dört yüz" is 20 400
# or 24 100. A comma after the tens decides it. Without one the longest number is taken, 24 100. MARK keeps two groups apart.
TENS, UNIT = 'on|yirmi|otuz|kırk|elli|altmış|yetmiş|seksen|doksan', 'iki|üç|dört|beş|altı|yedi|sekiz|dokuz'
MARK, MONTH = 'ayrıyeten', 'ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık'
APART = re.compile(rf'\b({TENS}|yüz)[,.;]\s+(?=(?:{UNIT})\s+yüz\b)', F)
NOT_PART = [re.compile(rf'[,.]?\s+(?=(?:(?:on\s+)?(?:{UNIT})|on|\d{{1,2}})\s+[ht]ane)', F),          # "on yedi, sekiz hane", "8 tane": eight digits
            re.compile(r'[,.]\s+(?=bir\s+de\b)', F),                                                # "iki yüz yetmiş, bir de": also
            re.compile(rf'[,.]\s+(?=(?:(?:{TENS})(?:\s+(?:bir|{UNIT}))?|bir|{UNIT})\s+(?:{MONTH})\b)', F),   # a day and its month
            re.compile(rf'\s+(?=\d{{1,2}}\s+(?:{MONTH})\b)', F)]
# Four references without that comma where the longest number is the wrong one, with what shows it.
REFS = {'AJ_RSzXJdyPummU_U035': ('yirmi dört yüz', 'yirmi, dört yüz', 'two turns earlier the caller says "Yedi yüz yirmi" and stops'),
        'AJ_k4ptdqzvvvLM_U011': ('doksan üç yüz', 'doksan, üç yüz', 'two turns earlier the caller says "Sıfır üç yetmiş dört": it ends in 0374'),
        'AJ_kEkCjrLHYcFs_U013': ('Elli üç yüz', 'Elli, üç yüz', 'the same number in AJ_bqp8QtVgh4ob_U005: "Beş sıfır üç bir yedi iki"'),
        'AJ_6y7M5G9wXL2W_U010': ('elli beş yüz,', 'elli, beş yüz,', 'the caller repeats the group: "beş yüz, beş yüz diyorum"')}


def spell(text, date_zero=True):
    text = re.sub(r'\bIki', 'İki', text or '').replace('’', "'")
    text = APART.sub(rf'\1 {MARK} ', text)
    for rule in NOT_PART:
        text = rule.sub(' ayrı ', text)
    text = GLUED.sub(lambda m: ' '.join(re.findall(ANY, m.group(), F)), text)
    text = re.sub(r'\b(\d{1,3}) bin (\d{1,3})(?!\d)', lambda m: str(int(m[1]) * 1000 + int(m[2])) if m[2][0] != '0' else m[0], text, flags=F)
    text = re.sub(r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})\b',
                  lambda m: f'{m[1]} {m[2] if date_zero else m[2].lstrip("0")} ayrı {m[3]}', text)
    text = re.sub(rf"(\d\d|\d\W{{1,2}}\d)'{SUFFIX}\b", r'\1', text, flags=F)
    text = re.sub(r'(\d)\.(?= [a-zçğıöşü])', r'\1', text)
    text = TAIL.sub(lambda m: re.sub('dörd$', 'dört', m.group()[:m.end(1) - m.start()], flags=F), text)
    text = re.sub(r',\s*bin\b', ' ayrı bin', text, flags=F)
    text = re.sub(r'\b(sıfır\s+\w+)\s+bin\b', r'\1 ayrı bin', text, flags=F)
    return re.sub(rf'([.?!])\s+Bir (?!(?:{ANY}|\d))', r'\1 ayrı bir ', text)


def runs(text, date_zero=True):
    return [m.group().replace(' ', '') for m in RUN.finditer(normalize(text if STRICT else spell(text, date_zero)).replace(f' {MARK} ', ' '))]


def runs_like(ref, text):
    """Runs of an output. A written date may carry a month zero that was not spoken: keep the reading that fits."""
    a, b = runs(text), runs(text, False)
    return b if not STRICT and len(match(ref, b)) > len(match(ref, a)) else a


def match(ref, hyp):
    """In-order matching. One number may equal up to GROUP joined neighbours on the other side.
    Returns {ref index: (first hyp index, last hyp index)}."""
    n, m = len(ref), len(hyp)
    best = [[(0, None)] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m, -1, -1):
            opts = [(best[i + 1][j][0], (1, 0, False))]
            if j < m:
                opts.append((best[i][j + 1][0], (0, 1, False)))
                for a, b in [(1, b) for b in range(1, GROUP + 1)] + [(a, 1) for a in range(2, GROUP + 1)]:
                    if i + a <= n and j + b <= m and ''.join(ref[i:i + a]) == ''.join(hyp[j:j + b]):
                        opts.append((a + best[i + a][j + b][0], (a, b, True)))
            best[i][j] = max(opts, key=lambda o: (o[0], o[1][2]))
    out, i, j = {}, 0, 0
    while i < n:
        a, b, hit = best[i][j][1]
        if hit:
            out.update({k: (j, j + b - 1) for k in range(i, i + a)})
        i, j = i + a, j + b
    return out


def distance(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]


def heard(ref, hyp, hit, i):
    """What the output has in place of the unmatched number i: digits, or '' when nothing is there."""
    lo = max((hit[k][1] + 1 for k in hit if k < i), default=0)
    hi = min((hit[k][0] for k in hit if k > i), default=len(hyp))
    left = max((k + 1 for k in hit if k < i), default=0)
    right = min((k for k in hit if k > i), default=len(ref))
    gap = hyp[lo:hi]
    if not gap:
        return ''
    if right - left == 1:
        return ''.join(gap)
    if right - left == len(gap):
        return gap[i - left]
    return min(gap, key=lambda g: distance(ref[i], g))


def self_test():
    assert match(['12', '345'], ['12', '345']) == {0: (0, 0), 1: (1, 1)}
    assert match(['12345'], ['12', '345']) == {0: (0, 1)}
    assert match(['12', '345'], ['12345']) == {0: (0, 0), 1: (0, 0)}
    assert match(['12345'], ['12346']) == {} and match(['5'], []) == {}
    assert match(['7', '12'], ['12', '7']) in ({0: (1, 1)}, {1: (0, 0)})
    assert match(['12345'], ['9', '12345', '8']) == {0: (1, 1)}
    assert match(['3', '3'], ['3']) in ({0: (0, 0)}, {1: (0, 0)})
    assert heard(['1', '23456', '7'], ['1', '2345', '7'], {0: (0, 0), 2: (2, 2)}, 1) == '2345'
    assert heard(['23456'], [], {}, 0) == '' and distance('12345', '1245') == 1
    assert runs('Beş yüz yirmi yedi dokuz yüz on dört.') == runs('527 914') == ['527914']
    global STRICT
    keep, STRICT = STRICT, False
    for a, b in (('14 bin 800 lira', 'on dört bin sekiz yüz lira'), ('Iki yüz kırk bir', 'iki yüz kırk bir'), ("84.09'da", 'seksen dört sıfır dokuzda'),
                 ('2034. cadde', 'iki bin otuz dördüncü cadde'), ('Otuzyedi on', 'otuz yedi on'), ('2 bin 847,63 TL', '2.847,63 TL'),
                 ("saat 15'te", 'saat on beşte'), ('kırk bir. Bir not aldım', 'kırk bir diye not aldım')):
        assert runs(a) == runs(b) != [], (a, runs(a), b, runs(b))
    for a, b in (('17.06.96', 'on yedi altı doksan altı'), ('14.04.1985', 'On dört Sıfır dört bin dokuz yüz seksen beş'), ('10.04.1985', 'on nisan bin dokuz yüz seksen beş'), ('79, 1979', 'yetmiş dokuz, bin dokuz yüz yetmiş dokuz')):
        assert len(match(runs(b), runs_like(runs(b), a))) == len(runs(b)), (runs(b), runs_like(runs(b), a))
    for a, b in (('241805', 'iki yüz kırk bir sekiz yüz altı'), ('14.05.1985', 'on dört sıfır dört bin dokuz yüz seksen beş'), ('14 bin 080', 'on dört bin sekiz yüz')):
        assert len(match(runs(b), runs_like(runs(b), a))) < len(runs(b)), a
    for a, b in (('yedi yüz yirmi dört yüz elli üç', ['724153']), ('yedi yüz yirmi, dört yüz elli üç', ['720453']), ('beş yüz, dört yüz on', ['500410']),
                 ('elli üç, doksan, kırk dört, on yedi, sekiz hane', ['53904417', '8']), ('sıfır altı iki yüz yetmiş, bir de iki bin', ['06270', '2000']),
                 ('on yedi altı doksan altı. On yedi haziran', ['17696', '17']), ('17 6 96 17 Haziran', ['17696', '17']), ('53, 90, 44, 17, 8 tane', ['53904417', '8']), ('dört yüz iki, beş yüz seksen altı', ['402586'])):
        assert runs(a) == b, (a, runs(a), b)
    STRICT = keep
    assert runs('8.000 lira') == runs('sekiz bin lira') == ['8000'] and runs('0532') == ['0532']


def load():
    refs = [json.loads(l) for l in open(ROOT / 'data/hf/data/test/metadata.jsonl', encoding='utf-8')]
    for r in refs:
        if not STRICT and r['segment_id'] in REFS:
            a, b, _ = REFS[r['segment_id']]
            assert r['text'].count(a) == 1
            r['text'] = r['text'].replace(a, b)
    hyps = {}
    for p in sorted((ROOT / 'data/code/results').glob('*/hypotheses.jsonl')):
        hyps[p.parent.name] = {r['segment_id']: r['text'] or '' for r in map(json.loads, open(p, encoding='utf-8'))}
    return refs, hyps


def ratio(err, tot, pick):
    return err[pick].sum(axis=1) / np.maximum(1, tot[pick].sum(axis=1))


def ci(x):
    return np.percentile(x, [2.5, 97.5])


def main():
    global STRICT
    STRICT = '--as-registered' in sys.argv
    self_test()
    print('Rule:', 'as registered' if STRICT else 'with the spelling rules')
    refs, hyps = load()
    calls, inv = np.unique([r['call_id'] for r in refs], return_inverse=True)
    pick = np.random.default_rng(SEED).integers(0, len(calls), size=(DRAWS, len(calls)))
    per_call = lambda v: np.bincount(inv, weights=np.asarray(v, float), minlength=len(calls))
    R = [runs(r['text']) for r in refs]
    is_long = [[len(x) >= LONG for x in rr] for rr in R]
    n_all, n_long = per_call([len(x) for x in R]), per_call([sum(x) for x in is_long])
    names, wer, ok_all, ok_long, H, detail = list(hyps), {}, {}, {}, {}, []
    for s in names:
        we, wn = [], []
        for r in refs:
            a, b = normalize_pair(r['text'], hyps[s].get(r['segment_id'], ''))
            we.append(sum(align(a.split(), b.split())) if a else len(b.split())); wn.append(len(a.split()))
        wer[s] = (per_call(we), per_call(wn))
        H[s] = [runs_like(R[k], hyps[s].get(r['segment_id'], '')) for k, r in enumerate(refs)]
        good_a, good_l = [], []
        for k, r in enumerate(refs):
            hit = match(R[k], H[s][k])
            good_a.append(len(hit)); good_l.append(sum(is_long[k][i] for i in hit))
            for i, x in enumerate(R[k]):
                detail.append(dict(system=s, segment=r['segment_id'], call=r['call_id'], condition=r['condition'], index=i,
                                   ref=x, right=i in hit, heard=x if i in hit else heard(R[k], H[s][k], hit, i)))
        ok_all[s], ok_long[s] = per_call(good_a), per_call(good_l)

    print(f'{int(n_all.sum())} numbers, {int(n_long.sum())} long, {sum(map(bool, R))} turns, {len(calls)} calls\n')
    order = sorted(names, key=lambda s: wer[s][0].sum() / wer[s][1].sum())
    print('Q1  system        WER    numbers right            long numbers right')
    for s in order:
        a, l = ratio(ok_all[s], n_all, pick), ratio(ok_long[s], n_long, pick)
        print(f'    {s:13}{100 * wer[s][0].sum() / wer[s][1].sum():5.2f}  {int(ok_all[s].sum()):4} {100 * ok_all[s].sum() / n_all.sum():5.1f}% '
              f'[{100 * ci(a)[0]:.0f}-{100 * ci(a)[1]:.0f}]      {int(ok_long[s].sum()):4} {100 * ok_long[s].sum() / n_long.sum():5.1f}% [{100 * ci(l)[0]:.0f}-{100 * ci(l)[1]:.0f}]')

    print('\nQ2  pairs where the lower-WER system gets fewer long numbers right')
    flips = 0
    for a, b in itertools.combinations(order, 2):
        dw = ratio(*wer[b], pick) - ratio(*wer[a], pick)
        dl = ratio(ok_long[b], n_long, pick) - ratio(ok_long[a], n_long, pick)
        if ok_long[b].sum() > ok_long[a].sum():
            sure = ci(dw)[0] > 0 and ci(dl)[0] > 0
            flips += sure
            print(f'    {a} -> {b}: WER +{100 * dw.mean():.1f} [{100 * ci(dw)[0]:.1f}, {100 * ci(dw)[1]:.1f}]  long +{100 * dl.mean():.1f} '
                  f'[{100 * ci(dl)[0]:.1f}, {100 * ci(dl)[1]:.1f}]  {"FLIPPED" if sure else "not separable"}')
    print('    flipped pairs:', flips)

    print('\nQ3  wrong long numbers: same length / shorter / longer / nothing there')
    for s in order:
        w = [d for d in detail if d['system'] == s and len(d['ref']) >= LONG and not d['right']]
        c = collections.Counter('none' if not d['heard'] else 'same' if len(d['heard']) == len(d['ref']) else
                                'shorter' if len(d['heard']) < len(d['ref']) else 'longer' for d in w)
        print(f'    {s:13}{len(w):4}: {c["same"]:3} / {c["shorter"]:3} / {c["longer"]:3} / {c["none"]:3}')

    print('\nQ4  two systems give the same long numbers')
    only = lambda x: [n for n in x if len(n) >= LONG]
    L, turns, table = [only(x) for x in R], sum(1 for x in R if only(x)), []
    for a, b in itertools.combinations(order, 2):
        agree = [k for k in range(len(refs)) if only(H[a][k]) and only(H[a][k]) == only(H[b][k])]
        table.append((a, b, len(agree), sum(only(H[a][k]) == L[k] for k in agree)))
    acc = [100 * t[3] / t[2] for t in table]
    print(f'    {turns} turns have a long number. Right when agreeing: {min(acc):.1f}-{max(acc):.1f}% over {len(table)} pairs; agreeing turns {min(t[2] for t in table)}-{max(t[2] for t in table)}')
    for t in table[:1] + sorted(table, key=lambda t: t[3] / t[2])[:3] + sorted(table, key=lambda t: t[3] / t[2])[-3:]:
        print(f'    {t[0]} + {t[1]}: {t[3]} of {t[2]}')

    print('\nReference check: five or more systems give the same other digits')
    by, sus = collections.defaultdict(list), set()
    for d in detail:
        by[d['segment'], d['index']].append(d)
    text = {r['segment_id']: r['text'] for r in refs}
    for key, ds in by.items():
        h, c = collections.Counter(d['heard'] for d in ds if not d['right'] and d['heard']).most_common(1)[0] if any(not d['right'] and d['heard'] for d in ds) else ('', 0)
        if c >= 5:
            sus.add(key); print(f'    {key[0]} ref {ds[0]["ref"]} | {c} systems {h} | {text[key[0]][:120]}')
    keep = [d for d in detail if (d['segment'], d['index']) not in sus]
    print(f'    without these {len(sus)}: ' + ', '.join(f'{s} {100 * np.mean([d["right"] for d in keep if d["system"] == s]):.1f}/{100 * np.mean([d["right"] for d in keep if d["system"] == s and len(d["ref"]) >= LONG]):.1f}' for s in order))
    if STRICT:
        return
    (ROOT / 'out').mkdir(exist_ok=True)
    with open(ROOT / 'out/numbers.jsonl', 'w', encoding='utf-8', newline='\n') as f:
        for d in detail:
            f.write(json.dumps(d, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
