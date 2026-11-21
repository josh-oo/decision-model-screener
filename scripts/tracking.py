"""Log training runs to the self-hosted Trackio server (TRAINING_NOTES.md, "Tracking").

Optional: without TRACKIO_SERVER_URL in .env (or with --no-track) every call is a no-op, and the
run's own files under runs/ stay the record that results are computed from.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT = "decision-model-screener"
_run = None


def init(name, config, enabled=True):
    """Start (or resume) the Trackio run `name`. Returns True when tracking is on."""
    global _run
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    if not enabled or not os.environ.get("TRACKIO_SERVER_URL"):
        return False
    import trackio
    _run = trackio.init(project=PROJECT, name=name, config=config, resume="allow", auto_log_gpu=True)
    return True


def log(metrics, step=None):
    if _run is not None:
        _run.log({k: v for k, v in metrics.items() if isinstance(v, (int, float))}, step=step)


def finish():
    if _run is not None:
        _run.finish()
