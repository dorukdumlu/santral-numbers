# Do long numbers survive streaming? Protocol, written before any request

In the first study Soniox and Deepgram got each recorded turn as a file. Where both wrote the same long number, it was
right in 126 of 128 turns ([PROTOCOL.md](../PROTOCOL.md)). A live agent does not have the whole turn. It has to decide when
the caller is done, and callers pause inside long numbers.

What I had seen when I wrote this: everything in this repository, and the providers' documentation. No streaming output
for any of these turns.

## Data

ThinkVoice-Santral, revision `ea51908e`: 1,759 caller turns, 147 minutes, 8 kHz mono. The references, the number reader
and the 162 turns with a long number are those of `scripts/score.py` at `8c79b18`. All 1,759 turns are sent: the ones
without a long number show how often a system writes one that nobody said.

## Systems

| Arm | Model | End of turn |
|---|---|---|
| soniox | `stt-rt-v6`, `language_hints` tr, strict | its endpoint detection, default settings |
| nova | `nova-3`, `language=tr`, punctuation on, numerals and smart format off | `endpointing=500`, `utterance_end_ms=1000` |
| flux | `flux-general-multi-v1.5`, `language_hint=tr` | its end-of-turn detection, default settings |

No key terms and no context, as in the authors' file runs. Nova-3 is the model of the file result. Flux is the one
Deepgram recommends for voice agents. For Nova the end is a silence that I choose: 500 ms is the value in Deepgram's
own explanation, and its cut rate says as much about that choice as about the model. Nova's end is the first
`speech_final`, or an `UtteranceEnd` when text came without one, which is the rule in Deepgram's documentation.

Each turn has its own connection. Audio goes out in chunks of 80 ms at the speed of speech, then digital silence: at least
2 seconds, until the system has ended the turn, 7 seconds at most. If no text has come after 3 seconds of silence, I stop.
Every message is stored with its arrival time.

A connection that fails is tried again, three times in all. A turn that still has no result counts as no output. The
number of retries is reported.

## Two transcripts per turn

- **whole:** all final text of the turn, joined.
- **first:** the text up to the first end of turn. An agent that answers right away acts on this one. If a system never
  ends the turn, this is the whole text, and the turn is counted as "no end".

## Questions

1. **Pair rule.** In how many turns do Soniox and Deepgram write the same long numbers, and in how many of those are they
   right? For soniox with nova (primary) and soniox with flux, on both transcripts.
2. **Cuts.** Among the 162 turns, those where the system's long numbers in "first" are not the ones in its own "whole".
   Split in two: some digits of the turn were there already, or none were.
3. **Loss against the file.** For soniox and nova, "whole" against the published file output, turn by turn: right only in
   the file, right only in streaming.
4. **Waiting time.** From the last speech chunk sent to the last end of turn, per system. For the pair: how much later the
   slower one is than soniox alone, and than nova alone. Median and 90th percentile, over the turns where they agree.

A turn is right when all its long numbers are right and it has no other long number, as in `scripts/agreement.py`.

## What counts, fixed now

For soniox with nova, whole transcripts:

- **Holds:** 96% or more of the agreed turns are right, and there are 113 agreed turns (70% of 162) or more.
- **Breaks:** under 93% are right, or there are fewer than 97 agreed turns (60%).
- Anything else is reported as the counts.

**Cutting is a problem** for a system when question 2 gives 10% or more of the 162 turns, 17 or more.

95% intervals: bootstrap over calls, 2,000 draws, seed 0. The results are published whatever they say. If the rule breaks,
the post about it gets a correction at the top.

## Known limits

- About 130 agreed turns. This finds a large drop, not one from 98% to 96%.
- The authors cut the turns, so a file starts and ends close to the speech, and digital silence follows. A phone line has
  noise there, and ends of turn may come later or not at all.
- Recorded role-play calls, ten speakers. One day, one computer, one network. The times hold for this setup only.
- The file outputs are from 16 and 17 December 2026. A provider may have changed a model since.

