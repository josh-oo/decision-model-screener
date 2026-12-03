"""Contrast exclusions (user, 2026-12-02): for an existing question set, Haiku writes at most one exclude question per
include question that names a concrete alternative the criteria rule out (another design, population, intervention or
comparator). The include questions are kept unchanged; the output = base set + the new exclude questions.

  .venv/bin/python scripts/critq_contrast.py --base results/critq/questions_gepa_cleaned.json \
      --out results/critq/questions_gepa_cleaned_contrast.json

Criteria: runs/critq/criteria_val.json (17 CLEF val reviews). Generator anthropic/claude-haiku-5.5 via OpenRouter,
provider pinned (azure), raw responses cached in runs/critq/contrast_gen/.
"""
import argparse, hashlib, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
URL = "https://openrouter.ai/api/v1/chat/completions"
KEY = next(l.split("=", 1)[1].strip().strip('"') for l in open(ROOT / ".env") if l.startswith("OPENROUTER_API_KEY="))

SYSTEM = """You add contrast exclusion questions to a set of yes/no screening questions for a systematic review. Each question is asked separately about one record (title and abstract of one study) by a small model that sees only that record and that question.

You receive the review's selection criteria and its include questions (yes = the record meets the criterion). For each include question, decide whether the criteria rule out a concrete alternative that studies on a similar topic often have, for example:
- design: another study design (for example "Is this a cross-over trial?", "Is this a non-randomised or observational study?", "Is this a review of other studies?")
- participants: another population (for example "Does the study enrol only children?", "Are the participants healthy volunteers?")
- intervention: a related but different intervention (for example "Does the study test the drug only in combination with another active treatment?")
- comparison: a comparator the criteria do not accept (for example "Is the drug compared only with another active drug rather than placebo?")

Rules:
1. At most one exclude question per include question; yes means the record must be excluded.
2. Name the alternative concretely and positively. Never write a plain negation of the include question ("Is this not a randomised trial?").
3. Only alternatives the criteria rule out, explicitly or because they restrict the criterion to something else. If the criteria accept nearly anything for that point, write nothing for it.
4. Only alternatives a typical abstract shows clearly.
5. The question must ask whether the WHOLE study is of that kind ("only", "all participants"), not whether the record mentions it.
6. Self-contained, plain and short; spell out abbreviations; do not add facts that are not in the criteria."""

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["questions"], "properties": {"questions": {
    "type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["section", "question"],
                               "properties": {"section": {"type": "string", "enum": ["design", "participants", "intervention", "comparison"]},
                                              "question": {"type": "string"}}}}}}


def call(cache, criteria, includes):
    user = f"Selection criteria:\n{criteria}\n\nInclude questions:\n" + "\n".join(f"- [{s}] {q}" for s, q in includes)
    body = {"model": "anthropic/claude-haiku-5.5", "max_tokens": 16000, "usage": {"include": True},
            "provider": {"require_parameters": True, "order": ["azure"], "allow_fallbacks": False},
            "response_format": {"type": "json_schema", "json_schema": {"name": "contrast", "strict": True, "schema": SCHEMA}},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}
    f = cache / f"{hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:24]}.json"
    if not f.exists():
        for attempt in range(5):
            r = requests.post(URL, headers={"Authorization": f"Bearer {KEY}"}, json=body, timeout=300)
            if r.ok and r.json().get("choices"):
                json.loads(r.json()["choices"][0]["message"]["content"])
                f.write_text(json.dumps({"request": body, "response": r.json()}, ensure_ascii=False))
                break
            time.sleep(5 * (attempt + 1))
        else:
            return None, 0.0
    resp = json.loads(f.read_text())["response"]
    qs = json.loads(resp["choices"][0]["message"]["content"])["questions"]
    return [("exclude", q["section"], q["question"].strip()) for q in qs if q["question"].strip()], \
        float((resp.get("usage") or {}).get("cost") or 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--criteria", default=str(ROOT / "runs/critq/criteria_val.json"), help="json {review: criteria}")
    ap.add_argument("--cache", default=str(ROOT / "runs/critq/contrast_gen"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0, help="pilot: first N reviews (sorted)")
    args = ap.parse_args()
    base = json.loads(Path(args.base).read_text())
    crit = json.loads(Path(args.criteria).read_text())
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    revs = sorted(r for r in base if not r.startswith("_"))
    if args.limit:
        revs = revs[:args.limit]
    with ThreadPoolExecutor(args.workers) as ex:
        res = dict(zip(revs, ex.map(lambda r: call(cache, crit[r], [(s, q) for t, s, q in base[r] if t == "include"]), revs)))
    failed = [r for r in revs if res[r][0] is None]
    out = {"_about": f"{args.base} plus contrast exclusions (scripts/critq_contrast.py); failed: {failed}"}
    for r in revs:
        out[r] = base[r] + [list(q) for q in (res[r][0] or [])]
    Path(args.out).write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(f"{sum(len(res[r][0] or []) for r in revs)} contrast questions for {len(revs) - len(failed)} reviews, "
          f"{len(failed)} failed {failed[:10]}, cost of these calls ${sum(c for _, c in res.values()):.4f}")


if __name__ == "__main__":
    main()
