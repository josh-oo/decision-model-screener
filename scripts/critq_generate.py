"""Generate criterion questions with an LLM via OpenRouter, from the full-text selection criteria only (no labels).

  .venv/bin/python scripts/critq_generate.py --model anthropic/claude-haiku-5.5 --out results/critq/questions_haiku.json

Writing rules = those of the hand-written v2 questions (results/critq/questions_v2.json), stated in SYSTEM below,
plus one worked example from a Stage 1 training review (CD008893, not a val/test review). Output format as
questions_v1.json: {review: [[type, section, question], ...]}. Every raw response is cached in
runs/critq/gen/<model>/<review>.json; a cached review is not called again. Reads OPENROUTER_API_KEY from .env.
"""
import argparse, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
URL = "https://openrouter.ai/api/v1/chat/completions"

SYSTEM = """You turn the selection criteria of a systematic review into yes/no questions. Each question will be asked separately about one record (the title and abstract of one study) by a screening model that sees only that record and that question, never the review.

Rules:
1. One question per criterion. Split a criterion that contains several independent conditions (for example population and setting) into several questions; keep one question per condition.
2. type "include": the record meets the criterion if the answer is yes. type "exclude": the record must be excluded if the answer is yes. Write exclude questions only for exclusions the criteria state explicitly.
3. Exclude questions ask whether the WHOLE study falls under the exclusion (for example "only", "all participants", "instead of"), not whether the record merely mentions the excluded thing.
4. section: "design" (study design), "participants", "intervention", "comparison" (control or comparator), or "detail" (properties abstracts often omit: duration, follow-up length, dose, blinding, sample size, reporting requirements).
5. Do not write questions about outcomes (outcome measures are often not reported in abstracts).
6. Each question must be self-contained: name the condition, intervention and comparison explicitly, spell out abbreviations at least once, and keep examples or lists the criteria give. Do not add facts that are not in the criteria.
7. Plain, neutral wording. Do not tell the model how to answer when information is missing.
8. Usually 4 to 10 questions per review.
9. Alternatives that are each eligible (for example "randomised trials or quasi-randomised trials", "cohort studies; also case series") go into ONE question joined with "or". Never write separate include questions for alternatives, and never turn an alternative into an exclusion.
10. Statements that only allow something ("we also included", "we did not exclude", "were allowed", "no restriction", "irrespective of") are not criteria: write no question for them.
11. No questions about what a study reports or measures (outcomes, reported data, time points), wherever such text appears in the criteria.
12. Thresholds (dose, duration, follow-up, sample size, age limits) go into their own "detail" question; the participants or intervention question names only the condition or treatment.
13. Name a condition briefly (for example "acute pulmonary embolism"); do not copy its diagnostic definition into the question."""

EXAMPLE_CRITERIA = """Types of studies: Randomised controlled parallel or cross‐over, single‐blind, double‐blind or open‐label trials of 14 days or longer duration that reported the clinical mean or median with or without standard deviation (SD) or standard error (SE) SBP or DBP at baseline, before and after intervention.
Types of participants: Adults, with no further restrictions.
Types of interventions: We included trials if the control group received an intervention, e.g. a placebo or a minimal dose of flavanol‐containing cocoa product.
We excluded: Trials in which the control dose exceeds 25% cocoa polyphenols of the active dose
Trials testing isolated flavanols on blood pressure
Trials with a very high attrition rate (loss to follow‐up greater than 50%)
Types of outcome measures: Primary outcomes: Difference between cocoa and control group in systolic and diastolic blood pressure at final follow‐up, and adjusted for baseline differences.
Secondary outcomes: Number of participants who withdrew due to adverse effects or intolerance, and total adverse events."""

EXAMPLE_OUTPUT = {"questions": [
    {"type": "include", "section": "design", "question": "Is the study a randomised controlled trial (parallel-group or cross-over)?"},
    {"type": "include", "section": "detail", "question": "Does the trial last 14 days or longer?"},
    {"type": "include", "section": "participants", "question": "Are the participants adults?"},
    {"type": "include", "section": "intervention", "question": "Do participants receive a flavanol-containing cocoa product?"},
    {"type": "include", "section": "comparison", "question": "Does the control group receive a placebo or a minimal dose of a flavanol-containing cocoa product?"},
    {"type": "exclude", "section": "comparison", "question": "Does the control group receive a cocoa dose with more than 25% of the cocoa polyphenols of the active dose?"},
    {"type": "exclude", "section": "intervention", "question": "Does the study test only isolated flavanols rather than a cocoa product?"},
    {"type": "exclude", "section": "detail", "question": "Are more than 50% of the participants lost to follow-up?"},
]}

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["questions"], "properties": {"questions": {
    "type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["type", "section", "question"],
                               "properties": {"type": {"type": "string", "enum": ["include", "exclude"]},
                                              "section": {"type": "string", "enum": ["design", "participants", "intervention", "comparison", "detail"]},
                                              "question": {"type": "string"}}}}}}


def messages(criteria):
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Selection criteria:\n{EXAMPLE_CRITERIA}"},
            {"role": "assistant", "content": json.dumps(EXAMPLE_OUTPUT, ensure_ascii=False)},
            {"role": "user", "content": f"Selection criteria:\n{criteria}"}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="anthropic/claude-haiku-5.5")
    ap.add_argument("--criteria", default=str(ROOT / "runs/critq/criteria_val.json"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--tag", default="", help="prompt version, part of the cache directory name")
    args = ap.parse_args()
    key = next(l.split("=", 1)[1].strip().strip('"') for l in open(ROOT / ".env") if l.startswith("OPENROUTER_API_KEY="))
    crit = json.loads(Path(args.criteria).read_text())
    cache = ROOT / "runs/critq/gen" / (args.model.replace("/", "_") + args.tag)
    cache.mkdir(parents=True, exist_ok=True)

    def call(rid):
        f = cache / f"{rid}.json"
        if f.exists():
            return rid, json.loads(f.read_text())
        body = {"model": args.model, "messages": messages(crit[rid]), "max_tokens": 16000,
                "response_format": {"type": "json_schema", "json_schema": {"name": "questions", "strict": True, "schema": SCHEMA}},
                "provider": {"require_parameters": True}, "usage": {"include": True}}
        for attempt in range(4):
            r = requests.post(URL, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=300)
            data = r.json()
            if r.ok and data.get("choices"):
                f.write_text(json.dumps({"request": body, "response": data}, ensure_ascii=False))
                return rid, {"request": body, "response": data}
            time.sleep(5 * (attempt + 1))
        raise RuntimeError(f"{rid}: {str(data)[:300]}")

    with ThreadPoolExecutor(args.workers) as ex:
        results = dict(ex.map(call, sorted(crit)))
    out, cost = {"_about": f"generated by {args.model} with scripts/critq_generate.py (v2 writing rules, one train-review example), from the criteria only, prompt version '{args.tag or 'p1'}'"}, 0.0
    for rid, rec in sorted(results.items()):
        resp = rec["response"]
        qs = json.loads(resp["choices"][0]["message"]["content"])["questions"]
        out[rid] = [[q["type"], q["section"], q["question"]] for q in qs]
        cost += (resp.get("usage") or {}).get("cost", 0) or 0
    Path(args.out).write_text(json.dumps(out, indent=1, ensure_ascii=False))
    models = {r["response"].get("model") for r in results.values()}
    print(f"{len(out) - 1} reviews, {sum(len(v) for k, v in out.items() if k != '_about')} questions, cost ${cost:.4f}, served by {models}")


if __name__ == "__main__":
    main()
