"""How a screening decision is asked.

The review is the state, shared by every record of the review, so a serving engine computes it once (prefix cache).
The record is part of the question. OneJev renders state and question into its fixed slot prompt and reads
P(include) from the logits of the option letters A (yes) and B (no) at the last token.
"""
import json

INCLUDE = ("The record should be included in the systematic review: it meets all inclusion criteria and none of the "
           "exclusion criteria.")

SECTIONS = {"studies": "Types of studies", "participants": "Types of participants",
            "interventions": "Types of interventions", "outcomes": "Types of outcome measures"}


def criteria_text(criteria: dict) -> str:
    return "\n".join(f"{SECTIONS.get(k, k)}: {v}" for k, v in criteria.items() if v)  # other keys: own heading


def row(review_id: str, record_id: str, source: str, criteria: str, record: dict, label: float) -> dict:
    """One OneJev row. `record` holds title and abstract; empty fields are left out."""
    record = {k: record[k] for k in ("title", "abstract") if record.get(k)}
    return {"id": f"{review_id}|{record_id}", "source": source, "task": "screening",
            "state": {"review": {"criteria": criteria}},
            "question": {"type": "noul",
                         "instructions": INCLUDE + "\n\nRecord:\n" + json.dumps(record, ensure_ascii=False, indent=2)},
            "target": {"yes": float(label), "no": 1.0 - label}}
