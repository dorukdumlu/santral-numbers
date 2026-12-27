# The number rule against Smart Turn

Written on 27 December 2026, before Smart Turn was run on these recordings. [WAIT.md](WAIT.md) found that waiting 1.0 s
instead of 0.5 s after a number word keeps long numbers whole. The rule itself is not new: Vapi has the same setting
(`onNumberSeconds`, 0.5 s by default). The question a reader will ask: **why not use a model that listens for the end of
the turn?** Smart Turn v3.2 is open, runs on a CPU, and is what Pipecat uses.

## How Pipecat uses it

After 0.2 s of silence (Silero VAD) the model hears the last 8 s and says "complete" or "not complete". Complete: the turn
ends. Not complete: the turn ends after `stop_secs` more of silence, 3 s by default. Pipecat 1.18.0, its own classes and
default settings, at 8 kHz. Live it also waits for the words. That is left out, in favour of Smart Turn.

## What is compared

All 1,341 joined turns of WAIT.md, no requests. **Every method gets the same silence, from the same VAD**, so the only
difference is how it decides:

1. 0.5 s for everyone
2. the number rule: 0.5 s, 1.0 s after a number word
3. a fixed wait for everyone with the average wait of the rule
4. Smart Turn, with `stop_secs` set so that its average wait is the one of the rule. It is set from the waits alone, not from the split numbers
5. Smart Turn with 3 s (Pipecat's default) and with 1.2 s (my demo)
6. Smart Turn and the rule together: after a number word "complete" counts only after 1.0 s of silence

The words are nova's, from the stored run. A word is before an end if it starts more than 0.1 s before that moment.
**Wait:** from the last speech the VAD hears in the turn to the end of the turn.

## Test

Split numbers in the turns with a long number, 2 against 4, at the same average wait.

- **The rule is better:** at most half the splits of Smart Turn, and the 95% interval of the difference (bootstrap over calls) is under zero.
- **Smart Turn is better:** the same the other way round.
- **No difference shown:** anything else. There were 11 splits in the live run, so this is a likely result.

Also reported: turns ended before their last word, over **all** turns. A number is not the only thing a caller pauses in, and
this is what Smart Turn is made for. If it is much better there, that goes into the conclusion whatever the test says.

## Limits known in advance

- The limits of WAIT.md: ten speakers, role play, pauses that the recording agent may have cut.
- The time between two joined segments and after the last one is digital silence. The model hears 0.2 s of it. As a check
  everything is repeated with quiet noise there.
- **Smart Turn is not steady where it is unsure.** Found while testing the code, before any result: on 80 questions its answer
  changed in 7 when the audio began up to 32 ms earlier or later. So everything is repeated with the audio starting 10 and
  20 ms later. A result that does not survive this is not a result.
