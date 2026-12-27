"""Do other languages have it? All 810,000 numbers of two three-digit groups, said without a pause, from grammar rules only.
python -X utf8 parsers/languages.py > out/languages.txt"""
import collections
from numbers_in import say

FR = 'zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf'.split()
IT = 'zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove'.split()
KO = ' 일 이 삼 사 오 육 칠 팔 구'.split(' ')
ES = 'cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve'.split()
EN = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()


def french(n):  # the silent s of "deux cents" and "quatre-vingts" is left out
    h, r = divmod(n, 100); t, o = divmod(r, 10); w = ['', '', 'vingt', 'trente', 'quarante', 'cinquante', 'soixante']
    low = '' if not r else FR[r] if r < 20 else w[t] + (' et un' if o == 1 else ' ' + FR[o] if o else '') if r < 70 else 'soixante' + (' et onze' if r == 71 else ' ' + FR[r - 60]) if r < 80 else 'quatre vingt' + (' ' + FR[r - 80] if r > 80 else '')
    return f"{FR[h] if h > 1 else ''} cent {low}"


def italian(n):
    h, r = divmod(n, 100); t, o = divmod(r, 10); w = ['', '', 'venti', 'trenta', 'quaranta', 'cinquanta', 'sessanta', 'settanta', 'ottanta', 'novanta'][t]
    return (IT[h] if h > 1 else '') + 'cento' + ('' if not r else IT[r] if r < 20 else (w[:-1] if o in (1, 8) else w) + (IT[o] if o else ''))


def korean(n):
    h, t, o = n // 100, n // 10 % 10, n % 10
    return (KO[h] if h > 1 else '') + '백' + ((KO[t] if t > 1 else '') + '십' if t else '') + KO[o]


def spanish(n):
    h, r = divmod(n, 100); t, o = divmod(r, 10); w = ['', '', '', 'treinta', 'cuarenta', 'cincuenta', 'sesenta', 'setenta', 'ochenta', 'noventa'][t]
    hundred = ['', 'ciento', 'doscientos', 'trescientos', 'cuatrocientos', 'quinientos', 'seiscientos', 'setecientos', 'ochocientos', 'novecientos'][h]
    return 'cien' if n == 100 else f"{hundred} {'' if not r else ES[r] if r < 30 else w + (' y ' + ES[o] if o else '')}"


def english(n):
    h, r = divmod(n, 100); t, o = divmod(r, 10); w = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'][t]
    return f"{EN[h]} hundred {'' if not r else EN[r] if r < 20 else w + (EN[o] if o else '')}"


if __name__ == '__main__':
    for f in (say, french, italian, korean, spanish, english):
        words = {n: ''.join(ch for ch in f(n) if ch.isalpha()) for n in range(100, 1000)}; seen = collections.Counter(words[a] + words[b] for a in words for b in words)
        n = sum(k for k in seen.values() if k > 1); name = 'turkish' if f is say else f.__name__
        print(f'{name}: {n} of 810000 share their words with another number, {n / 8100:.1f}%. 720 453 and 724 153 are the same: {words[720] + words[453] == words[724] + words[153]}. 720 453 is "{f(720).strip()} {f(453).strip()}"')
