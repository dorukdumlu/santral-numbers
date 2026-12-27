# Flux on clean Turkish

Written on 27 December 2026, before any of this audio was sent.

On the phone calls Flux had 44% word error rate and Nova 12% ([PROTOCOL.md](PROTOCOL.md)). That can be Flux's Turkish, or
these phone recordings: 8 kHz, a codec, people who talk freely. This run separates the two as far as clean read speech can.

**Audio.** The Turkish dev set of [FLEURS](https://huggingface.co/datasets/google/fleurs) (Google, CC-BY 4.0): 338 clips,
145 sentences, 67 minutes, 16 kHz, people reading Wikipedia sentences. All clips are used.

82 of the 338 clips are nearly silent files: 50 to 60 dB below full scale, the others 21 to 40. Their speech stands as
far above the background as in the others (37 dB), so they are clean, only too quiet. They are raised to 26 dB below
full scale from the original 32-bit audio, or less if the peaks would clip, the same for both models. The other 256 are
not changed. I saw this when I checked the files and decided it before any request.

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

## Results

Run on 27 December 2026, 338 clips per arm, none missing. Full output: [clean_results.txt](clean_results.txt).

| Word error rate | 16 kHz | 8 kHz | Phone calls, 8 kHz |
|---|---|---|---|
| Nova-3 | 4.2% [3.3-5.3] | 4.7% [3.7-6.0] | 11.8% |
| Flux | 9.9% [8.2-11.8] | 12.5% [10.9-14.3] | 44.1% |

- **Main question: both, by the rule.** Flux makes 5.7 points more errors than Nova on clean speech. The interval, 4.5 to
  7.0, goes under the limit of 5, so this is close to "the phone recordings are the problem". It is far from the 15 points
  that would make Flux weak on clean Turkish.
- **8 kHz alone does not explain it.** It costs Flux 2.6 points and Nova 0.5, both under the limit of 5.
- **Other languages:** Flux names one in 5 of 338 clips at 16 kHz and in 39 at 8 kHz. On the phone it was 596 of 1,759.
- **My uplink fell behind in this run too**, by up to 33 s, and eleven clips had to be sent again. The clips that fell
  more than 2 s behind do not have more errors than the others, in any arm ([network.txt](network.txt)).

**Looked at afterwards, not planned** ([why.txt](why.txt)). On the phone Flux gets worse the shorter the turn: 85% word
error rate on turns of one or two words, 32% on turns of more than 20. Nova goes from 19% to 12%. Clean clips are nearly
all longer than that, so the two sets are not alike in length. Even long phone turns stay far above the clean clips, so
length is not all of it. Which part is codec, noise or free speech, I did not separate.
