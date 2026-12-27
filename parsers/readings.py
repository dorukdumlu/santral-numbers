ONES = " bir iki üç dört beş altı yedi sekiz dokuz".split(" ")
TENS = " on yirmi otuz kırk elli altmış yetmiş seksen doksan".split(" ")

def fold(text):  # "Iki", "İki" and "iki" become the same word
    return text.translate(str.maketrans("Iİı", "iii")).lower()

def say(n):
    h, t, o = n // 100, n // 10 % 10, n % 10
    return " ".join(w for w in (ONES[h] if h > 1 else "", "yüz" if h else "", TENS[t], ONES[o]) if w)

GROUPS = {fold(say(n)): str(n) for n in range(1, 1000)} | {"sifir": "0"}

def readings(text):
    """Every way to read the words with the fewest groups. A comma or full stop ends a group."""
    words, ways = fold(text).split(), [[()]]
    for end in range(1, len(words) + 1):
        found = [way + (GROUPS[g],) for start in range(max(0, end - 4), end)
                 if (g := " ".join(words[start:end]).rstrip(",.")) in GROUPS for way in ways[start]]
        fewest = min(map(len, found), default=0)
        ways.append([way for way in found if len(way) == fewest])
    return [" ".join(way) for way in ways[-1]]


# The part above is in the post. Below: python -X utf8 parsers/readings.py > out/readings.txt
def block(first):
    """Spoken as two groups of three: does readings() return exactly the numbers that share the words? Compared with SHARE."""
    return [(len(SHARE[w]), sorted(readings(w)) == sorted(SHARE[w]), readings(w)[0] if w else '') for w in WORDS[first::8]]


def start(share, words): globals().update(SHARE=share, WORDS=words)


def main():
    import collections, json, pathlib, re, sys
    from concurrent.futures import ProcessPoolExecutor
    ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'scripts')); import score; from two_readings import PRICE
    for s, want in {'yedi yüz yirmi dört yüz elli üç': ['720 453', '724 153'], 'Yedi yüz yirmi, dört yüz elli üç': ['720 453'], 'beş yüz yirmi yedi dokuz yüz on dört': ['527 914'], 'Iki yüz kırk bir sekiz yüz altı': ['241 806'],
                    'dört sekiz iki bir yedi beş dokuz üç': ['4 8 2 1 7 5 9 3'], 'elli üç yüz on yedi iki': ['50 317 2', '53 117 2'], 'sıfır beş otuz iki yüz yirmi üç kırk beş altmış yedi': ['0 5 30 223 45 67', '0 5 32 123 45 67'], 'merhaba': []}.items():
        assert sorted(readings(s)) == want, (s, readings(s)); print(f'  {s}: {readings(s)}')
    share = collections.defaultdict(list)
    for a in range(100, 1000):
        for b in range(100, 1000): share[f'{say(a)} {say(b)}'].append(f'{a} {b}')
    words = list(share); n = sum(map(len, share.values()))
    with ProcessPoolExecutor(8, initializer=start, initargs=(dict(share), words)) as pool: got = sum(pool.map(block, range(8)), [])
    open_ = sum(k for k, _, _ in got if k > 1); assert all(ok for _, ok, _ in got) and max(k for k, _, _ in got) == 2
    print(f'\n{n} numbers of two three-digit groups, {len(words)} word strings. readings() gives exactly the numbers that share the words, every time.')
    print(f'{open_} numbers, {open_ / n:.2%}, share their words with another one. Always taking the longer first group is wrong for {open_ // 2}, {open_ / 2 / n:.2%}.')

    score.STRICT = False; refs, heard = score.load(); long = lambda t: [x for x in score.runs(t) if len(x) >= 5]
    raw = {r['segment_id']: r['text'] for r in map(json.loads, open(ROOT / 'data/hf/data/test/metadata.jsonl', encoding='utf-8'))}
    known = set(re.findall(r'^  (AJ_\S+) longest', (ROOT / 'out/two_readings.txt').read_text(encoding='utf-8'), re.M))
    word = '|'.join(sorted({w for g in GROUPS for w in g.split()}, key=len, reverse=True)); run = re.compile(rf'\b(?:{word})\b(?:[,.]? (?:{word})\b)*')
    for name, texts in (('transcript', raw), ('Deepgram', heard['deepgram'])):
        c = collections.Counter(); rows = []
        for r in refs:
            want, i = long(r['text']), r['segment_id']
            if not want or i == PRICE: continue
            runs = [readings(m) for m in run.findall(fold(texts.get(i, '')))]; flat = [[x.replace(' ', '') for x in ways] for ways in runs]
            hit = [ways for ways in flat if any(want[0].endswith(x) or x.endswith(want[0]) for x in ways if len(x) > 4)]; two = any(len(ways) > 1 for ways in runs if len(ways[0].replace(' ', '')) > 4)
            c['turns'] += 1; c['more than one reading'] += two; c['right one among them'] += two and bool(hit); c['one reading'] += not two; c['one reading, right'] += (not two) and bool(hit)
            if two: rows.append(f"  {i} right {want[0]}: {[w for w in runs if len(w) > 1]}{'' if i in known else '  NOT IN two_readings.txt'}")
            elif i in known: rows.append(f'  {i} right {want[0]}: one reading {runs}')
        print(f'\n{name}: {dict(c)}'); print('\n'.join(rows))
    text = (ROOT / 'out/two_readings.txt').read_text(encoding='utf-8')
    for name, lines in (('all turns of two_readings.txt', re.findall(r'^  AJ_.*', text, re.M)), ('the ones where the longest number is wrong', [l for l in re.findall(r'^  AJ_.*', text, re.M) if '(the longest number)' not in l])):
        pairs = [tuple(map(int, re.search(r'write digits: (\d+) of (\d+)', l).groups())) for l in lines]; print(f'\nSystems that wrote digits, {name}: right in {sum(a for a, _ in pairs)} of {sum(b for _, b in pairs)}')


if __name__ == '__main__': main()
