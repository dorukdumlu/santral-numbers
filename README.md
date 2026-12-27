# santral-numbers

Write-ups: [when two recognizers agree](https://dorukdumlu.com/blog/long-numbers-agreement/) · [the same words, two numbers](https://dorukdumlu.com/blog/same-words-two-numbers/) ·
[count the digits before you answer](https://dorukdumlu.com/blog/count-the-digits/)

How often do speech recognizers get a whole number right on Turkish phone calls, and what does it say when two of them
agree? Scored on the published outputs of eight systems. Only `streaming/` runs a recognizer.

- [PROTOCOL.md](PROTOCOL.md): the scoring rule, committed before any output was scored, and what changed after.
- [out/tables_corrected.txt](out/tables_corrected.txt): the results. [out/agreement.txt](out/agreement.txt): pairs of
  systems. [out/two_readings.txt](out/two_readings.txt): number words that fit two numbers.
- [out/tables_after.txt](out/tables_after.txt), [out/tables_registered.txt](out/tables_registered.txt): the same tables
  before the correction of 23 December 2026, and under the first rule.

- [pauses/PROTOCOL.md](pauses/PROTOCOL.md): does the caller's pause say which of the two numbers it is?
- [parsers/README.md](parsers/README.md): what three open Turkish tools do with such words, and a short function that
  returns both numbers.
- [llm/PROTOCOL.md](llm/PROTOCOL.md): does a language model notice that the words fit two numbers?
- [streaming/PROTOCOL.md](streaming/PROTOCOL.md): Deepgram on live streams of the same calls. When does an agent cut a
  number in half? [WAIT.md](streaming/WAIT.md): waiting longer after a number word. [SMART.md](streaming/SMART.md):
  the same against Smart Turn. [LENGTH.md](streaming/LENGTH.md): an agent that counts the digits.

## Run

Python 3.10 or later. About a minute, most of it the download (text only, no audio).

    pip install numpy huggingface_hub
    git clone https://github.com/ThinkVoiceAI/ThinkVoice-Santral data/code
    git -C data/code checkout 710f922
    python -X utf8 scripts/fetch.py data/hf
    python -X utf8 scripts/score.py                   # --as-registered for the first rule
    python -X utf8 scripts/agreement.py
    python -X utf8 scripts/replicate.py               # the main results with a second number reader
    python -X utf8 scripts/two_readings.py            # "yirmi dört yüz": 20 400 or 24 100
    python -X utf8 parsers/readings.py                # the function that returns both numbers, tested
    python -X utf8 llm/measure.py score               # counts the saved answers of three language models

The streams need a Deepgram key in `DEEPGRAM_API_KEY` and cost a few dollars. They are not in the repository.

    pip install websockets scipy
    python -X utf8 streaming/client.py --arms nova    # all turns, at real speed
    python -X utf8 streaming/wait.py
    python -X utf8 streaming/wait_live.py send        # then: score
    python -X utf8 streaming/length.py
    pip install "pipecat-ai[local-smart-turn-v3,silero]==1.18.0"
    python -X utf8 streaming/smart.py                 # about 25 minutes on ten cores

## Data

[ThinkVoice-Santral](https://huggingface.co/datasets/ThinkVoiceAI/ThinkVoice-Santral) by Uçar, Yavuz, Çufalcı,
Hadimlioğlu and Kömeçoğlu ([arXiv:2612.36347](https://arxiv.org/abs/2612.36347)), CC BY 4.0. The system outputs and the
text normalizer come from their [code repository](https://github.com/ThinkVoiceAI/ThinkVoice-Santral), MIT. Neither is
copied here. `out/agreement.txt`, `out/two_readings.txt`, `out/pauses.txt`, `out/parsers.txt`, `out/readings.txt` and the
files in `llm/` quote a few transcript lines from the dataset. The callers followed role cards, so
the numbers in it are invented.

## License

MIT for the code. The quoted transcript lines stay CC BY 4.0, from ThinkVoice-Santral.
