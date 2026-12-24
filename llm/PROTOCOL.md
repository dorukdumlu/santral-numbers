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
