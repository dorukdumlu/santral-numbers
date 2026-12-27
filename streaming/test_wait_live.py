import asyncio, json

import websockets

import client, wait_live
from test_streaming import fake, keys  # noqa: F401


def res(t, text, end=False, start=0.0, dur=1.0):
    return t, dict(type='Results', is_final=end, speech_final=end, start=start, duration=dur, channel=dict(alternatives=[dict(transcript=text)]))


def test_hold():
    go_on = lambda dt: [res(1.0, 'Numaram iki yüz kırk bir.', True), (1.0 + dt, dict(type='SpeechStarted')), res(3.0, 'Sekiz yüz altı.', True, 1.0, 2.0)]
    assert wait_live.broken(go_on(0.3)) and not wait_live.broken(go_on(0.3), 0.5) and wait_live.broken(go_on(0.7), 0.5)
    other = [res(1.0, 'Dur bir bakayım.', True), (1.2, dict(type='SpeechStarted')), res(3.0, 'İki yüz kırk bir sekiz yüz altı.', True, 1.0, 2.0)]
    assert not wait_live.broken(other) and len(wait_live.ends(other, 0.5)[0]) == 2      # an early end, but no split number, and it is not held


def test_addresses():
    for a, ms, u in (('nova_500', 500, 1000), ('nova_575', 575, 1000), ('nova_1000', 1000, 1500)):
        assert f'endpointing={ms}&utterance_end_ms={u}&vad_events=true' in client.ARMS[a].url
    assert 'vad_events' not in client.Nova.url


def test_send_and_score(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(wait_live, 'HERE', tmp_path)
    T = [t for t in wait_live.turns() if len(t[2]) > 1][:3]
    seconds = wait_live.join_audio(T)
    assert abs(seconds - sum(g[-1]['end'] - g[0]['start'] for _, _, g in T)) < 0.1
    servers = {a: fake(a, [(0.8, 'end', 'iki yüz kırk bir'), (1.6, 'end', 'sekiz yüz altı')] if a != 'nova_1000' else [(1.6, 'end', 'iki yüz kırk bir sekiz yüz altı')])
               for a in wait_live.LIVE}

    async def go():
        up = [await websockets.serve(s, '127.0.0.1', 0) for s in servers.values()]
        await wait_live.send(T, {a: f'ws://127.0.0.1:{u.sockets[0].getsockname()[1]}' for a, u in zip(servers, up)}, 20)
        for u in up:
            u.close()
    asyncio.run(go())
    wait_live.report(T)
    out = capsys.readouterr().out
    assert '0.5 s for everyone                 3 and 3' in out and '1.0 s for everyone                 0 and 0' in out
