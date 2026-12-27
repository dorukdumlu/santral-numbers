# Flux on clean Turkish

Written on 27 December 2026, before any of this audio was sent.

On the phone calls Flux had 44% word error rate and Nova 12% ([PROTOCOL.md](PROTOCOL.md)). That can be Flux's Turkish, or
these phone recordings: 8 kHz, a codec, people who talk freely. This run separates the two as far as clean read speech can.

**Audio.** The Turkish dev set of [FLEURS](https://huggingface.co/datasets/google/fleurs) (Google, CC-BY 4.0): 338 clips,
145 sentences, 67 minutes, 16 kHz, people reading Wikipedia sentences. All clips are used.

**Arms.** `nova16` and `flux16` get the audio as it is. `nova` and `flux` get the same clips brought down to 8 kHz. Models
and settings are those of the phone run, with the Turkish hint for Flux.

**Measure.** Word error rate on all final text, with the normalizer of the phone run. Intervals: bootstrap over sentences,
since most are read by more than one person.

**Main question: `flux16` against `nova16`.** On the phone calls the difference was 32 points.

- 15 points or more: Flux is weak on clean Turkish too.
- 5 points or less: the phone recordings are the problem.
- In between: both.

**Second question: bandwidth.** If a model has at least 5 points more errors at 8 kHz than at 16 kHz, the 8 kHz matters for it.

Also reported, without a rule: in how many clips Flux names a language other than Turkish. The sentences have foreign names.

**What this cannot show.** Clean 8 kHz audio is not a phone call: codec, noise and free speech stay untested one by one.
FLEURS is public, so either model may have been trained on it, and low error rates here are not a forecast for real calls.
Nothing here says anything about other languages.
