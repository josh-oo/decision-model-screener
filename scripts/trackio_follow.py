"""Mirror runs/<run>/log.jsonl files into the self-hosted Trackio server (TRAINING_NOTES.md, "Tracking").

For training code that only writes log.jsonl (release/notebooks). Read-only on the runs: it tails the files and
logs every numeric field as train/<key> under the run directory name. Picks up new run directories that appear
while it runs (later seeds, stage 2), one child process per run (Trackio sends only the last run initialised in a
process). On restart it skips steps the server already has.

    nohup .venv/bin/python scripts/trackio_follow.py --since "2026-11-24 19:30" > runs/trackio-follow.log 2>&1 &
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import tracking

RUNS = Path(__file__).resolve().parent.parent / "runs"
DB = RUNS / "trackio" / f"{tracking.PROJECT}.db"  # the server's own store, read only

ap = argparse.ArgumentParser()
ap.add_argument("--since", help="follow run dirs whose args.json is newer than this (local time)")
ap.add_argument("--run", help="(child) follow this one run dir")
ap.add_argument("--poll", type=int, default=30)
ap.add_argument("--idle-hours", type=float, default=3, help="exit after this long without any new line")
a = ap.parse_args()


def server_max_step(name):
    with sqlite3.connect(f"file:{DB}?mode=ro", uri=True) as c:
        (m,) = c.execute("select max(step) from metrics where run_name=?", (name,)).fetchone()
    return -1 if m is None else m


if a.run:  # child: one run
    import trackio
    from dotenv import load_dotenv
    load_dotenv(RUNS.parent / ".env")
    assert os.environ.get("TRACKIO_SERVER_URL"), "TRACKIO_SERVER_URL missing in .env"
    d = Path(a.run)
    # run name = dir name + start time, so a rerun in the same dir (e.g. after an abort) is a separate Trackio run
    name = f"{d.name}@{datetime.fromtimestamp((d / 'args.json').stat().st_mtime):%m%d-%H%M}"
    done = server_max_step(name)
    run = trackio.init(project=tracking.PROJECT, name=name, config=json.loads((d / "args.json").read_text()),
                       resume="allow")
    # log.jsonl -> train/*, val_metrics.jsonl (val scored every eval_every steps) -> val/*
    pos, last_new = {"log.jsonl": 0, "val_metrics.jsonl": 0}, time.time()
    prefix = {"log.jsonl": "train", "val_metrics.jsonl": "val"}
    while time.time() - last_new < a.idle_hours * 3600:
        for fname in pos:
            if not (d / fname).exists():
                continue
            with open(d / fname) as f:
                f.seek(pos[fname])
                while (line := f.readline()).endswith("\n"):
                    pos[fname] = f.tell()
                    r = json.loads(line)
                    step = r.get("step")
                    if fname == "log.jsonl" and step is not None and step <= done:
                        continue
                    run.log({f"{prefix[fname]}/{k}": v for k, v in r.items()
                             if isinstance(v, (int, float)) and k != "step"}, step=step)
                    last_new = time.time()
        time.sleep(a.poll)
    run.finish()
    sys.exit()

# parent: discover run dirs, start a child for each
since = datetime.fromisoformat(a.since).timestamp()
children = {}
last_new = time.time()
while time.time() - last_new < a.idle_hours * 3600:
    for args in [*RUNS.glob("*/args.json"), *RUNS.glob("dev/*/args.json")]:  # release runs and runs/dev
        d = args.parent
        if d not in children and args.stat().st_mtime >= since and (d / "log.jsonl").exists():
            children[d] = subprocess.Popen([sys.executable, __file__, "--run", str(d), "--poll", str(a.poll),
                                            "--idle-hours", str(a.idle_hours)])
            print(f"following {d.name}", flush=True)
            last_new = time.time()
    if any(p.poll() is None for p in children.values()):
        last_new = time.time()
    time.sleep(a.poll)
