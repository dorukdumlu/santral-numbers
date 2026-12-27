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
