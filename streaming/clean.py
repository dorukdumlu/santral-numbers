# Nova and Flux on clean read Turkish (FLEURS), to see where Flux's errors on the phone calls come from. Rules: CLEAN.md.
#   python -X utf8 streaming/clean.py fetch            199 MB from Hugging Face, checked against its hash
#   python -X utf8 streaming/clean.py send             338 clips to four arms; run it again to continue after a stop
#   python -X utf8 streaming/clean.py score
import asyncio, hashlib, io, json, os, sys, tarfile, urllib.request, wave

import numpy as np
from scipy.io import wavfile

import client
from client import ARMS, DATA, replay
from reader import score  # noqa: F401  puts santral on the path
from santral.normalization import align, normalize_pair

HERE = DATA / 'fleurs'
REVISION = '70bb2e84b976b7e960aa89f1c648e09c59f894dd'
URL = f'https://huggingface.co/datasets/google/fleurs/resolve/{REVISION}/data/tr_tr/'
SHA256 = '7476fc01bc50750f2854dbc1b4fa285f00092808e7e43244e0b978e031cbe712'
CLIPS, RATE = 338, 16000
QUIET, RAISED = -45, -26                                              # dB below full scale, RMS of the clip
RUN = ['nova16', 'nova', 'flux16', 'flux']
PHONE, WEAK, BAND = 5, 15, 5                                          # points of word error rate, see CLEAN.md


def rows():
    """The same recording is never listed twice, but most sentences are read by two or three people."""
    out = []
    for line in open(HERE / 'dev.tsv', encoding='utf-8', newline='\n'):
        f = line.rstrip('\r\n').split('\t')
        out.append(dict(segment_id=f[1][:-4], file_name=f[1], sentence=f[0], text=f[2], samples=int(f[5])))
    return out


def level(x):
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)


def as_16_bit(raw):
    """16-bit samples. A clip under QUIET is raised first, while it still has its full precision (CLEAN.md, "Audio")."""
    rate, x = wavfile.read(io.BytesIO(raw))
    assert rate == RATE and x.ndim == 1, (rate, x.shape)
    assert x.dtype in (np.float32, np.int16), x.dtype
    x = x.astype(float) / (32767 if x.dtype == np.int16 else 1)
    if level(x) < QUIET:
        x *= min(10 ** ((RAISED - level(x)) / 20), 0.9 / np.abs(x).max())
    return np.clip(np.rint(x * 32767), -32768, 32767).astype('<i2')


def unpack(tar_path):
    want = {r['file_name']: r['samples'] for r in rows()}
    (HERE / 'wav').mkdir(exist_ok=True)
    with tarfile.open(tar_path) as tar:
        for m in tar:
            name = m.name.rsplit('/', 1)[-1]                          # only the name is used, never a path from the archive
            if m.isfile() and name in want:
                x = as_16_bit(tar.extractfile(m).read())
                assert len(x) == want.pop(name), name
                with wave.open(str(HERE / 'wav' / name), 'wb') as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(x.tobytes())
    assert not want, f'{len(want)} clips are not in the archive'


def fetch():
    HERE.mkdir(parents=True, exist_ok=True)
    for name in ('dev.tsv', 'audio/dev.tar.gz'):
        path = HERE / name.rsplit('/', 1)[-1]
        if not path.exists():
            part = path.with_suffix('.part')
            with urllib.request.urlopen(URL + name, timeout=60) as r, open(part, 'wb') as out:
                while block := r.read(1 << 20):
                    out.write(block)
            part.replace(path)
    with open(HERE / 'dev.tar.gz', 'rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == SHA256, 'dev.tar.gz is not the expected file, delete it and fetch again'
    unpack(HERE / 'dev.tar.gz')
    R = rows()
    assert len(R) == CLIPS == len({r['segment_id'] for r in R})
    print(f'{len(R)} clips, {len({r["sentence"] for r in R})} sentences, {sum(r["samples"] for r in R) / RATE / 60:.1f} minutes')


async def send(urls={}, speed=1.0):
    good = await asyncio.gather(*(client.run_arm(a, rows(), HERE / 'streaming' / f'{a}.jsonl', urls, speed, HERE / 'wav', RATE) for a in RUN))
    if not all(good):
        sys.exit('Some clips failed. Run the same command again to send only those.')


def verdict(gap):
    return 'WEAK ON CLEAN TURKISH TOO' if gap >= WEAK else 'THE PHONE RECORDINGS ARE THE PROBLEM' if gap <= PHONE else 'BOTH'


def report():
    R = rows()
    names, inv = np.unique([r['sentence'] for r in R], return_inverse=True)
    pick = np.random.default_rng(0).integers(0, len(names), size=(2000, len(names)))
    err, words, other = {}, {}, {}
    for a in RUN:
        got = {r['segment_id']: r['messages'] for r in map(json.loads, open(HERE / 'streaming' / f'{a}.jsonl', encoding='utf-8'))}
        missing = [r['segment_id'] for r in R if r['segment_id'] not in got]
        assert not missing, f'{a}: {len(missing)} clips not sent yet'
        e, n = [], []
        for r in R:
            x, y = normalize_pair(r['text'], replay(a, got[r['segment_id']]).whole())
            e.append(sum(align(x.split(), y.split()))); n.append(len(x.split()))
        err[a], words[a] = (np.bincount(inv, weights=v, minlength=len(names)) for v in (e, n))
        if a.startswith('flux'):
            other[a] = sum(any(set(m.get('languages') or []) - {'tr'} for _, m in got[r['segment_id']] if m.get('event') == 'EndOfTurn') for r in R)
    rate = lambda a: 100 * err[a].sum() / words[a].sum()
    drawn = lambda a: 100 * err[a][pick].sum(1) / words[a][pick].sum(1)
    span = lambda x: '[{:.1f}-{:.1f}]'.format(*np.percentile(x, [2.5, 97.5]))
    print(f'{len(R)} clips, {len(names)} sentences\n\nWord error rate')
    for a in RUN:
        print(f'    {a:7} {rate(a):5.1f}% {span(drawn(a))}' + (f'   a language other than Turkish in {other[a]} clips' if a in other else ''))
    gap = rate('flux16') - rate('nova16')
    print(f'\nFlux against Nova, 16 kHz: {gap:+.1f} points {span(drawn("flux16") - drawn("nova16"))}  {verdict(gap)}')
    for a in ('nova', 'flux'):
        d = rate(a) - rate(a + '16')
        print(f'8 kHz against 16 kHz, {a}: {d:+.1f} points {span(drawn(a) - drawn(a + "16"))}' + ('  THE 8 KHZ MATTERS' if d >= BAND else ''))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) == 2 else ''
    if what == 'fetch':
        fetch()
    elif what == 'send':
        if not os.environ.get('DEEPGRAM_API_KEY'):
            sys.exit('Not set: DEEPGRAM_API_KEY')
        asyncio.run(send())
    elif what == 'score':
        report()
    else:
        sys.exit('clean.py fetch | send | score')
