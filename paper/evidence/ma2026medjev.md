# ma2026medjev

Source: Ma, Jun, "MedJev: ultra-fast clinical variable extraction with a small decision model", software release,
Hugging Face model card https://huggingface.co/junma/MedJev-Qwen3.5-0.8B (card text and its BibTeX block; no paper, no
arXiv link for MedJev itself; release date not shown, BibTeX year 2026). Also cited as reference [4] in TrialJev
(arXiv 2611.10145v1): "Ma J. MedJev: Ultra-fast Clinical Variables Extraction from Free-text Notes. Software, version
0.1.0, 2026." (https://github.com/JunMa11/MedJev). Self-reported, not peer reviewed. Excerpts are short pieces of the
card (fetch limit of 125 characters per quote). Retrieved 2026-12-04. Release date (API metadata, 2026-12-04): HF
model repo createdAt 2026-09-22T02:51:43Z (revision e2eb4054, the one we pin); GitHub repo JunMa11/MedJev created_at
2026-09-22T01:53:56Z, first commit 2026-09-22T02:05:19Z.

## Supports (our text)

- (superseded 2026-12-04, same day: citation replaced by zhang2026medjev, user: cite the one with a paper; Ma's
  release is no longer cited in the paper) related_work.tex (Neural screening models, rewritten 2026-12-04): "Open decision
  models have recently been fine-tuned for medical tasks, but neither of them matches screening. MedJev extracts
  predefined clinical variables from free-text clinical notes~\citep{ma2026medjev}: it reads a patient's note, not a
  study record." Supported by the tagline ("extraction of predefined clinical variables from free-text clinical
  notes") and the training table ("23,719 notes"). "recently": released September 2026 (dates above).
- (superseded 2026-12-04) related_work.tex: "In the second half of 2026, open decision models
  were fine-tuned for two medical tasks, both outside screening: MedJev extracts clinical variables from free-text
  notes~\citep{ma2026medjev}, and TrialJev scores whether a patient is eligible for a clinical trial~\citep{ibrahim2026trialjev}."
  "second half of 2026": MedJev released September 2026 (dates above), TrialJev arXiv v1 (6 Nov 2026,
  paper/evidence/ibrahim2026trialjev.md).

## Excerpts (verbatim)

Model card, tagline:

> Ultra-fast extraction of predefined clinical variables from free-text clinical notes.

Model card, description:

> It is a LoRA adapter plus a small pointer head on `Qwen3.5-0.8B-Base`, with **no text generation**

Model card, training table (rows Base, Data):

> `Qwen3.5-0.8B-Base` (frozen)

> 23,719 notes / 215,425 labelled questions

Model card, BibTeX block:

> title  = {MedJev: ultra-fast clinical variable extraction with a small decision model},

> author = {Ma, Jun},

> year   = {2026},

TrialJev (arXiv 2611.10145v1), Section 2 (Related work), "Typed-decision models.":

> and MedJev [4] applies it to clinical-variable extraction.
