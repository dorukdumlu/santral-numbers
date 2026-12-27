# When the agent knows how long the number is

Written on 27 December 2026, before this rule was tried on the live streams. The rule of [WAIT.md](WAIT.md) waits 1.0 s after
every number word, also when the number is complete. An agent that asks for a six-digit order number knows more than that.

## What I had seen

A rough count on the turns of [SMART.md](SMART.md), with Pipecat's VAD and the true length: 7 split numbers against 16, and
0.34 s of wait after a number against 0.89 s. That is where the idea comes from, so it is not a result. **The recordings are
the same ones, for the third time.** There are no unused ones. What is new here is the stream: nova's own ends, with its delays.

## Rule

At an end of nova after 0.5 s of silence, D is the number of digits in the last number heard, and S the lengths the agent expects:

| Last word | Digits so far | Silence that ends the turn |
|---|---|---|
| not a number word | | 0.5 s |
| number word | the longest length in S | 0.5 s |
| number word | another length in S, or more than the longest | 1.0 s |
| number word | anything else: the number is not complete | 2.0 s |

As in WAIT.md, the end is dropped if nova reports speech or new words in that time. If the agent does not expect a number, the
rule of WAIT.md stays. So only turns with a long number are looked at.

## What the agent knows

1. **the length:** the lengths of the long numbers in the reference of the turn. For an agent that asked for one thing
2. **the possible lengths:** all lengths that occur at least 3 times in the scenario, for example 6 or 9 digits for an order
3. **a wrong length:** the true one plus 1. The worst case, a mistake in the configuration

## Test

The two stored rounds of 165 turns with 0.5 s of silence. No requests. The rule with case 1 against the rule of WAIT.md, both rounds together.

- **Works:** no more split numbers, and a shorter average wait at the end of the turn, with the 95% interval of the difference (bootstrap over calls) under zero.
- **Does not work:** anything else.

The rule of WAIT.md split 4 numbers in the two rounds. **So this can show a shorter wait, but hardly fewer splits.** Cases 2 and 3 are
reported and not tested. The wait follows from the last words of nova: a number that nova heard with a digit too few costs 2.0 s.

## Results

Full output: [length.txt](length.txt). 165 turns with a long number, each in two rounds.

| | Split numbers | Average wait at the end of these turns |
|---|---|---|
| 0.5 s for everyone | 11 and 11 | 0.50 s |
| 1.0 s after a number word | 2 and 2 | 0.89 s |
| **knows the length** | **0 and 1** | **0.58 s** |
| knows the possible lengths | 0 and 1 | 0.73 s |
| expects one digit too many | 0 and 1 | 1.65 s |

**Works, by the test above:** 1 split against 4, and 0.31 s less wait [0.24 to 0.36].

- What is shown is the shorter wait. 1 against 4 is too few to say that it splits less than the rule of WAIT.md.
- The one split left is a turn in which nova reported the new speech 2.2 s late, in the round with the slow uplink.
- A wrong length does not break numbers, but it costs 1.65 s. This belongs next to the question the agent asks, not in one setting for all.
- 5% of the turns wait the full 2.0 s: nova missed a digit, or the caller corrected themselves or said the number in parts. An agent knows
  at that moment that the number is not complete, and can ask for it.
- The wait follows from the rule and nova's words. It was not timed live. The recordings are the same as in WAIT.md and SMART.md, so this
  has not been shown on new callers.
