# The whole path of clean.py on a made-up archive and local servers: unpack, send, score.
import asyncio, io, json, tarfile

import numpy as np
import websockets
from scipy.io import wavfile

import clean, client
from test_streaming import fake, keys  # noqa: F401


def test_unpack_send_score(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(clean, 'HERE', tmp_path)
    x = (0.5 * np.sin(2 * np.pi * 440 * np.arange(16000) / 16000)).astype(np.float32)
    text = 'Günde sadece on sekiz tane madalya alındı.'
    (tmp_path / 'dev.tsv').write_text(''.join(f'{k // 2}\t{k}.wav\t{text}\t-\t-\t16000\tMALE\n' for k in range(4)), encoding='utf-8', newline='\n')
    with tarfile.open(tmp_path / 'dev.tar.gz', 'w:gz') as tar:
        for k in range(4):                                            # FLEURS may hold float or 16-bit audio
            b = io.BytesIO(); wavfile.write(b, 16000, x if k % 2 else (x * 32767).astype(np.int16))
            info = tarfile.TarInfo(f'dev/{k}.wav'); info.size = len(b.getvalue()); b.seek(0)
            tar.addfile(info, b)
    clean.unpack(tmp_path / 'dev.tar.gz')
    a, b = (wavfile.read(tmp_path / 'wav' / f'{k}.wav')[1].astype(int) for k in (0, 1))
    assert a.max() > 16000 and np.abs(a - b).max() <= 1

    quiet = io.BytesIO(); wavfile.write(quiet, 16000, x / 300)            # about 59 dB below full scale
    up = clean.as_16_bit(quiet.getvalue()) / 32767
    assert abs(clean.level(up) + 26) < 0.1 and np.abs(up / up.max() - x / x.max()).max() < 0.001

    heard = dict(nova16=text, nova=text, flux16='Günde sadece on sekiz tane kitap', flux='Günde')
    servers = {k: fake(k, [(0.8, 'end', v)]) for k, v in heard.items()}

    async def go():
        up = [await websockets.serve(s, '127.0.0.1', 0) for s in servers.values()]
        await clean.send({k: f'ws://127.0.0.1:{u.sockets[0].getsockname()[1]}' for k, u in zip(servers, up)}, 20)
        for u in up:
            u.close()
    asyncio.run(go())                                                 # the servers check the size of every chunk, so the rate too
    assert all(len(open(tmp_path / f'streaming/{k}.jsonl', encoding='utf-8').readlines()) == 4 for k in heard)
    clean.report()
    out = capsys.readouterr().out
    assert 'nova16    0.0%' in out and 'WEAK ON CLEAN TURKISH TOO' in out and 'THE 8 KHZ MATTERS' in out
    assert [clean.verdict(g) for g in (5, 5.1, 15)] == ['THE PHONE RECORDINGS ARE THE PROBLEM', 'BOTH', 'WEAK ON CLEAN TURKISH TOO']
