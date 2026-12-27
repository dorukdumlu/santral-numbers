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

## Results

Full output: [smart.txt](smart.txt). In 49 of the 1,341 turns the VAD hears nothing, none of them with a long number. They are left out.

| | Split numbers, of 165 | Ended before the last word, of 1,292 | Average wait | Median wait |
|---|---|---|---|---|
| 0.5 s for everyone | 34 | 477 | 0.50 s | 0.50 s |
| 0.577 s for everyone | 29 | 441 | 0.58 s | 0.58 s |
| **0.5 s, 1.0 s after a number word** | **16** | 453 | 0.58 s | 0.50 s |
| Smart Turn, `stop_secs` 4.5 | 33 | 501 | 0.56 s | 0.20 s |
| Smart Turn, 3 s (Pipecat) | 33 | 502 | 0.44 s | 0.20 s |
| Smart Turn, 1.2 s (my demo) | 34 | 507 | 0.30 s | 0.20 s |
| **Smart Turn 4.5 and the rule** | **9** | 468 | 0.69 s | 0.20 s |

**The rule is better, by the test above:** 16 splits against 33, difference -17 [-27 to -8]. The three repeats give 32, 33 and 34 for
Smart Turn and the same verdict.

- Smart Turn's splits come from "complete" said too early. A longer `stop_secs` does not help: 34, 33 and 33.
- It is not better over all turns either (501 ended early against 453). But its median wait is 0.2 s and not 0.5 s. It is a fast method, not a bad one.
- 4.5 s was the highest value the search allowed, so its average wait is 0.015 s under the one of the rule.

## After the result

For reading only, chosen after the table above. Full output: [smart_more.txt](smart_more.txt).

| | Split numbers | Average wait |
|---|---|---|
| Smart Turn, 1.2 s | 34 | 0.30 s |
| Smart Turn, 1.2 s, and the rule | 10 | 0.41 s |

**Do not compare these counts with the live run of WAIT.md.** 0.5 s for everyone splits 34 numbers here and 11 there. 10 of the 11 are
among the 34. Pipecat's VAD notices only after 0.2 s that speech goes on. Without that delay it is 23 (the rule 6, Smart Turn 1.2 31, both 4). The rest
is not explained: nova has its own way to measure silence. The order of the methods is the same with and without the delay.

**Asked at every pause.** [pauses.txt](pauses.txt) counts Smart Turn's answers alone. 41 of the 165 numbers have a pause inside
them that the VAD hears. In 33 of these 41 Smart Turn says "complete" at one of the pauses, and at the real end of the turn in 155 of 165.
