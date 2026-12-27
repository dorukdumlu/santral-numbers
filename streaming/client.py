# Sends the caller turns to streaming recognizers at the speed of speech and stores every message. Rules: PROTOCOL.md.
#   python -X utf8 streaming/client.py --trial            ten turns per arm
#   python -X utf8 streaming/client.py                    all turns; run it again to continue after a stop
# Keys come from SONIOX_API_KEY and DEEPGRAM_API_KEY and are never written.
import argparse, asyncio, json, os, pathlib, random, sys, time, wave
from urllib.parse import urlencode

import numpy as np
import websockets

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = pathlib.Path(os.environ.get('SANTRAL_DATA', ROOT / 'data'))
RATE, CHUNK_S = 8000, 0.08
SILENCE = dict(least=2.0, no_text=3.0, most=7.0)
TRIES = 3                                                             # of a whole turn
OPENS, OPEN_S = 10, 4                                                 # of opening a connection, before anything is sent


class Stop(Exception):
    """Nothing works for this arm: a wrong key, no credit, no network."""


class Turn:
    """Text and ends of one turn. `final` will not change. `interim` is a guess at the words after it and may be replaced."""

    def __init__(self):
        self.final, self.interim, self.new, self.ends, self.closed = [], '', False, [], 0.0

    def add(self, text, final):
        if final:
            self.final.append(text)
            self.interim = ''
        else:
            self.interim = text
        self.new = self.new or bool(text.strip())

    def end(self, t):
        if self.new:                                                  # an end without new words is not an end of a turn
            self.ends.append((t, self.whole()))
            self.final.append(' ')
        self.new = False

    def whole(self):
        return ' '.join((''.join(self.final) + ' ' * (self.interim[:1] != ' ') * bool(self.interim) + self.interim).split())


def convert(pcm, source, target):
    """Between 8 and 16 kHz. Going up adds no sound above 4 kHz."""
    from scipy.signal import resample_poly
    if source == target:
        return pcm
    return np.clip(np.rint(resample_poly(np.frombuffer(pcm, '<i2').astype(float), target, source)), -32768, 32767).astype('<i2').tobytes()


class Soniox:
    rate = RATE
    key, slots, gap = 'SONIOX_API_KEY', 9, 0.65                       # limits: 10 streams at once, 100 starts a minute
    url = 'wss://stt-rt.soniox.com/transcribe-websocket'
    start = json.dumps(dict(model='stt-rt-v6', audio_format='pcm_s16le', sample_rate=RATE, num_channels=1,
                            language_hints=['tr'], language_hints_strict=True, enable_endpoint_detection=True))
    close = ''                                                        # an empty text frame ends the stream
    auth = 'Bearer'

    @staticmethod
    def read(turn, m, t):
        if m.get('error_code'):
            raise RuntimeError(f'{m["error_code"]} {m.get("error_type")}')
        turn.interim, guess = '', ''
        for tok in m.get('tokens', []):
            if tok['text'] == '<end>':
                turn.end(t)
            elif tok['text'] == '<fin>':
                pass
            elif tok.get('is_final'):
                turn.add(tok['text'], True)
            else:
                guess += tok['text']
        if guess:
            turn.add(guess, False)


class Nova:
    rate = RATE
    key, slots, gap = 'DEEPGRAM_API_KEY', 20, 0.1
    url = 'wss://api.deepgram.com/v1/listen?' + urlencode(dict(
        model='nova-3', language='tr', encoding='linear16', sample_rate=RATE, channels=1, punctuate='true', smart_format='false',
        numerals='false', interim_results='true', endpointing=500, utterance_end_ms=1000))
    start, close, auth = None, json.dumps({'type': 'CloseStream'}), 'Token'

    @staticmethod
    def read(turn, m, t):
        if m.get('type') == 'Results':
            text = m['channel']['alternatives'][0]['transcript']
            turn.add(text + ' ', True) if m.get('is_final') else turn.add(text, False)
            if m.get('speech_final'):
                turn.end(t)
                turn.closed = m['start'] + m['duration']
        elif m.get('type') == 'UtteranceEnd' and m['last_word_end'] > turn.closed:     # not one for words that have ended already
            turn.end(t)
        elif m.get('type') == 'Error':
            raise RuntimeError(str(m.get('code') or m.get('description')))


class Nova16(Nova):
    rate = 2 * RATE
    url = Nova.url.replace(f'sample_rate={RATE}', f'sample_rate={2 * RATE}')


class Flux:
    rate = RATE
    key, slots, gap = 'DEEPGRAM_API_KEY', 20, 0.1
    url = 'wss://api.deepgram.com/v2/listen?' + urlencode(dict(
        model='flux-general-multi-v1.5', language_hint='tr', encoding='linear16', sample_rate=RATE))
    start, close, auth = None, json.dumps({'type': 'CloseStream'}), 'Token'

    @staticmethod
    def read(turn, m, t):
        if m.get('type') == 'TurnInfo':
            done = m['event'] == 'EndOfTurn'
            turn.add(m['transcript'] + ' ' * done, done)              # the transcript of the whole open turn
            if done:
                turn.end(t)
        elif m.get('type') in ('Error', 'FatalError'):
            raise RuntimeError(str(m.get('code') or m.get('description')))


class Flux16(Flux):
    rate = 2 * RATE
    url = Flux.url.replace(f'sample_rate={RATE}', f'sample_rate={2 * RATE}')


ARMS = {'soniox': Soniox, 'nova': Nova, 'nova16': Nova16, 'flux': Flux, 'flux16': Flux16}


def replay(arm, messages):
    """The state of a turn from its stored messages. The scorer uses this, so a fault in reading can be fixed later."""
    turn = Turn()
    for t, m in messages:
        ARMS[arm].read(turn, m, t)
    return turn


