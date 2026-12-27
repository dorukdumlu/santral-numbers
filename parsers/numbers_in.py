import re, unicodedata

ONES = " bir iki üç dört beş altı yedi sekiz dokuz".split(" ")
TENS = " on yirmi otuz kırk elli altmış yetmiş seksen doksan".split(" ")

def fold(text):  # "Iki", "İki" and "iki" become the same word
    return unicodedata.normalize("NFC", text).translate(str.maketrans("Iİı", "iii")).lower()

def say(n):  # 453 -> "dört yüz elli üç"
    h, t, o = n // 100, n // 10 % 10, n % 10
    return " ".join(w for w in (ONES[h] if h > 1 else "", "yüz" if h else "", TENS[t], ONES[o]) if w)

GROUPS = {fold(say(n)): str(n) for n in range(1, 1000)} | {"sifir": "0"}
WORD = "|".join(sorted({w for g in GROUPS for w in g.split()}, key=len, reverse=True)) + "|bin"
END = r"(?:'?y?(?:[dt][iuü]r?|m[iuü]ş))?"  # "üçtü", "altıydı", "beşmiş"
RUN = re.compile(rf"\b((?:{WORD})+(?:[\s,.]*\b(?:{WORD})+)*){END}\b")
FILLER = re.compile(r"[\s,.]*\b(?:e+|i+|[ei]?h?m+|şey)\b[\s,.]*|\.{2,}|…")

def numbers(text, digits=5):
    """For each number with at least this many digits: every way to read it with the fewest groups, greedy first."""
    found = []
    for run in RUN.findall(FILLER.sub(" ", fold(text))):
        words, ways = re.findall(rf"(?:{WORD})(?:\s*[,.])?", run), [[()]]
        for end in range(1, len(words) + 1):
            here = [way + (GROUPS[g],) for start in range(max(0, end - 4), end)
                    if (g := " ".join(words[start:end]).rstrip(" ,.")) in GROUPS for way in ways[start]]
            fewest = min(map(len, here), default=0)
            ways.append([way for way in here if len(way) == fewest])
        found.append(sorted((way for way in ways[-1] if len("".join(way)) >= digits), reverse=True))
    return [ways for ways in found if ways]

def read_back(way):
    """("724", "153") -> "yedi iki dört, bir beş üç" """
    return ", ".join(" ".join(ONES[int(d)] or "sıfır" for d in group) for group in way)


