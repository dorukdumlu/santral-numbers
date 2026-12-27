"""What three open Turkish tools do with words that fit two numbers.

    python -X utf8 -P parsers/check.py <damga> <tr-itn/src> <trnorm> > out/parsers.txt

damga 1.0.6 (PyPI), tr-itn f225c35 and trnorm 0c159ce (GitHub), unpacked and not installed. The three arguments are the
folders that hold the packages. Written after looking at some outputs: a description of the tools, not a registered test.
"""
import collections
import json
import multiprocessing
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAY = ['telefon numaram sıfır beş otuz iki yüz yirmi üç kırk beş altmış yedi', 'telefon numaram sıfır beş otuz, iki yüz yirmi üç kırk beş altmış yedi', 'telefon numaram sıfır beş otuz. İki yüz yirmi üç kırk beş altmış yedi',
       'yedi yüz yirmi dört yüz elli üç', 'yedi yüz yirmi, dört yüz elli üç', 'müşteri numaram beş yüz doksan üç yüz yetmiş dört', 'yirmi dört yüz lira',
       'beş yüz yirmi yedi dokuz yüz on dört', 'dört sekiz iki bir yedi beş dokuz üç',
       'sıfır beş yüz otuz iki yüz yirmi üç kırk beş altmış yedi', 'sıfır beş yüz otuz, iki yüz yirmi üç, kırk beş, altmış yedi', 'sıfır beş yüz otuz iki, yüz yirmi üç, kırk beş, altmış yedi']
MOBILE = [501, 505, 506, 507, *range(530, 550), 551, 552, 553, 554, 555, 559]  # prefixes used for the made-up numbers, not checked against the regulator's list
only = lambda s: re.sub(r'\D', '', s)
written = lambda s: ''.join(only(m) for m in re.findall(r'\d[\d .,\-/]*\d|\d', s))


def two(a, b, prefixes=None):
    """The other number with the same words as a + b, two groups of three digits, or None."""
    if a % 10 == 0 and b >= 200: a, b = a + b // 100, 100 + b % 100
    elif a % 10 >= 2 and b < 200: a, b = a - a % 10, a % 10 * 100 + b % 100
    else: return None
    return (a, b) if prefixes is None or a in prefixes else None


def there_and_back(job):
    """damga writes the number out in words, then reads its own words. With a comma at the joint too."""
    kind, seed, n = job; sys.path.insert(0, sys.argv[1]); import damga
    read, say, rng, c, shown = damga.InverseNormalizer().normalize, damga.TextNormalizer(lang='tr').normalize, random.Random(seed), collections.Counter(), []
    for _ in range(n):
        a, b = rng.choice(MOBILE) if kind == 'mobile' else rng.randint(100, 999), rng.randint(100, 999)
        s = f'0{a} {b} {rng.randint(10, 99)} {rng.randint(10, 99)}' if kind == 'mobile' else f'{a} {b}'
        w = say(s); first = say(str(a)); start = 'sıfır ' if kind == 'mobile' else ''
        assert w.startswith(start + first), (s, w)
        comma = start + first + ',' + w[len(start + first):]; open_ = two(a, b, MOBILE if kind == 'mobile' else None) is not None; back, back2 = read(w), read(comma)
        c['numbers'] += 1; c['two numbers fit'] += open_; c['came back as another number'] += only(back) != only(s); c['of these, two numbers fit'] += open_ and only(back) != only(s)
        c['with the comma, another number'] += only(back2) != only(s); c['of these, two numbers fit, with the comma'] += open_ and only(back2) != only(s)
        c['round first group, two numbers fit'] += open_ and a % 10 == 0
        if only(back) != only(s) and len(shown) < 1: shown.append(f'{s} -> {w} -> {back}; with a comma -> {back2}')
    return kind, c, shown


def main():
    sys.path[:0] = [str(ROOT / 'scripts'), *sys.argv[1:4]]; import damga, score, tr_itn, trnorm
    read = damga.InverseNormalizer().normalize
    print('Sentences\n'); [print(f'  {s}\n      damga   {read(s)}\n      tr-itn  {tr_itn.cevir(s)}') for s in SAY]
    print('\ntrnorm turns digits into words, for word error rate\n'); [print(f'  {s} -> {trnorm.normalize(s)}') for s in ('720 453', '724 153')]
    print('\ndamga reads back its own words\n'); total = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list)
    with multiprocessing.Pool(4) as pool:
        for kind, c, shown in pool.imap(there_and_back, [(k, s, 250) for k in ('customer', 'mobile') for s in range(4)]): total[kind] += c; ex[kind] += shown
    for kind in total: print(f'  {kind}: {dict(total[kind])}'); [print('     ', e) for e in ex[kind][:2]]
    score.STRICT = False; refs, heard = score.load(); long = lambda t: [x for x in score.runs(t) if len(x) >= 5]
    listed = set(re.findall(r'^  (AJ_\S+) longest', (ROOT / 'out/two_readings.txt').read_text(encoding='utf-8'), re.M)); c = collections.Counter(); rows = []
    for r in refs:
        want, i = long(r['text']), r['segment_id']; t = heard['deepgram'].get(i, '')
        if not want: continue
        c['turns'] += 1; out = read(t); ok = all(x in written(out) for x in want); mine = long(t) == want; c['damga right'] += ok; c['reader of the post right'] += mine
        c['tr-itn right'] += all(x in written(tr_itn.cevir(t)) for x in want)
        if mine and not ok: kind = 'two numbers fit' if i in listed else 'a spoken "bir" stays a word' if re.search(r'\bbir\b', out, re.I) else 'other'; c['damga misses: ' + kind] += 1; rows.append(f'  {i} {kind}: {want} | {out[-70:]}')
        if ok and not mine: c['damga right, reader of the post not'] += 1
        if i in listed: c['of the turns where two numbers fit, damga ' + ('right' if ok else 'wrong')] += 1
    print("\nThe words Deepgram wrote in the turns with a long number\n"); [print(f'  {k}: {v}') for k, v in c.items()]; print(); print('\n'.join(rows))


if __name__ == '__main__': main()
