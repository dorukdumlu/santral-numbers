# A second number reader that shares no code with the authors' normalizer. It only checks score.py:
# every number where the two disagree is printed with the raw text, to be read by a person.
import collections, json, re, sys
sys.path.insert(0, 'scripts')
import score
score.STRICT = False
U = dict(zip('bir iki üç dört beş altı yedi sekiz dokuz'.split(), range(1, 10)))
T = dict(zip('on yirmi otuz kırk elli altmış yetmiş seksen doksan'.split(), range(10, 100, 10)))
FILL = {'ıı', 'ııı', 'ee', 'eee', 'e', 'ı', 'iı', 'ıh', 'hı', 'evet', 'yani'}
MONTHS = set('ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık'.split())
W = sorted([*U, *T, 'yüz', 'bin', 'sıfır'], key=len, reverse=True)
SUF = r"(?:'?(?:[yn]?[ıiuüae]|[dt][ae]n?|l[ıiuü]k?|inci|ıncı|uncu|üncü|nci|ncı|si|sı|ydi|de|da))?"

def lower(t): return t.replace('İ', 'i').replace('Iki', 'iki').replace('I', 'ı').lower()

def tokens(t):
    t = re.sub(r'(?<=\d)\.(?=\d{3}(?!\d))', '', lower(t))
    for m in re.finditer(r"\d+|[a-zçğıöşüâî']+|[,.:;?!…]", t):
        w = m.group()
        if w[0].isdigit(): yield 'd', w
        elif not w[0].isalpha(): yield 'p', w
        else:
            parts, rest = [], w
            while rest:
                x = next((x for x in W if rest.startswith(x)), None)
                if not x: break
                parts.append(x); rest = rest[len(x):]
            if parts and re.fullmatch(SUF, rest): yield from (('w', p) for p in parts)
            elif w not in FILL: yield 'x', w

def read(t):
    """Digit string of every run of neighbouring numbers."""
    runs, run, cur, low, comma = [], [], None, None, False
    def flush():
        nonlocal cur, low
        if cur is not None: run.append(str(cur) if not isinstance(cur, str) else cur)
        cur = low = None
    seq = [*tokens(t), ('x', ''), ('x', '')]
    for i, (k, w) in enumerate(seq[:-2]):
        if k == 'p': comma = True; continue
        after = seq[i + 1]
        # "yirmi, dört yüz" is 20 400; "sekiz hane" counts digits; ", bir de" means also; "on yedi haziran" is a day
        if k != 'x' and comma and w in U and after == ('w', 'yüz'): flush()
        elif k != 'x' and (after[1][:4] in ('hane', 'tane') or k == 'd' and after[1] in MONTHS or comma and (after[1] in MONTHS or w == 'bir' and after[1] == 'de' or w in T and seq[i + 2][1] in MONTHS)):
            flush()
            if run: runs.append(''.join(run)); run = []
        if k == 'x':
            flush()
            if run: runs.append(''.join(run)); run = []
            comma = False; continue
        # low = the size the next part must stay under to extend the current number
        if k == 'd':
            if isinstance(cur, int) and low == 1000 and len(w) <= 3 and w[0] != '0' and not comma: cur += int(w); low = 0
            else:
                flush(); cur, low = (w, 0) if w[0] == '0' and len(w) > 1 or len(w) > 3 else (int(w), 0)
        elif w == 'sıfır': flush(); cur, low = '0', 0
        elif w == 'yüz':
            if isinstance(cur, int) and 2 <= cur % 1000 <= 9 and low in (1, 0) : cur += cur % 1000 * 99; low = 100
            elif isinstance(cur, int) and low == 1000 and not comma: cur += 100; low = 100
            else: flush(); cur, low = 100, 100
        elif w == 'bin':
            if isinstance(cur, int) and 2 <= cur < 1000 and not comma: cur *= 1000; low = 1000
            else: flush(); cur, low = 1000, 1000
        else:
            v = U.get(w) or T[w]; room = 10 if w in U else 100
            if isinstance(cur, int) and low and low >= room and not (comma and low == 1000): cur += v; low = 1 if w in U else 10
            else: flush(); cur, low = v, 1 if w in U else 10
        comma = False
    flush()
    if run: runs.append(''.join(run))
    return runs

for a, b in (('Beş yüz yirmi yedi dokuz yüz on dört.', ['527914']), ('14 bin 800 lira', ['14800']), ('Iki yüz kırk bir sekiz yüz altı', ['241806']),
             ('Otuz ekim yetmiş dokuz, bin dokuz yüz yetmiş dokuz yani', ['30', '791979']), ('Sıfır beş yüz doksan dokuz dört yüz on iki otuz sekiz sıfır yedi', ['05994123807']),
             ('8.000 lira, 240 dakika', ['8000', '240']), ('Yedi yüz otuz üç, beş yüz beş, yüz doksan dört.', ['733505194']), ('bin yedi yüz elli altı sokak', ['1756']),
             ('yedi yüz yirmi, dört yüz elli üç', ['720453']), ('doksan, kırk dört, on yedi, sekiz hane', ['904417', '8']), ('sıfır altı iki yüz yetmiş, bir de iki bin', ['06270', '1', '2000']),
             ('on yedi altı doksan altı. On yedi haziran', ['17696', '17']), ('17 6 96 17 Haziran', ['17696', '17']), ('53, 90, 44, 17, 8 tane', ['53904417', '8'])):
    assert read(a) == b, (a, read(a), b)

if __name__ == '__main__':
    refs, hyps = score.load(); text = {r['segment_id']: r['text'] for r in refs}
    D = [json.loads(l) for l in open('out/numbers.jsonl', encoding='utf-8')]; n = collections.Counter(); out = []
    for d in D:
        h = hyps[d['system']].get(d['segment'], ''); there = d['ref'] in ''.join(read(h)); long = len(d['ref']) >= 5
        n[long, d['right'], there] += 1
        if d['right'] != there and (long or len(d['ref']) >= 3): out.append((not d['right'], long, d['system'], d['ref'], d['heard'], text[d['segment']], h))
    for k, v in sorted(n.items()): print('long' if k[0] else 'short', 'score.py right' if k[1] else 'score.py wrong', '| second reader finds it' if k[2] else '| second reader does not', v)
    diff = collections.Counter(d['segment'] for d in D if d['system'] == 'soniox' and len(d['ref']) >= 5 and d['ref'] not in ''.join(read(text[d['segment']])))
    print('references read differently:', len(diff))
    for s in diff: print('   ref', [x for x in score.runs(text[s]) if len(x) >= 5], '| second', read(text[s]), '|', text[s][:110])
    for o in sorted(out, key=lambda o: (-o[0], -o[1], o[2])): print('  ', 'MISSED ' if o[0] else 'LENIENT', o[2][:6], o[3], '->', o[4], '|', re.sub(r'\s+', ' ', o[6])[:120])
