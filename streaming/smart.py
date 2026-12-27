# The number rule against Smart Turn, on the stored nova words. Rules: SMART.md.
#   pip install "pipecat-ai[local-smart-turn-v3,silero]==1.18.0"
#   python -X utf8 streaming/smart.py
import collections, functools, json, sys, wave
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import wait
from client import DATA, RATE
from wait import numbers, on_number, score

STOP, TAIL, V, BASE = 0.2, 5.0, 1.0, 0.5
FRAME = 256                                                           # Silero at 8 kHz: 32 ms
PRE, LONGEST = 0.5 + 0.2, 8.0                                         # Pipecat: 0.5 s before the speech, and the 0.2 s that the VAD needs to notice it


def turns():
    """(name, call, segments, words as (word, start)) of every joined turn, in seconds from its start"""
    heard, calls = {}, collections.defaultdict(list)
    for r in map(json.loads, open(DATA / 'streaming/full/nova.jsonl', encoding='utf-8')):
        heard[r['segment_id']] = [(w['word'], w['start']) for _, m in r['messages'] if m.get('type') == 'Results' and m['is_final']
                                  for w in m['channel']['alternatives'][0]['words']]
    for r in score.load()[0]:
        calls[r['call_id']].append(r)
    out = []
    for call, rows in calls.items():
        rows.sort(key=lambda r: r['start'])
        groups = [[rows[0]]]
        for a, b in zip(rows, rows[1:]):
            groups[-1].append(b) if b['start'] - a['end'] < wait.JOIN else groups.append([b])
        for g in groups:
            words = [(w, r['start'] - g[0]['start'] + s) for r in g for w, s in heard[r['segment_id']]]
            out.append((g[0]['segment_id'], call, [(r['file_name'], r['start'] - g[0]['start']) for r in g], words,
                        bool(numbers(' '.join(r['text'] for r in g)))))
    return out


def audio(segments, noise):
    """int16, with silence (or quiet noise) between the segments and after them"""
    parts, at = [], 0
    rng = np.random.default_rng(0)
    quiet = lambda n: np.round(rng.normal(0, noise, n)).astype(np.int16) if noise else np.zeros(n, np.int16)
    for name, start in segments:
        gap = max(0, round(start * RATE) - at)
        with wave.open(str(DATA / 'hf/data/test' / name)) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        parts += [quiet(gap), x]
        at += gap + len(x)
    return np.concatenate(parts + [quiet(int(TAIL * RATE))])


@functools.lru_cache(1)
def models():
    from loguru import logger
    logger.remove()
    from pipecat.audio.turn.smart_turn.local_smart_turn_v3 import LocalSmartTurnAnalyzerV3
    smart = LocalSmartTurnAnalyzerV3()
    smart.set_sample_rate(RATE)
    return smart


def speech(x):
    """[(heard, over)] by Pipecat's VAD: the moments it says that speech has started and stopped"""
    from pipecat.audio.vad.silero import SileroVADAnalyzer
    from pipecat.audio.vad.vad_analyzer import VADState
    vad = SileroVADAnalyzer(sample_rate=RATE)
    vad.set_sample_rate(RATE)
    out, on = [], False
    for k in range(0, len(x) - FRAME + 1, FRAME):
        s, t = vad._run_analyzer(x[k:k + FRAME].tobytes()), (k + FRAME) / RATE
        if not on and s == VADState.SPEAKING:
            out.append([t, None]); on = True
        elif on and s == VADState.QUIET:
            out[-1][1] = t; on = False
    vad._executor.shutdown(wait=False)
    return [tuple(p) for p in out if p[1] is not None]


def judge(x, heard, over, before=0.0, shift=0):
    """Smart Turn's answer for the turn that began at `heard`, asked at `over`. `before`: where the turn before it ended.
    The audio starts at a whole frame, as in Pipecat, or `shift` samples later."""
    a = max(0, int(np.ceil(round((heard - PRE) * RATE / FRAME, 6))) - 1) * FRAME
    a = max(a, round(before * RATE), round((over - LONGEST) * RATE)) + shift
    return models()._predict_endpoint(x[a:round(over * RATE)].astype(np.float32) / 32768)['prediction'] == 1


def ends(parts, after):
    """Moments at which the turn ends. after(first, over) is the silence that ends it, counted from the last speech."""
    out, first = [], None
    for k, (heard, over) in enumerate(parts):
        first = heard if first is None else first
        t = over - STOP + after(first, over)
        if k + 1 == len(parts) or t <= parts[k + 1][0]:
            out.append(t); first = None
    return out


def run(turn, noise, shift=0):
    """Everything the report needs from the audio: the speech, and Smart Turn's answer to every question that can come up"""
    x = audio(turn[2], noise)
    parts, said = speech(x), {}
    for i, (heard, _) in enumerate(parts):
        for j in range(i, len(parts)):
            over = parts[j][1]
            said[heard, over] = judge(x, heard, over, parts[i - 1][1] if i else 0.0, shift)
            if said[heard, over] and j + 1 < len(parts) and parts[j + 1][0] - over + STOP >= V:
                break                                                 # the turn is over, also when the rule holds it for 1.0 s
    return parts, said


