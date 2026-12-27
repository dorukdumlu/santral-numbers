# Needs no key and no network: three local servers speak the providers' message formats.
#   SANTRAL_DATA=<data folder> python -X utf8 -m pytest -q streaming
import asyncio, json, pathlib, sys

import pytest
import websockets

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import client, measure  # noqa: E402
from reader import long_numbers, score  # noqa: E402

A, B = 'Numaram iki yüz kırk bir', 'sekiz yüz altı.'                  # the caller stops in the middle of 241806
SPEED = 20


def fake(arm, script):
    """script: list of (audio seconds, kind, text). kind: part, final, end, late (an UtteranceEnd). Sent once that much audio is in."""
    def soniox(kind, text):
        tok = [dict(text=text, is_final=kind != 'part')] if text else []
        return dict(tokens=tok + ([dict(text='<end>', is_final=True)] if kind == 'end' else []))

    def nova(kind, text):
        if kind == 'late':
            return dict(type='UtteranceEnd', last_word_end=float(text))
        return dict(type='Results', is_final=kind != 'part', speech_final=kind == 'end', start=0.0, duration=nova.at, channel=dict(alternatives=[dict(transcript=text)]))

    def flux(kind, text):
        return dict(type='TurnInfo', event='EndOfTurn' if kind == 'end' else 'Update', transcript=text)

    make = dict(soniox=soniox, nova=nova, nova16=nova, flux=flux, flux16=flux)[arm]

    async def serve(ws):
        serve.auth.append(ws.request.headers['Authorization'])
        if serve.drop:
            serve.drop -= 1
            return await ws.close(1011)
        got, left = 0.0, list(script)
        async for m in ws:
            if isinstance(m, str):
                if m and 'model' in m:
                    serve.start = json.loads(m)
                    continue
                assert m == client.ARMS[arm].close
                break
            assert len(m) == client.ARMS[arm].rate * 2 * 8 // 100
            got += client.CHUNK_S
            serve.seconds = got
            while left and left[0][0] <= got:
                nova.at = left[0][0]
                await ws.send(json.dumps(make(*left.pop(0)[1:])))
        if arm == 'soniox':
            open_part = [x[2] for x in script if x[0] <= got][-1:] if script and script[0][1] == 'part' and len(script) == 1 else []
            await ws.send(json.dumps(dict(tokens=[dict(text=x, is_final=True) for x in open_part], finished=True)))   # it finalizes the rest
    serve.auth, serve.drop, serve.seconds, serve.start = [], 0, 0, None
    return serve


async def call(arm, serve, seconds=2.0):
    async with websockets.serve(serve, '127.0.0.1', 0) as s:
        url = f'ws://127.0.0.1:{s.sockets[0].getsockname()[1]}'
        got = await client.one(arm, b'\1\0' * int(8000 * seconds), url, SPEED)
    return got, client.replay(arm, got['messages'])


@pytest.fixture(autouse=True)
def keys(monkeypatch):
    monkeypatch.setenv('SONIOX_API_KEY', 'secret-s'); monkeypatch.setenv('DEEPGRAM_API_KEY', 'secret-d')


@pytest.mark.parametrize('arm', client.ARMS)
def test_pause_inside_a_number(arm):
    s = fake(arm, [(0.4, 'part', 'Numaram'), (0.8, 'end', A), (1.4, 'part', 'sekiz'), (2.6, 'end', B)])
    got, turn = asyncio.run(call(arm, s))
    assert turn.ends[0][1] == A and turn.whole() == f'{A} {B}' and len(turn.ends) == 2
    assert long_numbers(turn.whole()) == ['241806'] and long_numbers(turn.ends[0][1]) == []
    assert 4.0 <= s.seconds <= 4.3                                    # two seconds of silence, then it stops
    assert turn.ends[0][0] < got['spoken'] < turn.ends[1][0]
    assert 'secret' not in json.dumps(got)
    assert s.auth == ['Bearer secret-s' if arm == 'soniox' else 'Token secret-d']


@pytest.mark.parametrize('arm', client.ARMS)
def test_no_end_and_no_text(arm):
    s = fake(arm, [(1.0, 'part', A)])
    _, turn = asyncio.run(call(arm, s))
    assert not turn.ends and turn.whole() == A and 8.9 <= s.seconds <= 9.2
    s = fake(arm, [])
    _, turn = asyncio.run(call(arm, s))
    assert turn.whole() == '' and 4.9 <= s.seconds <= 5.2


def test_soniox_subwords_and_start():
    s = fake('soniox', [(0.4, 'final', 'Nu'), (0.5, 'final', 'maram'), (0.6, 'final', ' beş'), (0.7, 'part', ' yü'), (2.5, 'end', ' yüz')])
    _, turn = asyncio.run(call('soniox', s))
    assert turn.whole() == 'Numaram beş yüz'
    assert s.start['model'] == 'stt-rt-v6' and 'api_key' not in s.start


def test_nova_utterance_end_without_speech_final():
    s = fake('nova', [(0.6, 'final', A), (1.9, 'late', '0.6'), (2.3, 'final', B), (2.8, 'end', ''), (3.0, 'late', '2.3')])
    _, turn = asyncio.run(call('nova', s))
    assert [e[1] for e in turn.ends] == [A, f'{A} {B}']               # the last UtteranceEnd has no new text