## Change on 27 December 2026: Deepgram only

Written without seeing any output. The trial for Deepgram had started 30 seconds before this was committed.

I have no Soniox account to run with, so the first run is Deepgram only: nova and flux. What that means:

- **Question 1 is not answered.** Whether the rule for Soniox and Deepgram holds in streaming stays open, and no result
  of this run may be written as if it did. Its limits above stay as they are for a later run with Soniox.
- **Question 2, the cuts, is now the main one**, with the limit above: 17 or more of the 162 turns is a problem.
- **Question 3, for nova:** streaming costs accuracy if the file has at least 8 more turns right (5% of 162) than streaming,
  net. Flux is set against the same file output, but it is another model, so its difference is not a cost of streaming.
- **Question 4** is reported for each system alone.
- **Added: nova with flux as a pair**, on both transcripts, as counts without a verdict. Both come from one provider and
  may share errors, so this says nothing about two providers.

## Change on 27 December 2026, after the trial

The trial sent ten turns without a long number to nova and flux. I read those transcripts. No turn with a long number has
been sent.

- **Added arm, flux16:** the same Flux model with the audio converted to 16 kHz. Flux wrote much worse Turkish than Nova,
  one turn in Norwegian, although it confirmed the Turkish hint. Deepgram recommends 16 kHz for Flux, so 8 kHz may be
  unfair to it. The conversion adds no sound that was not there. Both arms are run in full and both are reported.
- **Opening a connection:** about a quarter of the connections to Deepgram hung for 15 seconds, also without a key and
  without audio. The client now gives up after 4 seconds and opens a new one, up to ten times. This happens before any
  audio is sent and does not count as one of the three tries. The times in question 4 start after the connection is open.

## Trial

Ten turns without a long number per arm, drawn with seed 0, to see that messages, ends and times are stored. They are sent
again in the full run. A change to the client after the trial is noted here.

## Results

Run on 27 December 2026, 1,759 turns per arm, none without a result. Full output: [results.txt](results.txt).

| | nova, file | nova | flux | flux16 |
|---|---|---|---|---|
| Turns with every long number right, of 162 | 142 | 137 | 61 | 59 |
| The same at the first end of turn | | 125 | | |
| Cuts, of 162 | | 15 [3.9-15.8%] | 12 | 13 |
| Word error rate, not planned | 10.77% | 11.81% | 44.09% | 45.81% |

- **Question 1** stays open. There was no Soniox run.
- **Cuts: under the limit of 17** for every system, but for nova only just, and the interval goes past 10%. In 13 of its 15
  cuts some digits were there already. This is with a silence of 500 ms, my choice.
- **Loss against the file, nova: under the limit of 8.** Six turns are right only in the file, one only in streaming. All
  seven are among the 41 challenging turns.
- **Flux is far behind Nova, at 8 and at 16 kHz.** It confirmed the Turkish hint in the trial, and still wrote words of
  other languages in 596 of 1,759 turns (671 at 16 kHz). Its cuts and its pair with nova say little, because it
  has few long numbers right to begin with. Why it does this, and whether it does so on clean speech, I did not test.
- **Waiting after the last speech chunk, median:** nova 0.80 s, flux 0.65 s, flux16 0.55 s.
  These include my own uplink, which fell behind at times. Over the streams that kept within 1 s: 0.80, 0.58 and 0.47 s.
- **The cuts are not made by the network.** 14 of nova's 15 fall on a real pause of 0.5 s or more in the recording, the
  other on one of 0.44 s ([network.txt](network.txt)).

**A fault in my reading, found after the first scoring.** The first scoring gave nova 132 turns and "costs accuracy". I
read the turns and found words counted twice: when an `UtteranceEnd` came, the client kept words that were not final yet,
and then added the final version too. The protocol says "whole" is final text only. An `UtteranceEnd` for words that a
`speech_final` had already closed also counted as an end. Both are fixed, with a test from a real turn. The stored messages
are the same, and `check.py` reads them with separate code and gets the same text in all 5,277 cases.