def methods(words, said, stop):
    last = lambda over: on_number([w for w, s in words if s < over - 0.1])
    fixed = lambda w: lambda first, over: w
    smart = lambda s: lambda first, over: STOP if said[first, over] else STOP + s
    return {'0.5 s for everyone': fixed(BASE), 'rule': lambda first, over: V if last(over) else BASE,
            'fixed': fixed(stop['fixed']), 'smart': smart(stop['smart']), 'smart 3 s': smart(3.0), 'smart 1.2 s': smart(1.2),
            'smart and rule': lambda first, over: max(smart(stop['smart'])(first, over), V if last(over) else 0)}


def count(words, long, E, parts):
    """(split number, ended before the last word, wait at the end)"""
    w = [x for x, _ in words]
    cut = [k for k in (sum(s < t - 0.1 for _, s in words) for t in E) if 0 < k < len(w)]
    return bool(long and any(wait.splits(w, k) for k in cut)), bool(cut), E[-1] - (parts[-1][1] - STOP)


def verdict(rule, smart, lo, hi):
    return 'THE RULE IS BETTER' if 2 * rule <= smart and hi < 0 else 'SMART TURN IS BETTER' if 2 * smart <= rule and lo > 0 else 'NO DIFFERENCE SHOWN'


def report(T, got):
    empty = sum(not p for p, _ in got)
    keep = [(t, p, s) for t, (p, s) in zip(T, got) if p]
    L = np.array([t[4] for t, _, _ in keep])
    print(f'{len(T)} turns, {empty} in which the VAD hears nothing (left out), {L.sum()} with a long number, {np.mean([len(p) for _, p, _ in keep]):.1f} pieces of speech in a turn')

    def table(stop):
        rows = collections.defaultdict(list)
        for (_, _, _, words, long), p, said in keep:
            for name, after in methods(words, said, stop).items():
                rows[name].append(count(words, long, ends(p, after), p))
        return {k: np.array(v, float) for k, v in rows.items()}
    rule = table(dict(fixed=1, smart=1))['rule'][:, 2].mean()
    lo, hi = 0.0, 4.5                                                 # stop_secs that gives Smart Turn the same average wait
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if table(dict(fixed=1, smart=mid))['smart'][:, 2].mean() < rule else (lo, mid)
    stop = dict(fixed=rule, smart=lo)
    R = table(stop)
    label = {'rule': '0.5 s, 1.0 s after a number word', 'fixed': f'{rule:.3f} s for everyone', 'smart': f'Smart Turn, stop_secs {lo:.2f}', 'smart 3 s': 'Smart Turn, stop_secs 3 (Pipecat)',
             'smart 1.2 s': 'Smart Turn, stop_secs 1.2 (demo)', 'smart and rule': f'Smart Turn {lo:.2f} and the rule'}
    print(f'{"":36} split numbers   ended early, all   wait: average  median  90%')
    for k, v in R.items():
        print(f'    {label.get(k, k):32} {int(v[:, 0].sum()):4} of {L.sum()}   {int(v[:, 1].sum()):6} of {len(v)}     {v[:, 2].mean():8.3f} {np.median(v[:, 2]):7.2f} {np.percentile(v[:, 2], 90):6.2f}')
    done = [said[p[-1][0], p[-1][1]] for _, p, said in keep]
    print(f'Smart Turn on the last piece of speech alone, where the turn is over: complete in {np.mean(done):.0%}')
    names, inv = np.unique([t[1] for t, _, _ in keep], return_inverse=True)
    pick = np.random.default_rng(0).integers(0, len(names), size=(2000, len(names)))
    for c, what in ((0, 'split numbers'), (1, 'ended early')):
        d = np.bincount(inv, weights=R['rule'][:, c] - R['smart'][:, c], minlength=len(names))
        a, b = (int(R[k][:, c].sum()) for k in ('rule', 'smart'))
        x, y = np.percentile(d[pick].sum(1), [2.5, 97.5])
        print(f'    {what}: rule {a}, Smart Turn {b}, difference {a - b} [{x:.0f} to {y:.0f}]' + (f'  {verdict(a, b, x, y)}' if c == 0 else ''))
    return R, keep


def main():
    T = turns()
    with ProcessPoolExecutor(10) as pool:
        for noise, shift, label in ((0, 0, 'Digital silence between and after the segments'), (8, 0, 'Check: quiet noise there (-72 dBFS)'),
                                    (0, 80, 'Check: the audio for Smart Turn starts 10 ms later'), (0, 160, 'Check: 20 ms later')):
            print(f'\n{label}')
            report(T, list(pool.map(run, T, [noise] * len(T), [shift] * len(T), chunksize=8)))
            sys.stdout.flush()


if __name__ == '__main__':
    main()