async def send_audio(ws, pcm, turn, clock, speed, rate):
    """Returns the time the last speech chunk went out."""
    size = int(rate * CHUNK_S) * 2
    pcm += b'\0' * (-len(pcm) % size)
    begin, n = clock(), 0

    async def pace(chunk):
        nonlocal n
        await ws.send(chunk)
        n += 1
        await asyncio.sleep(max(0, (begin + n * CHUNK_S / speed) - clock()))

    for i in range(0, len(pcm), size):
        await pace(pcm[i:i + size])
    spoken, sent = clock(), 0.0
    while sent < SILENCE['most']:
        if sent >= SILENCE['least'] and turn.ends and not turn.new:
            break
        if sent >= SILENCE['no_text'] and not turn.whole():
            break
        await pace(b'\0' * size)
        sent += CHUNK_S
    return spoken


async def connect(a, url):
    for k in range(1, OPENS + 1):
        try:
            return k, await websockets.connect(url, additional_headers={'Authorization': f'{a.auth} {os.environ[a.key]}'},
                                               open_timeout=OPEN_S, close_timeout=5, max_size=None)
        except (OSError, asyncio.TimeoutError):
            if k == OPENS:
                raise


async def one(arm, pcm, url=None, speed=1.0, source=RATE):
    a, turn, log = ARMS[arm], Turn(), []
    pcm = convert(pcm, source, a.rate)
    opens, ws = await connect(a, url or a.url)
    zero = time.perf_counter()
    clock = lambda: time.perf_counter() - zero
    async with ws:
        async def listen():
            async for raw in ws:
                t, m = round(clock(), 4), json.loads(raw)
                log.append((t, m))
                a.read(turn, m, t)

        ear = asyncio.create_task(listen())
        try:
            if a.start:
                await ws.send(a.start)
            mouth = asyncio.create_task(send_audio(ws, pcm, turn, clock, speed, a.rate))
            await asyncio.wait({ear, mouth}, return_when=asyncio.FIRST_COMPLETED)
            if ear.done():                                            # the server hung up before the audio was out
                mouth.cancel()
                await ear
                raise RuntimeError('closed early')
            spoken = await mouth
            await ws.send(a.close)
            await asyncio.wait_for(ear, 20)
        finally:
            ear.cancel()
    return dict(spoken=round(spoken, 4), opens=opens, messages=log)


async def run_arm(arm, turns, path, urls, speed, folder=None, source=RATE):
    a = ARMS[arm]
    have = {json.loads(l)['segment_id'] for l in open(path, encoding='utf-8')} if path.exists() else set()
    todo = [r for r in turns if r['segment_id'] not in have]
    print(f'{arm}: {len(todo)} to send, {len(have)} already stored', flush=True)
    slots, gate, next_start, done, failed = asyncio.Semaphore(a.slots), asyncio.Lock(), 0.0, 0, 0

    async def work(r, out):
        nonlocal next_start, done, failed
        with wave.open(str((folder or DATA / 'hf/data/test') / r['file_name'])) as w:
            assert (w.getframerate(), w.getsampwidth(), w.getnchannels()) == (source, 2, 1)
            pcm = w.readframes(w.getnframes())
        errors = []
        async with slots:
            for k in range(TRIES):
                async with gate:
                    await asyncio.sleep(max(0, next_start - time.perf_counter()))
                    next_start = time.perf_counter() + a.gap / speed
                try:
                    got = await one(arm, pcm, urls.get(arm), speed, source)
                    break
                except (OSError, RuntimeError, asyncio.TimeoutError, websockets.WebSocketException) as e:
                    errors.append(f'{type(e).__name__}: {str(e)[:200]}')
                    await asyncio.sleep(2 ** k / speed)
            else:
                failed += 1
                print(f'{arm}: {r["segment_id"]} failed: {errors[-1]}', flush=True)
                if failed >= 5 and not done:
                    raise Stop(f'{arm}: the first five turns failed, stopping')
                return                                                # not stored, so a second run tries it again
        out.write(json.dumps(dict(segment_id=r['segment_id'], errors=errors, **got), ensure_ascii=False) + '\n')
        out.flush()
        done += 1
        if done % 100 == 0 or done == len(todo):
            print(f'{arm}: {done} of {len(todo)}', flush=True)

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'a', encoding='utf-8', newline='\n') as out:
        tasks = [asyncio.create_task(work(r, out)) for r in todo]
        try:
            await asyncio.gather(*tasks)
        except Stop as e:
            print(e, flush=True)
        finally:
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
    print(f'{arm}: finished, {done} stored, {failed} failed', flush=True)
    return not failed


def pick_trial(turns, is_long):
    return random.Random(0).sample([r for r in turns if not is_long(r) and r['duration'] >= 2], 10)


async def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--trial', action='store_true')
    p.add_argument('--arms', nargs='+', choices=ARMS, default=['soniox', 'nova', 'flux', 'flux16'])
    args = p.parse_args(argv)
    missing = sorted({ARMS[a].key for a in args.arms if not os.environ.get(ARMS[a].key)})
    if missing:
        sys.exit('Not set: ' + ', '.join(missing))
    turns = [json.loads(l) for l in open(DATA / 'hf/data/test/metadata.jsonl', encoding='utf-8')]
    if args.trial:
        from reader import long_numbers
        turns = pick_trial(turns, lambda r: long_numbers(r['text']))
    folder = DATA / 'streaming' / ('trial' if args.trial else 'full')
    good = await asyncio.gather(*(run_arm(a, turns, folder / f'{a}.jsonl', {}, 1.0) for a in args.arms))
    if not all(good):
        sys.exit('Some turns failed. Run the same command again to send only those.')


if __name__ == '__main__':
    asyncio.run(main())
