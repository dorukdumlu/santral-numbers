import wait
from wait import Turn, on_number, splits


def turn(text, gaps, ref=None):
    """gaps: seconds of silence after word k"""
    t, words = 0.0, []
    for k, w in enumerate(text.split()):
        words.append((w, t, t + 0.3)); t += 0.3 + gaps.get(k, 0.05)
    return Turn('c', words, ref or text)


def test_number_word():
    assert on_number('numaram iki yüz'.split()) and on_number('kırk bir'.split()) and not on_number('bana bir'.split())
    assert not on_number('kırk bir tane'.split()) and not on_number([])


def test_split_or_not():
    w = 'numaram iki yüz kırk bir sekiz yüz altı tamam'.split()
    assert [splits(w, k) for k in range(1, 9)] == [False, True, True, True, True, True, True, False]


def test_rule_and_price():
    inside = turn('numaram iki yüz kırk bir sekiz yüz altı', {4: 1.0})
    assert inside.broken(0.5, 0.5) and not inside.broken(0.5, 0.75) and not inside.broken(0.75, 0.75)
    assert inside.wait(0.5, 1.5) == 1.5
    before = turn('bir bakayım iki yüz kırk bir sekiz yüz altı evet', {1: 2.0})
    assert not before.broken(0.5, 0.5) and before.early(0.5, 2.0) and before.wait(0.5, 1.5) == 0.5


def test_verdict_and_halves():
    assert [wait.verdict(*x) for x in ((4, 8, -1), (4, 8, 0), (5, 8, -1), (8, 8, -1))] == ['WORKS', 'IN BETWEEN', 'IN BETWEEN', 'DOES NOT WORK']
    assert {wait.half(f'call{k}') for k in range(20)} == {0, 1}
