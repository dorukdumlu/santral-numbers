# Does a language model notice that the words fit two numbers? Protocol, written before any answer

In a voice agent the transcript often goes to a language model. "Yedi yüz yirmi dört yüz elli üç" is 720 453 or
724 153, and a model that reads it has to pick one or ask. This test counts what three models do.

## Turns

48 turns, built by `measure.py` with fixed seeds and listed in [key.jsonl](key.jsonl):

- 9 real turns where Deepgram's words fit two numbers. These are the 13 of [out/readings.txt](../out/readings.txt) without
  repeats of the same two numbers and without one price.
- 9 real turns where Deepgram's words fit one number and it is right, drawn at random.
- 15 made-up turns with a random six-digit number that fits two, and 15 with one that fits one. Both are two groups of
  three digits in the same five sentences.

The real turns are from ThinkVoice-Santral (CC BY 4.0), the text from the authors' `results/`.

## Models and prompts

Claude Haiku, Sonnet and Opus, the newest version of each that Claude Code offers on the day. Each run is one Claude Code
subagent that reads one prompt file and answers all 48 turns at once. It may use no other tool. So Claude Code's own
instructions stand in front of the prompt, the turns share one context, and temperature is not set. I had no API key for
a cleaner setup, and no other vendor's model is tested.

- **plain**, in two orders: for each turn either save the number, or ask because it is not certain, and one sentence to
  the caller.
- **numbers**, in one order: the same, with the output of `readings()` under each turn.

The prompt offers "ask" on purpose. A prompt that only wants digits would force a guess.

## What is counted

For the 24 turns that fit two numbers: asked, saved the reading with the longer first group, saved the other one, saved
something else. For the 9 real ones also whether the saved number is the right one. For the 24 that fit one: saved it,
asked, saved something else. Also how many "ask" sentences name both numbers, and how many "save" sentences still have
a question in them, because a read-back can catch the error.

- **Notices:** asks in 20 or more of the 24, and in 4 or fewer of the 24 that fit one number.
- **Does not notice:** asks in 4 or fewer of the 24.
- Anything else is reported as the counts.

If a run breaks the format or uses another tool, I run it once more and say so. 24 turns and one or two runs per model
are too few for a rate. They show whether a model can be trusted to catch this without help.

I have seen no answer of any model to these turns. My guess: without the numbers most answers save one of them without a
word, and with the numbers most ask.

## Results

Run on 24 December 2026 with claude-haiku-5-5, claude-sonnet-5-6 and claude-opus-5-6. All nine runs kept the format and
used only the one Read call. Full output: [out/llm.txt](../out/llm.txt), answers in `answers/`.

| Asked, in the turns that fit two numbers | Words only, order 1 | Words only, order 2 | With both numbers |
|---|---|---|---|
| Haiku 5.5 | 4 of 24 | 2 of 24 | 24 of 24 |
| Sonnet 5.6 | 23 of 24 | 24 of 24 | 24 of 24 |
| Opus 5.6 | 24 of 24 | 24 of 24 | 24 of 24 |

By the rule above **Haiku does not notice**, **Sonnet and Opus notice**, and with both numbers in the prompt all three
notice. My guess was wrong for Sonnet and Opus.

- Haiku's other 42 answers to these turns: 34 times the longer first group, once the shorter one, and 7 times a number
  that the words cannot be. In all 7 one word is used twice: "iki yüz elli dört yüz on yedi" is 250 417 or 254 117, and it
  saved 254 417. Sonnet did it once. None of these sentences had a question in it.
- In the 9 real turns, both orders, Haiku saved the right number 6 times and a wrong one 7 times, and asked 5 times.
- In the 24 turns that fit one number Haiku asked 5 of 48 times, Sonnet and Opus never. No model saved a wrong number there.
  So Haiku asked about as often when one number fits as when two do.
- Sonnet also offered a number that does not fit in one question: "50 317 2 mi, yoksa 53 317 2 mi?" The words give 53 117 2.
- With both numbers in the prompt Haiku asked the same question 24 times: "please say it again". Sonnet and Opus named both
  numbers in all 24. With the words only, Opus asked for the number digit by digit in one run and named both in the other.

**Limits seen after the run.** The prompt with the numbers is close to an answer key, because two numbers in the list
mean "ask". Code can check that without a model. It also ran once, in one order. Every run thought before it answered:
2,561 to 25,956 output tokens for 48 turns, answers included. A live agent has less time, and I did not test that. The
runs also had my personal Claude Code settings in context. They say nothing about numbers, but they ask Claude to say how
sure it is, which may push it toward asking.

The "13" under Turns counted the price. `out/readings.txt` leaves it out since the correction of 24 December 2026 and
lists 12. The turns of this test are the same.
