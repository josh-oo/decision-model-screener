"""Small decision models for zero-shot title/abstract screening: data, training, scoring, evaluation."""
import os
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("SCREENER_DATA", HOME / "data"))
RUNS = Path(os.environ.get("SCREENER_RUNS", HOME / "runs"))
ONEJEV = Path(os.environ.get("ONEJEV", HOME / "external" / "OneJev"))

sys.path.insert(0, str(ONEJEV))
