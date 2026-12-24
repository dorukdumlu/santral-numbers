# The number reader of scripts/score.py, with the data folder taken from SANTRAL_DATA when it is set.
import os, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = pathlib.Path(os.environ.get('SANTRAL_DATA', ROOT / 'data'))
sys.path[:0] = [str(DATA / 'code'), str(ROOT / 'scripts')]
import score  # noqa: E402

score.ROOT, score.STRICT = DATA.parent, False
assert DATA.name == 'data', 'score.py looks for a folder named data'


def long_numbers(text, ref=None):
    """Long numbers of a text. With the numbers of the reference, a written date may match without its month zero."""
    found = score.runs(text) if ref is None else score.runs_like(ref, text)
    return [n for n in found if len(n) >= score.LONG]
