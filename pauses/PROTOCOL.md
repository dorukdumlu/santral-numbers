# Does the caller's pause say which number it is? Protocol, written before measuring

"Yedi yüz yirmi dört yüz elli üç" is 720 453 or 724 153 ([PROTOCOL.md](../PROTOCOL.md), correction of 23 December 2026).
The words are the same. The question is whether the time between the words tells the two apart, well enough to use.

## What I had seen

The 14 turns whose words fit two numbers. With the rule below the pause gave the right reading in 12 of them. The two
misses were a tie (0.12 s and 0.12 s) and a price, "bir iki yüz, üç yüz". 14 is too few, and I had looked at them, so
they do not count as the test here.

## The test

Most number words in this set can be grouped in only one way. In "beş yüz yirmi yedi dokuz yüz on dört" a new group has
to start at "dokuz". These places give the same task with a known answer.

- Take three neighbouring number words a, b, c from a transcript where exactly one of the two joints, a-b or b-c, is a
  group boundary by grammar. Leave out every triple that touches a place where the words fit two numbers, and every
  triple with a comma or full stop at one joint, because the transcriber may have put it there for the pause. Those with
  punctuation are counted separately.
- Word times come from zipformer-asr-turkish-v1 on this machine. A triple counts only if the recognizer wrote the same
  three words there. Time between two words is the time of the first token of the second minus the last token of the first.
- **Rule: the longer of the two times is the boundary.** Nothing is tuned. A tie counts as wrong.

Reported: the share the rule gets right, with a 95% interval from a bootstrap over calls (2,000 draws, seed 0); the same
for triples that end in "yüz" or have "yüz" in the middle, the shape of the real problem; and right against covered when
the rule stays silent for differences under 0.08 s and under 0.16 s.

A baseline that needs no sound: always the first joint, or always the second, whichever is better.

## What would count

- **Usable:** right in 90% or more with the lower end of the interval at 85% or more, and better than the baseline.
- **A hint only:** better than the baseline, but below that. Then a parser should ask, not decide.
- **No signal:** not better than the baseline.

Limits known in advance: recorded role-play calls with ten speakers; one recognizer's token times, which are not measured
silences; a live system would use the word times of its own recognizer.

## Results

Full output: [out/pauses.txt](../out/pauses.txt).

| | Right | 95% interval | Without sound |
|---|---|---|---|
| All 308 triples, no punctuation | 243, 78.9% | 73.8-83.7% | 51.0% |
| Difference of 0.08 s or more, 220 of them | 207, 94.1% | 90.3-97.3% | |
| Difference of 0.16 s or more, 108 of them | 106, 98.1% | | |

**A hint only**, by the rule above: better than no sound, but under 90%. Most misses are ties and differences of 0.04 s,
one step of the recognizer's clock.

The triples with "yüz" have their boundary first in every case, so 89.2% there says little. A triple with the boundary
second and "yüz" last is exactly the case whose words fit two numbers.

In the 20 turns whose words fit two numbers there are 21 such places. The difference is 0.08 s or more in 18, and the
pause is right in 17 of them. The miss is "beş yüz üç yüz yetmiş iki", 503 172, with 0.28 s and 0.20 s. I had seen most of
these times before, so this is an example, not a test. (Until 24 December 2026 this said 12 of 12 in 14 turns; the list
of turns was incomplete, see [PROTOCOL.md](../PROTOCOL.md).) The interval for
0.08 s and this last part were added after the first run of the script.