def test_nova_interim_words_are_not_counted_twice():
    # AJ_5pGcDkDySbda_U005 as Nova sent it: the UtteranceEnd is for words that a speech_final has closed already
    s = fake('nova', [(0.8, 'end', 'Sekiz yüz kırk beş.'), (1.2, 'part', 'Yüz altmış'), (1.3, 'late', '0.7'), (2.4, 'end', 'Yüz altmış sekiz,')])
    _, turn = asyncio.run(call('nova', s))
    assert long_numbers(turn.whole()) == ['845168'] and [e[1] for e in turn.ends] == ['Sekiz yüz kırk beş.', 'Sekiz yüz kırk beş. Yüz altmış sekiz,']
    # and one that does end the turn, on words that are not final yet
    s = fake('nova', [(1.0, 'part', 'Altı yüz'), (1.8, 'late', '0.9'), (2.6, 'end', 'Altı yüz dokuz yüz on sekiz')])
    _, turn = asyncio.run(call('nova', s))
    assert turn.ends[0][1] == 'Altı yüz' and turn.whole() == 'Altı yüz dokuz yüz on sekiz'


def arm_run(tmp_path, s, name='soniox', **kw):
    import wave
    (tmp_path / 'hf/data/test').mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(kw.get('n', 2)):
        rows.append(dict(segment_id=f's{i}', file_name=f's{i}.wav'))
        with wave.open(str(tmp_path / f'hf/data/test/s{i}.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b'\1\0' * 8000)

    async def go():
        async with websockets.serve(s, '127.0.0.1', 0) as srv:
            url = f'ws://127.0.0.1:{srv.sockets[0].getsockname()[1]}'
            await client.run_arm(name, rows, tmp_path / 'out.jsonl', {name: url}, SPEED)
    asyncio.run(go())
    p = tmp_path / 'out.jsonl'
    return [json.loads(l) for l in open(p, encoding='utf-8')]


def test_retry_then_continue(tmp_path, monkeypatch):
    monkeypatch.setattr(client, 'DATA', tmp_path)
    s = fake('soniox', [(0.5, 'end', A)]); s.drop = 1
    rows = arm_run(tmp_path, s)
    assert sorted(r['segment_id'] for r in rows) == ['s0', 's1'] and sorted(len(r['errors']) for r in rows) == [0, 1]
    before = len(s.auth)
    assert len(arm_run(tmp_path, s, n=3)) == 3 and len(s.auth) == before + 1      # only the new turn is sent
    assert 'secret' not in (tmp_path / 'out.jsonl').read_text(encoding='utf-8')


def test_a_bad_key_stops_the_run(tmp_path, monkeypatch):
    monkeypatch.setattr(client, 'DATA', tmp_path)
    s = fake('soniox', []); s.drop = 10 ** 6
    assert arm_run(tmp_path, s, n=12) == []
    assert len(s.auth) <= 45


def test_flux16_audio_and_address():
    import numpy as np
    x = (8000 * np.sin(2 * np.pi * 440 * np.arange(8000) / 8000)).astype('<i2')
    y = np.frombuffer(client.convert(x.tobytes(), 8000, 16000), '<i2')
    assert len(y) == 16000 and np.abs(y[::2][100:-100] - x[100:-100]).max() < 80
    assert 'sample_rate=16000' in client.Flux16.url and 'sample_rate=8000' in client.Flux.url
    assert 'sample_rate=16000' in client.Nova16.url and 'sample_rate=8000' in client.Nova.url
    assert len(client.convert(y.tobytes(), 16000, 8000)) == len(x) * 2 and client.convert(b'ab', 8000, 8000) == b'ab'


def test_a_connection_that_hangs_is_opened_again(monkeypatch):
    monkeypatch.setattr(client, 'OPEN_S', 0.3)
    hung = []

    async def go():
        async def hang(r, w):
            hung.append(w)
            if len(hung) <= 2:
                return await asyncio.sleep(3)
            r2, w2 = await asyncio.open_connection('127.0.0.1', real.sockets[0].getsockname()[1])

            async def pipe(a, b):
                while data := await a.read(65536):
                    b.write(data)
                b.close()
            await asyncio.gather(pipe(r, w2), pipe(r2, w), return_exceptions=True)
        async with websockets.serve(fake('nova', [(0.5, 'end', A)]), '127.0.0.1', 0) as real:
            door = await asyncio.start_server(hang, '127.0.0.1', 0)
            got = await client.one('nova', b'\1\0' * 8000, f'ws://127.0.0.1:{door.sockets[0].getsockname()[1]}', SPEED)
            door.close()
        return got
    got = asyncio.run(go())
    assert got['opens'] == 3 and client.replay('nova', got['messages']).whole() == A


def test_scoring_rules():
    assert measure.verdict(113, 109) == 'HOLDS' and measure.verdict(113, 108) == 'IN BETWEEN'
    assert measure.verdict(112, 112) == 'IN BETWEEN' and measure.verdict(96, 96) == 'BREAKS' and measure.verdict(128, 119) == 'BREAKS'
    first, whole = [['241806'], [], [], []], [['241806'], ['241806'], ['53201'], []]
    assert measure.cuts(first, whole, ['', '241', 'evet', ''], range(4)) == ([1, 2], [1])
    n, k, _ = measure.pair([['12345'], ['12345'], [], ['5' * 6]], [['12345'], ['12346'], [], ['5' * 6]], [['12345'], ['12345'], [], []], list('abcd'))
    assert (n, k) == (2, 1)


def test_trial_has_no_long_number():
    turns = [json.loads(l) for l in open(client.DATA / 'hf/data/test/metadata.jsonl', encoding='utf-8')]
    t = client.pick_trial(turns, lambda r: long_numbers(r['text']))
    assert len(t) == 10 and not any(long_numbers(r['text']) for r in t)
