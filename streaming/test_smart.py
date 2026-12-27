import numpy as np
import pytest

import smart
from smart import count, ends, methods, verdict

PARTS = [(1.0, 2.0), (2.6, 4.0)]                                      # speech stops at 1.8, is heard again at 2.6, stops at 3.8
WORDS = [('iki', 1.0), ('yüz', 1.2), ('kırk', 1.4), ('bir', 1.6), ('sekiz', 2.5), ('yüz', 2.8), ('altı', 3.2)]
STOPS = dict(fixed=0.6, smart=1.0)


def test_ends_and_counts():
    M = methods(WORDS, {(1.0, 2.0): False, (1.0, 4.0): True, (2.6, 4.0): False}, STOPS)
    got = {k: count(WORDS, True, ends(PARTS, f), PARTS) for k, f in M.items()}
    assert got['0.5 s for everyone'] == (True, True, pytest.approx(0.5))
    assert got['rule'] == (False, False, pytest.approx(1.0))          # 0.8 s until speech is heard again
    assert got['smart'] == (False, False, pytest.approx(0.2))         # not complete, then complete with the whole turn
    assert got['smart and rule'] == (False, False, pytest.approx(1.0))
    M = methods(WORDS, {(1.0, 2.0): True, (1.0, 4.0): True, (2.6, 4.0): False}, STOPS)
    assert count(WORDS, True, ends(PARTS, M['smart']), PARTS) == (True, True, pytest.approx(1.2))
    assert count(WORDS, True, ends(PARTS, M['smart and rule']), PARTS)[0] is False


def test_verdict():
    assert [verdict(*x) for x in ((2, 8, -9, -1), (2, 8, -9, 0), (8, 2, 1, 9), (5, 5, -1, 1))] == ['THE RULE IS BETTER', 'NO DIFFERENCE SHOWN', 'SMART TURN IS BETTER', 'NO DIFFERENCE SHOWN']


@pytest.mark.parametrize('part', range(5))
def test_same_as_pipecat(part):
    """Pipecat's own analyzer, fed frame by frame with a clock that follows the audio, ends the turns at the same moments"""
    base = pytest.importorskip('pipecat.audio.turn.smart_turn.base_smart_turn')
    from pipecat.audio.turn.base_turn_analyzer import EndOfTurnState
    clock = type('Clock', (), dict(now=0.0, monotonic=lambda self: self.now, perf_counter=lambda self: 0.0))()
    T = [t for t in smart.turns() if t[4]][part:25:5]
    real, base.time = base.time, clock
    try:
        for t in T:
            x, a = smart.audio(t[2], 0), smart.models()
            parts, said = smart.run(t, 0)
            a._stop_ms = 1200
            a.clear()
            a.update_vad_start_secs(0.2)
            start, stop, on, got = {p[0] for p in parts}, {p[1] for p in parts}, False, []
            for k in range(0, len(x) - smart.FRAME + 1, smart.FRAME):
                clock.now = 100 + (k + smart.FRAME) / smart.RATE
                now = clock.now - 100
                on = (on or any(abs(now - s) < 1e-6 for s in start)) and not any(abs(now - s) < 1e-6 for s in stop)
                done = a.append_audio(x[k:k + smart.FRAME].tobytes(), on) == EndOfTurnState.COMPLETE
                if any(abs(now - s) < 1e-6 for s in stop):
                    done = a._process_speech_segment(a._audio_buffer)[0] == EndOfTurnState.COMPLETE
                    if done:
                        a._clear(EndOfTurnState.COMPLETE)
                if done:
                    got.append(now)
            want = ends(parts, methods(t[3], said, STOPS)['smart 1.2 s'])
            assert len(got) == len(want) and np.allclose(got, want, atol=0.07), (t[0], got, want)
    finally:
        base.time = real
