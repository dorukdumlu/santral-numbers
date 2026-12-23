# santral-numbers

How often do speech recognizers get a whole number right on Turkish phone calls, and what does it say when two of them
agree? Scored on the published outputs of eight systems; no recognizer is run here.

- [PROTOCOL.md](PROTOCOL.md): the scoring rule, committed before any output was scored, and what changed after.
- [out/tables_after.txt](out/tables_after.txt), [out/tables_registered.txt](out/tables_registered.txt): the results
  under the final and the first rule. [out/agreement.txt](out/agreement.txt): pairs of systems.

## Run

Python 3.10 or later. About a minute, most of it the download (text only, no audio).

    pip install numpy huggingface_hub
    git clone https://github.com/ThinkVoiceAI/ThinkVoice-Santral data/code
    git -C data/code checkout 710f922
    python -X utf8 scripts/fetch.py data/hf
    python -X utf8 scripts/score.py                   # --as-registered for the first rule
    python -X utf8 scripts/agreement.py
    python -X utf8 scripts/replicate.py               # the main results with a second number reader

## Data

[ThinkVoice-Santral](https://huggingface.co/datasets/ThinkVoiceAI/ThinkVoice-Santral) by Uçar, Yavuz, Çufalcı,
Hadimlioğlu and Kömeçoğlu ([arXiv:2612.36347](https://arxiv.org/abs/2612.36347)), CC BY 4.0. The system outputs and the
text normalizer come from their [code repository](https://github.com/ThinkVoiceAI/ThinkVoice-Santral), MIT. Neither is
copied here. `out/agreement.txt` quotes a few transcript lines from the dataset. The callers followed role cards, so
the numbers in it are invented.
