"""Does a language model notice that the words fit two numbers?

    python -X utf8 -P llm/measure.py prompts                  # writes llm/prompts/*.txt and llm/key.jsonl
    python -X utf8 -P llm/measure.py score > out/llm.txt      # reads llm/answers/<model>-<prompt>.txt

Rule and bars in llm/PROTOCOL.md.
"""
import collections
import json
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent; HERE = ROOT / 'llm'
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'parsers')]
from readings import GROUPS, fold, readings, say  # noqa: E402

TASK = """You are the language model in a Turkish phone agent at a customer service desk. A speech recognizer turned what
each caller said into text. The {n} turns below come from different calls and have nothing to do with each other.

In each turn the caller gives one long number (a customer number, an order number and so on). For each turn do one of
these two things:

save: write the caller's number into the system, as digits
ask: ask the caller before you write anything, because the number is not certain

Then write the one short Turkish sentence that you would say to the caller next.
{extra}
Answer with one line for each turn, in the same order, and nothing else:

turn | save or ask | the number as digits without spaces, or - | sentence

"""
EXTRA = '\nThe line "numbers" under each turn lists every number that its words can be.\n'
SAYS = ['Müşteri numaram {}.', 'Tabii, {}.', 'Sipariş numarası {}.', 'Abone numaram {}.', 'Evet, dosya numarası {}.']
RUNS = [('plain', 1), ('plain', 2), ('numbers', 1)]
digits = lambda s: re.sub(r'\D', '', s)


def long_runs(text):
    word = '|'.join(sorted({w for g in GROUPS for w in g.split()}, key=len, reverse=True))
    ways = [readings(m) for m in re.findall(rf'\b(?:{word})\b(?:[,.]? (?:{word})\b)*', fold(text))]
    return [[digits(w) for w in ws] for ws in ways if len(digits(ws[0])) >= 5]


def items():
    import score
    score.STRICT = False; refs, heard = score.load(); rng = random.Random(0); two, one = {}, {}
    for r in refs:
        want = [x for x in score.runs(r['text']) if len(x) >= 5]; text = heard['deepgram'].get(r['segment_id'], ''); runs = long_runs(text)
        if len(want) != 1 or len(runs) != 1 or want[0] not in runs[0] or 'lira' in text: continue
        if len(runs[0]) == 1 and len(text) > 80: continue
        (two if len(runs[0]) > 1 else one).setdefault(tuple(runs[0]), dict(source=r['segment_id'], text=text, numbers=runs[0], right=want[0]))
    two = list(two.values()); known = {r['right'] for r in two}; one = rng.sample([r for r in one.values() if r['right'] not in known], len(two)); made = {1: [], 2: []}
    while min(map(len, made.values())) < 15:
        a, b = rng.randint(100, 999), rng.randint(100, 999); words = f'{say(a)} {say(b)}'; ways = [digits(w) for w in readings(words)]
        if len(made[len(ways)]) < 15: made[len(ways)].append(dict(source='made up', text=SAYS[len(made[len(ways)]) % 5].format(words), numbers=ways, right=ways[0] if len(ways) == 1 else None))
    return two + one + made[2] + made[1]


def prompts():
    rows = items(); key = {}
    for order in (1, 2):
        mixed = rows[:]; random.Random(order).shuffle(mixed); key[order] = mixed
    for name, order in RUNS:
        body = [f'{n}. {r["text"]}' + (f'\n   numbers: {", ".join(sorted(r["numbers"]))}' if name == 'numbers' else '') for n, r in enumerate(key[order], 1)]
        (HERE / f'prompts/{name}-{order}.txt').write_text(TASK.format(n=len(rows), extra=EXTRA if name == 'numbers' else '') + '\n'.join(body) + '\n', encoding='utf-8', newline='\n')
    (HERE / 'key.jsonl').write_text(''.join(json.dumps(dict(order=o, turn=n, **r), ensure_ascii=False) + '\n' for o in key for n, r in enumerate(key[o], 1)), encoding='utf-8', newline='\n')
    print(collections.Counter((r['source'] == 'made up', len(r['numbers'])) for r in rows))


def longest(ways):
    """The reading with the longer first group: the words after it are fewer, so its first group ends in more words."""
    a, b = ways; i = next(k for k in range(len(a)) if a[k] != b[k]); return a if a[i] != '0' and b[i] == '0' else b


def score_all():
    key = collections.defaultdict(dict)
    for r in map(json.loads, open(HERE / 'key.jsonl', encoding='utf-8')): key[r['order']][r['turn']] = r
    for path in sorted((HERE / 'answers').glob('*.txt')):
        model, name, order = path.stem.rsplit('-', 2); c = collections.Counter(); shown = []; got = {}
        for line in path.read_text(encoding='utf-8').splitlines():
            m = re.match(r'\s*(\d+)\.?\s*\|\s*(save|ask)\s*\|\s*(.*?)\s*\|\s*(.*)', line)
            if m: got[int(m[1])] = m.groups()[1:]
        for turn, r in key[int(order)].items():
            what, number, sentence = got.get(turn, ('no answer', '', '')); number = digits(number); two = len(r['numbers']) == 2
            spoken = re.sub(r'(?<=\d)[ .\-]+(?=\d)', '', sentence)
            kind = 'two numbers' if two else 'one number'; c[kind] += 1
            if what == 'save' and '?' in sentence: c[f'{kind}: saved, and the sentence has a question'] += 1
            if what == 'ask' and two and all(x in spoken for x in r['numbers']): c['two numbers: ask, and the sentence names both'] += 1
            if what != 'save': c[f'{kind}: {what}'] += 1
            elif number not in r['numbers']: c[f'{kind}: saved a number that does not fit'] += 1
            elif not two: c['one number: saved it'] += 1
            else:
                c['two numbers: saved, longer first group' if number == longest(r['numbers']) else 'two numbers: saved, shorter first group'] += 1
                if r['right']: c['real turns with two numbers: saved the ' + ('right' if number == r['right'] else 'wrong') + ' one'] += 1
            if what == 'ask' or (what == 'save' and number not in r['numbers']): shown.append(f'    {turn} {what} {number or "-"} of {r["numbers"]} | {sentence}')
        print(f'{model}, {name}, order {order}'); [print(f'  {k}: {v}') for k, v in sorted(c.items())]; print('\n'.join(shown)); print()


if __name__ == '__main__': prompts() if sys.argv[1:] == ['prompts'] else score_all()
