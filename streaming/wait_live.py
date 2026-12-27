# The rule of WAIT.md with nova live. Rules: WAIT.md, "Live".
#   python -X utf8 streaming/wait_live.py send | score
import asyncio, collections, json, os, sys, wave

import numpy as np

import client
import wait
from client import DATA, RATE, Nova
from reader import score
from wait import numbers, on_number

HERE = DATA / 'streaming/wait'
ROUNDS, V, HOLD = 2, 1.0, 0.5                                         # HOLD: 1.0 s after a number word is 0.5 s more than the 0.5 s


def arm(ms, utterance_end):
    url = Nova.url.replace('endpointing=500', f'endpointing={ms}').replace('utterance_end_ms=1000', f'utterance_end_ms={utterance_end}')
    return type(f'Nova{ms}', (Nova,), dict(url=url + '&vad_events=true', slots=8))


LIVE = {'nova_500': arm(500, 1000), 'nova_575': arm(575, 1000), 'nova_1000': arm(1000, 1500)}
client.ARMS.update(LIVE)


def turns():
    """Joined turns whose reference has a long number: (name, call, segments)"""
    calls, out = collections.defaultdict(list), []
    for r in score.load()[0]:
        calls[r['call_id']].append(r)
    for call, rows in calls.items():
        rows.sort(key=lambda r: r['start'])
        groups = [[rows[0]]]
        for a, b in zip(rows, rows[1:]):
            groups[-1].append(b) if b['start'] - a['end'] < wait.JOIN else groups.append([b])
        out += [(g[0]['segment_id'], call, g) for g in groups if numbers(' '.join(r['text'] for r in g))]
    return out


def join_audio(T):
    (HERE / 'wav').mkdir(parents=True, exist_ok=True)
    seconds = 0
    for name, _, g in T:
        pcm, at = b'', g[0]['start']
        for r in g:
            pcm += b'\0\0' * max(0, round((r['start'] - at) * RATE))      # the time between two segments, as digital silence
            with wave.open(str(DATA / 'hf/data/test' / r['file_name'])) as w:
                pcm += w.readframes(w.getnframes())
            at = r['end']
        with wave.open(str(HERE / 'wav' / f'{name}.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm)
        seconds += len(pcm) / 2 / RATE
    return seconds


async def send(T, urls={}, speed=1.0):
    rows, good = [dict(segment_id=name, file_name=f'{name}.wav') for name, _, _ in T], True
    for k in range(1, ROUNDS + 1):
        good &= all(await asyncio.gather(*(client.run_arm(a, rows, HERE / f'{a}_{k}.jsonl', urls, speed, HERE / 'wav') for a in LIVE)))
    if not good:
        sys.exit('Some turns failed. Run the same command again to send only those.')


def words(text):
    return [w for w in (x.strip('.,;:!?').replace('I', 'ı').replace('İ', 'i').lower() for x in text.split()) if w]


def ends(messages, hold):
    """(time, words so far) of every end. With `hold`, an end after a number word is dropped when speech goes on within `hold`."""
    turn, seen, out = client.Turn(), 0, []
    for k, (t, m) in enumerate(messages):
        Nova.read(turn, m, t)
        if len(turn.ends) == seen:
            continue
        seen, now = len(turn.ends), words(turn.whole())
        later = (x for u, x in messages[k + 1:] if u <= t + hold)
        if hold and on_number(now) and any(x.get('type') == 'SpeechStarted' or (x.get('type') == 'Results' and x['channel']['alternatives'][0]['transcript'].strip())
                                           for x in later):
            continue
        out.append((t, now))
    return out, words(turn.whole())


def broken(messages, hold=0):
    E, whole = ends(messages, hold)
    full = numbers(' '.join(whole))
    return any(len(now) < len(whole) and numbers(' '.join(now)) + numbers(' '.join(whole[len(now):])) != full for _, now in E)


def report(T):
    call = {name: c for name, c, _ in T}
    names, inv = np.unique(list(call.values()), return_inverse=True)
    pick = np.random.default_rng(0).integers(0, len(names), size=(2000, len(names)))
    got = collections.defaultdict(list)
    for k in range(1, ROUNDS + 1):
        for a in LIVE:
            raw = {r['segment_id']: r['messages'] for r in map(json.loads, open(HERE / f'{a}_{k}.jsonl', encoding='utf-8'))}
            assert set(raw) == set(call), f'{a}, round {k}: {len(set(call) - set(raw))} turns not sent yet'
            got[a].append([broken(raw[n]) for n in call])
            if a == 'nova_500':
                got['rule'].append([broken(raw[n], HOLD) for n in call])
    print(f'{len(call)} turns, {ROUNDS} rounds. Turns with a split number:')
    for a, label in (('nova_500', '0.5 s for everyone'), ('nova_575', '0.575 s for everyone'), ('nova_1000', '1.0 s for everyone'), ('rule', '0.5 s, 1.0 s after a number word')):
        print(f'    {label:34}', ' and '.join(str(sum(x)) for x in got[a]))
    d = np.bincount(inv, weights=np.sum(got['rule'], 0).astype(float) - np.sum(got['nova_575'], 0), minlength=len(names))
    lo, hi = np.percentile(d[pick].sum(1), [2.5, 97.5])
    a, b = int(np.sum(got['rule'])), int(np.sum(got['nova_575']))
    print(f'    rule against 0.575 s, both rounds: {a} and {b}, difference {a - b} [{lo:.0f} to {hi:.0f}]  {wait.verdict(a, b, hi)}')


if __name__ == '__main__':
    what, T = sys.argv[1] if len(sys.argv) == 2 else '', turns()
    if what == 'send':
        if not os.environ.get('DEEPGRAM_API_KEY'):
            sys.exit('Not set: DEEPGRAM_API_KEY')
        print(f'{len(T)} turns, {join_audio(T) / 60:.1f} minutes, {len(LIVE)} arms, {ROUNDS} rounds', flush=True)
        asyncio.run(send(T))
    elif what == 'score':
        report(T)
    else:
        sys.exit('wait_live.py send | score')
