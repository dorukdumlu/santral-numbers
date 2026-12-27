# Waiting longer after a number word

Written on 27 December 2026, before any waiting rule was compared. In the live run nova ended the turn before the long
number was complete in 15 of 162 turns, with a silence of 500 ms ([PROTOCOL.md](PROTOCOL.md)). Waiting longer for
everyone slows every answer. **The rule tested here: wait 0.5 s, but V seconds when the last word heard is a number word.**
("bir" counts only after another number word, because it is also the article.)

## What I had seen

The 15 turns that were cut. About ten of them stopped on a number word, which is where the rule comes from. So the size
of the effect on these turns is not news. What is tested is the price, and V on calls it was not chosen on.

## Turns

The segments of the dataset are not whole turns: 418 of 1,655 neighbours in a call are less than 1 s apart, and some
numbers run over the split ("Yedi yüz yirmi | dört yüz elli bir"). No agent can answer in that time. Neighbours less than
1 s apart are joined here.

## Simulation, no new requests

Words and their times come from the final messages of the stored nova run. A gap is the time from the end of a word to the
start of the next. The silence that ends a turn is not the same thing as this gap: nova's live ends at 500 ms are as many
as the gaps of 0.8 s or more. So **a wait of W ends the turn at a gap of W + 0.3 s**. This was set on the live ends and
not on the rule.

- **Split number:** the turn ends at a gap inside a long number (5 or more digits). Measured on nova's text: the long
  numbers before and after the gap are not the long numbers of the whole. Counted in turns whose reference has a long number.
- **Price:** the wait at the true end of the turn, averaged over all turns, with or without a number.

## Test

Calls are put in two halves by the hash of their name. On one half V is chosen from 0.75, 1.0, 1.25, 1.5 and 2.0: the
fewest split numbers with an average wait of at most 0.6 s, on a tie the smaller V. It is then counted on the other half.
Both ways, so every turn is counted once with a V that was not chosen on it.

It is compared with **one fixed wait for everyone that has the same average wait** on the same half.

- **Works:** at most half the split numbers of that fixed wait, and the 95% interval of the difference (bootstrap over
  calls) is under zero.
- **Does not work:** as many or more.
- **In between:** anything else.

Also reported: the fixed waits from 0.3 to 2.0 s, how many turns get the long wait, and the splits at 0.5 s against the live run.

## Limits known in advance

- The agent that made the recordings ended turns too. A pause longer than it waited is not inside a turn here, so all
  long waits look better than they are.
- Ten speakers in both halves. The numbers are read from a role card, not from memory.
- The simulation knows the final words. Live, the last word may arrive late. A live run has to confirm this.

## Results of the simulation

Full output: [wait.txt](wait.txt). 1,341 turns after joining, 165 with a long number.

| | Split numbers, of 165 | Average wait |
|---|---|---|
| 0.5 s for everyone | 7 | 0.50 s |
| 1.0 s for everyone | 1 | 1.00 s |
| 0.5 s, 1.0 s after a number word | 1 | 0.575 s |
| 0.575 s for everyone | 6 | 0.575 s |

**Works, by the rule above:** V = 1.0 s on both halves, 1 split against 6, difference -5 [-10 to -1].

**But the simulation misses about half of the splits.** On turns that are not joined it finds 4 at 0.5 s, and the live run
had 9 in the same 162 turns. Nova stretches the end of a word over the pause after it, so the gaps come out too short. All
9 live splits came after a number word, which is what the rule needs, but how many of them 1.0 s saves is open. The
simulation is not enough to recommend the rule.

## Live

Written before any request of this run.

The 165 joined turns with a long number, 16 minutes, are sent to nova three times: with a silence of 0.5, 0.575 and
1.0 s. The time between two joined segments is sent as digital silence. `utterance_end_ms` is 1000, and 1500 in the last
arm. Everything is done twice, because streams differ from run to run. At most 24 streams at once, so that my uplink
keeps up.

**The rule is applied to the 0.5 s stream, the way an agent would do it:** when a turn ends on a number word, hold the
answer for another 0.5 s. If nova reports speech (`SpeechStarted`) or new words in that time, the turn goes on.

The test is the one above: split numbers with the rule against 0.575 s for everyone, both rounds together, with the same
words for the result. V stays at 1.0 s. The average wait is not measured again, it depends only on how turns end.

## Results of the live run

Run on 27 December 2026, 165 turns in each of six streams, none missing. Full output: [wait_live.txt](wait_live.txt).

| Silence that ends the turn | Split numbers, of 165 | Average wait |
|---|---|---|
| 0.5 s for everyone | 11 and 11 | 0.50 s |
| 0.575 s for everyone | 10 and 10 | 0.575 s |
| 1.0 s for everyone | 0 and 0 | 1.00 s |
| **0.5 s, 1.0 s after a number word** | **2 and 2** | 0.575 s |

**Works, by the rule above:** 4 splits against 20 over both rounds, difference -16 [-30 to -4].

- What the rule misses: a caller who goes on later than the hold, and new speech that nova reports too late. The second is why
  it is behind 1.0 s for everyone, which looks only at the silence itself.
- The two rounds are the same 11 turns, so they show that the result repeats, not that there are 22 cases.
- In the second round my uplink was slower (median lag 1.7 s against 0.4 s). The counts are the same.
- The average wait is the simulated one, from how the 1,341 turns end. It was not timed live.
- After the end of a turn this run sends digital silence. On a real line noise can set off `SpeechStarted` during the
  hold, and the agent would then wait for words that do not come. An agent needs a time limit there. Not tested.
- The limits above still hold: short recordings of role play, ten speakers, and pauses that the recording agent may have cut.
