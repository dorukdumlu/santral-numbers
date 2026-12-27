# Do the numbers survive? Protocol, written before any system output was scored

Data: ThinkVoice-Santral (CC BY 4.0), revision `ea51908e`, 1,759 caller turns from 104 role-played phone calls, 10
speakers, 8 kHz. System outputs: `results/` of the authors' code repository (MIT), commit `710f922`. I run no
recognizer.

What I had seen when I wrote this: the paper's WER tables, the reference texts, and five Soniox outputs without a
number in them. No number in any system output.

## Unit

Both sides go through the authors' `normalize()`. It writes spoken and written numbers as single digits, drops
hesitations, and keeps a lone "bir", "altı", "yedi", "on", "yüz" or "bin" as a word, because each is also an
everyday word. A **number** is a maximal run of digit tokens in the normalized reference, joined: "beş yüz yirmi yedi
dokuz yüz on dört" is `527914`. A **long number** has five or more digits.

References: 676 numbers in 470 turns, 169 of them long.

## Right or wrong

A reference number is right when the output has the same digits, in order, with nothing missing, added or changed.
Numbers are matched in order within the turn. If one side splits a number with a word in between and the other does
not, the joined digits decide. A turn without an output counts as wrong. No partial credit.

## Questions

1. Share of numbers right per system: all, and long ones. 95% intervals from a bootstrap over calls (2,000 draws).
2. Is the order by WER the order by long numbers? I call a pair of systems flipped only if the call-bootstrap
   intervals of both differences exclude zero, in opposite directions.
3. When a long number is wrong, does it still have the right length? A length check catches the others.
4. When two systems give the same long numbers for a turn, how often are they right, and how many turns does that
   cover? All 28 pairs, reported as a range, plus the two systems with the lowest WER.

## What would support "WER hides number errors"

At least one flipped pair in question 2, or 20% or more of the long numbers wrong in the system with the lowest WER.
If neither holds, the finding is that WER was a good enough guide here, and I write that.

## Reference errors

If five or more of the eight systems give the same digits and the reference has others, the reference may be wrong.
I list those, and report question 1 with and without them. The reference is not edited.

Changes after this commit go into a "Changes" section with the reason.

## Changes

**After the first scoring run.** I read all 88 long numbers that at least one system had wrong, and compared the scorer
with a second reader that shares no code with it (`scripts/second_reader.py`). Some answers were marked wrong only
because the same number was spelled another way. `spell()` in `scripts/score.py` now handles these, for the reference
and the output alike:

- "Iki" with an ASCII capital I (Deepgram) lost its first word: `241806` became `141806`.
- "14 bin 800" was read as 14000800, not 14800 (ElevenLabs, Speechmatics).
- Number words written together ("Otuzyedi").
- A suffix on the last word cut the number: "seksen dört sıfır dokuzda", "84.09'da", "iki bin otuz dördüncü".
- Dates: "17.06.96" against a spoken "on yedi altı doksan altı"; the year is split off.
- "yetmiş dokuz, bin dokuz yüz ..." was read as 79 thousand 9 hundred. So was a "bin" after "sıfır dört".
- "kırk bir. Bir not aldım": the second "bir" is an article.

`python -X utf8 scripts/score.py --as-registered` gives the first rule, `out/tables_registered.txt` its output. Long
numbers went from 169 to 167, because two references had been misread. No answer to a question above changes.

Not fixed, and only among numbers under five digits: "539 bir saniye" still reads as `5391`, "15:00" as `15`. I did not
read every short miss, so the figures for all numbers are rougher than those for long ones.

**Correction, 23 December 2026, after the results were published.** The same Turkish words can be two numbers: "yedi yüz
yirmi dört yüz elli üç" is 720 453 or 724 153. `score.py` always took the longest number, 724 153, for the transcript
too. 14 of the 162 turns have such words, and in 6 of them the longest number is the wrong one
(`scripts/two_readings.py`). Systems that write digits were marked wrong there for being right. What changed, in both
number readers and for all systems alike:

- A comma or full stop after the tens decides: "yirmi, dört yüz" is 20 400. Two of the six have that comma.
- For the other four, the reading of the transcript is fixed by hand. `REFS` in `scripts/score.py` names the evidence for
  each. The words of the transcript stay the same. For a system that writes such words without a comma, the longest
  number still counts, because that is what a parser would get.
- Three smaller faults, found by reading all 162 references: "on yedi, sekiz hane" (eight digits) added an 8 to the
  number, "iki yüz yetmiş, bir de" (also) added a 1, and a day before a month was joined to the number before it.

Tables: [out/tables_corrected.txt](out/tables_corrected.txt); [out/tables_after.txt](out/tables_after.txt) has the ones
from before. Two answers change:

- Question 2 now has one flipped pair. Whisper has a higher WER than Speechmatics and gets more long numbers right,
  124 against 109. By the rule above, that supports "WER hides number errors".
- Deepgram and Soniox now have 148 long numbers right each. They had 152 and 146.

Soniox and Deepgram agree in 128 turns as before, and are right in 126, not 127.

**Correction, 24 December 2026.** "14 of the 162 turns" above is wrong. `scripts/two_readings.py` looked past a comma after
the tens ("yirmi, dört yüz") and not past one after the unit ("elli sekiz, yüz"), so it missed 7 turns. With all
punctuation ignored it is 21 of 162. One of them is a price, "bir iki yüz, üç yüz liralık" (two or three hundred lira),
which the scoring rule joined into 1200300. Without it, 20 of 161 turns have such words, and in 5 of them the longest
number is the wrong one. No score changes: in the 7 missed turns the longest number is right. The price stays in the
tables, for all systems alike.
