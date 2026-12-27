import wait_live as live
from length import blind, ends, knows, look, verdict


def result(text, final=True, end=False, start=0.0):
    return dict(type='Results', is_final=final, speech_final=end, start=start, duration=1.0, channel=dict(alternatives=[dict(transcript=text)]))


SPEECH = dict(type='SpeechStarted')
CUT = [(1.0, result('yedi yüz otuz üç', end=True)), (2.2, SPEECH), (3.0, result('dokuz yüz altmış iki', end=True, start=2.0))]


def test_silence():
    s = knows({6})
    assert [s(x.split()) for x in ('tamam', 'yedi yüz otuz üç', 'yedi yüz otuz üç dokuz yüz altmış iki', 'bir iki üç dört beş altı yedi')] == [0.5, 2.0, 0.5, 1.0]
    assert [knows({6, 9})(x.split()) for x in ('bir iki üç dört beş altı', 'bir iki üç dört beş altı yedi', 'bir iki üç dört beş altı yedi sekiz dokuz')] == [1.0, 2.0, 0.5]


def test_a_long_pause_is_kept_only_when_the_length_is_known():
    assert look(CUT, lambda w: 0.5) == (True, 0.5) and look(CUT, blind) == (True, 1.0)
    assert look(CUT, knows({6})) == (False, 0.5)
    assert look(CUT, knows({3})) == (True, 1.0)                       # a wrong length that fits the first half


def test_same_as_the_live_scorer():
    """With the rule of WAIT.md this has to give what wait_live.py gives"""
    import json
    for r in map(json.loads, open(live.HERE / 'nova_500_1.jsonl', encoding='utf-8')):
        assert ends(r['messages'], blind) == live.ends(r['messages'], live.HOLD), r['segment_id']


def test_verdict():
    assert [verdict(*x) for x in ((4, 4, -.1), (5, 4, -.1), (4, 4, 0))] == ['WORKS', 'DOES NOT WORK', 'DOES NOT WORK']