# The part above is in the post. Below: python -X utf8 parsers/numbers_in.py > out/numbers_in.txt
def main():
    import collections, pathlib, random, sys
    ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'scripts'))
    import readings as old, score
    from two_readings import PRICE
    show = lambda text: [[' '.join(w) for w in ways] for ways in numbers(text)]
    both = [['720 453', '724 153']]
    for text, want in {
        'yedi yüz yirmi dört yüz elli üç': both, 'Yedi yüz yirmi, dört yüz elli üç': [['720 453']],
        'yedi yüz yirmi dört yüz elli üç on sekiz. Doğru mu?': [['720 453 18', '724 153 18']],
        'Numaram yedi yüz yirmi dört yüz elli üç?': both, 'Yedi yüz yirmi, eee, dört yüz elli üç': both, 'yedi yüz yirmi dört... yüz elli üç': both,
        'yediyüz yirmidört yüz elliüç': both, unicodedata.normalize('NFD', 'YEDİ YÜZ YİRMİ DÖRT YÜZ ELLİ ÜÇ'): both,
        'üç yüz yirmi beş yüz kırk üç yüz on': [['320 540 310', '320 543 110', '325 140 310', '325 143 110']],
        'sıfır beş yüz otuz iki yüz yirmi üç kırk beş altmış yedi': [['0 530 223 45 67', '0 532 123 45 67']],
        'Numaram yedi yüz yirmi dört yüz elli üçtü.': both, 'Sekiz yüz kırk beş, yüz altmış altıydı': [['845 166']], 'yedi yüz yirmi dört yüz ondur': [['720 410', '724 110']],
        'dört sekiz iki bir yedi beş dokuz üç': [['4 8 2 1 7 5 9 3']], 'yüz yirmi bin dört yüz elli': [], 'Onu altında bir arayın, üç dakika': [], '': [],
    }.items():
        got = [sorted(w) for w in show(text)]; assert got == want, (text, got); print(f'  {text}: {got}')
    share = collections.defaultdict(list)
    for a in range(100, 1000):
        for b in range(100, 1000): share[f'{say(a)} {say(b)}'].append((str(a), str(b)))
    rng = random.Random(1); some = rng.sample(sorted(share), 60000)
    assert all([sorted(share[w])] == [sorted(x) for x in numbers(w)] for w in some); two = [w for w in share.values() if len(w) > 1]
    assert all(len(w) == 2 for w in two); same = collections.Counter()
    for (a, b), (c, d) in map(sorted, two): same[a[:2] == c[:2] and b[1:] == d[1:] and a[2] == '0' and c[2] == b[0] and d[0] == '1'] += 1
    assert all(numbers(w)[0][0][0] >= numbers(w)[0][-1][0] for w in some)
    clear = sum(numbers(read_back(way)) == [[tuple(''.join(way))]] for w in two for way in w)
    print(f'\n{sum(map(len, two))} of 810000 numbers of two three-digit groups share their words with exactly one other. numbers() gives both on {len(some)} random word strings of {len(share)}.')
    print(f'In {same[True]} of {len(two)} pairs only two neighbouring digits differ: the last of the first group (0 or n) and the first of the second (n or 1).')
    print(f'Read back digit by digit, {clear} of {sum(map(len, two))} of these numbers have only one reading, the right digits.')
    n = collections.Counter(len(numbers(' '.join(say(rng.randint(100, 999)) for _ in range(3)))[0]) for _ in range(30000)); print(f'Three random groups of three, ways to read: {dict(sorted(n.items()))} of 30000')
    print('Mobile numbers, "sıfır", prefix, then a group from 100 to 999: how many of the 900 groups fit two numbers')
    for p in range(530, 550): fits = [b for b in range(100, 1000) if len(numbers(f'sıfır {say(p)} {say(b)}')[0]) > 1]; print(f"  0{p}: {len(fits)}{f', from {fits[0]} to {fits[-1]}' if fits else ''}")

    score.STRICT = False; refs, heard = score.load(); c = collections.Counter(); print('\nWhole turns as Deepgram wrote them')
    for r in refs:
        i, text = r['segment_id'], heard['deepgram'].get(r['segment_id'], ''); want = [x for x in score.runs(r['text']) if len(x) >= 5]; got = numbers(text); open_ = [w for w in got if len(w) > 1]
        c['turns with a mobile number'] += any(x[:2] == '05' and len(x) == 11 or x[0] == '5' and len(x) == 10 for x in want)
        if i == PRICE: print(f'  left out, a price range: {[[" ".join(x) for x in w] for w in got]} | {text[:90]}'); continue
        kind = 'long number' if want else 'no long number'; c[kind, 'turns'] += 1; c[kind, 'nothing found'] += not got; c[kind, 'more than one reading'] += bool(open_); c[kind, 'old function on the whole turn: more than one'] += len(old.readings(text)) > 1; c[kind, 'old function on the whole turn: nothing'] += not old.readings(text)
        if want:
            hit = any(want[0].endswith(x) or x.endswith(want[0]) for w in got for x in map(''.join, w)); c[kind, 'one reading, right' if hit and not open_ else 'right one among them' if hit else 'wrong or nothing'] += 1
            greedy = [w[0] for w in got]; c[kind, 'longest reading is right'] += any(want[0].endswith(x) or x.endswith(want[0]) for x in map(''.join, greedy))
            c[kind, 'a wrong number'] += bool(got) and not hit; c[kind, 'a wrong number of the right length'] += bool(got) and not hit and any(len(''.join(x)) == len(want[0]) for w in got for x in w)
            if not hit: print(f'  not right {i} want {want} got {[[" ".join(x) for x in w] for w in got]} | {text[:110]}')
        if open_ and want:
            good = [any(want[0].endswith(x) or x.endswith(want[0]) for x in [''.join(way)]) for way in open_[0]]; c[f'read-back that is right: {good.index(True) + 1 if True in good else None}'] += 1
        if open_: print(f"  {i} {[' '.join(w) for w in open_[0]]}, read back: {read_back(open_[0][0])}")
        elif got and not want: print(f'  no long number {i} {got} | {text[:90]}')
    for k, v in c.items(): print(' ', k if isinstance(k, str) else ' '.join(k), v)
    print('\nThe same turns as Speechmatics wrote them, mostly in words. I had not looked at these when I wrote the function')
    c = collections.Counter()
    for r in refs:
        want = [x for x in score.runs(r['text']) if len(x) >= 5]; got = [w for w in numbers(heard['speechmatics'].get(r['segment_id'], '')) if len(w) > 1]
        if not got or r['segment_id'] == PRICE: continue
        hit = any(want and (want[0].endswith(x) or x.endswith(want[0])) for w in got for x in map(''.join, w)); c['turns with more than one reading'] += 1; c['the right number is one of them'] += hit
        c['the greedy reading is right'] += any(want and (want[0].endswith(x) or x.endswith(want[0])) for w in got for x in [''.join(w[0])]); c['one of the first two is right'] += any(want and (want[0].endswith(x) or x.endswith(want[0])) for w in got for x in map(''.join, w[:2]))
        if not hit: print(f"  none is right {r['segment_id']} want {want} got {[[' '.join(x) for x in w] for w in got]}")
    for k, v in c.items(): print(' ', k, v)


if __name__ == '__main__': main()
