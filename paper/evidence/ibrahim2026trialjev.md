# ibrahim2026trialjev

Source: Ibrahim, Hamblin & Haibe-Kains, "TrialJev: Open-Weight Single-Pass Eligibility Scoring for Patient–Trial
Screening", arXiv:2611.10145v1 (6 Nov 2026), arXiv HTML full text: abstract, Section 3 (Task and data), Section 4.2
(starting points), Section 5.1, Table 2, Discussion ("Where the accuracy comes from"), Appendix B.8. Inline math
rendered from the HTML alttext (\pm, \downarrow); whitespace normalised, words unchanged. Preprint, not peer
reviewed. Code: github.com/oibrahi1/TrialJev; adapters and pointer heads: huggingface.co/omareng/TrialJev (not
downloaded). Retrieved 2026-12-01.

## Supports (our text)

- related_work.tex (Decision models): "Outside screening, TrialJev fine-tunes open decision models on TREC Clinical
  Trials 2021 to tell eligible from excluded patient--trial pairs and, at 27B, reaches 80.97\% accuracy on TREC
  2022 against 79.87\% for an LLM fine-tuned on the same data to generate verdicts~\citep{ibrahim2026trialjev}."
- (planned) TREC CT decision-vs-reranker check (paper/NOTES.md 2026-12-01): the same 6,975 eligible/excluded 2022
  pairs are a subset of our judged pairs; their numbers go only in the related-work table (pooled over pairs, binary
  task, trained on TREC 2021; ours: per-topic mean, three-option task, no TREC training).

- related_work.tex (Neural screening models, rewritten 2026-12-04, replaces the sentence below; "trained on TREC
  Clinical Trials 2021" dropped the same day, user): "TrialJev is trained to score whether a patient is eligible for
  a clinical trial~\citep{ibrahim2026trialjev}; like screening, it judges a document against criteria, but the criteria are a trial's and the document describes a
  patient, whereas screening judges a study's title and abstract against a review's criteria." Supported by the
  abstract ("Trained on TREC Clinical Trials 2021", "an open-weight eligibility scorer", "patient–trial pairs",
  "eligible-or-excluded pairs from 50 unseen TREC 2022 synthetic patients"). "recently" in the preceding sentence:
  arXiv v1, 6 Nov 2026.
- (superseded 2026-12-04) related_work.tex (Neural screening models, replaced the 2026-12-01 sentence): "In the second half of 2026, open decision models were fine-tuned for two medical tasks, both outside screening: MedJev extracts
  clinical variables from free-text notes~\citep{ma2026medjev}, and TrialJev scores whether a patient is eligible for
  a clinical trial~\citep{ibrahim2026trialjev}." Supported by the abstract ("an open-weight
  eligibility scorer that uses LoRA-adapted Qwen models and a pointer head ... in a single forward pass") and the
  Source line (arXiv v1, 6 Nov 2026). "a preprint" dropped from the text 2026-12-04 (other cited preprints are not
  flagged either; the bib entry shows arXiv v1).
- (2026-12-16; "Decision models" merged into "Zero-shot screening", MedJev and TrialJev in one sentence) latex/sections/related_work.tex: "Open decision models have recently been fine-tuned for medical image classification and visual question answering~\citep{zhang2026medjev} and for clinical trial eligibility~\citep{ibrahim2026trialjev}, but to our knowledge not for title and abstract screening." Shorter wording of the same claims; same excerpts as the entries above.

## Excerpts (verbatim)

Abstract:

> Clinical trial screening requires assessing large numbers of patient–trial pairs to prioritize candidates for
> detailed eligibility review, often under restrictions on sharing patient records. We introduce TrialJev, an
> open-weight eligibility scorer that uses LoRA-adapted Qwen models and a pointer head to score natural-language
> answer options in a single forward pass, without autoregressive decoding. Trained on TREC Clinical Trials 2021 and
> evaluated on 6,975 eligible-or-excluded pairs from 50 unseen TREC 2022 synthetic patients, TrialJev achieves
> 80.97% (Qwen3.5-27B) and 81.84% (Qwen3.8-27B) accuracy, compared with 79.87% and 79.93% for LLMs fine-tuned on the
> same data to generate verdicts. In matched batch-1 measurements, verdict generation takes 2.45–2.70 times as long
> as TrialJev’s one-pass inference at 9B–27B. Under a common development-fitted decision correction, the two 27B
> TrialJev models reach 80.99% and 81.88% accuracy, compared with 81.28% for the proprietary hosted Jev API; paired
> confidence intervals include zero. TrialJev runs locally on a single GPU, requiring approximately 178 ms per pair
> at 27B, without transmitting patient text to an external model API. An A/B-logit ablation shows that avoiding
> decoding, rather than the pointer head alone, accounts for the measured efficiency advantage. TrialJev is intended
> for first-pass prioritization of candidate trials, complementing rather than replacing explanatory models and
> clinical review. Evaluation is limited to synthetic patients and implementation-specific timing, and clinical use
> has not been validated. Adapters, pointer heads, and model cards are released on Hugging Face.

Section 3, Task and data:

> Training and development data come from TREC Clinical Trials 2021: 75 synthetic patient cases written like an
> admission note [2], with 35,832 judgments (5,570 eligible, 6,019 excluded, 24,243 not relevant). Cases are split by
> patient, never by pair (seed 13), into 60 training and 15 development patients. The test data come from TREC 2022:
> 50 synthetic cases, whose 28,419 not-relevant pairs are left out. All 6,975 eligible and excluded pairs are used,
> without sampling or balancing; they are exactly the 3,939 eligible and 3,036 excluded judgments in the track
> overview [15]. A patient has between 14 and 398 pairs (median 116).

Section 4.2, starting points:

> The clinical initialization used at 0.8B is the released MedJev adapter and pointer head [4], trained for
> clinical-variable extraction from patient notes; it contains no TREC data.

Table 2 caption and rows (floor and 0.8B rows; columns Model | System | Accuracy [95% CI] | Macro-F1 | AUROC | Brier | ECE):

> Table 2: TREC 2022 test results (6,975 pairs, 50 patients). TrialJev uses the canonical two-pass evaluator;
> measured full-test accuracy changes by at most 0.09 points for the one-pass path at 9B–27B (Table A6). Brackets
> are 95% patient-clustered bootstrap intervals. Three-seed rows give mean \pm SD; the interval reflects patient
> sampling, not seed uncertainty. Other rows are seed 0. “Control” is the A/B-logit ablation. Bold marks the best
> value among the 9B–27B rows.
>
> Always “eligible” | — | 56.47% | — | 0.500 | — | —
> 0.8B, fresh | TrialJev (3 seeds) | 54.27 \pm 0.95 [51.75, 57.11] | 51.2% | 0.582 | 0.254 | 0.077
> 0.8B, fresh | control | 52.85 [47.91, 57.99] | 52.5% | 0.567 | 0.252 | 0.070
> 0.8B, MedJev init | TrialJev (3 seeds) | 70.71 \pm 2.64 [68.12, 73.36] | 70.4% | 0.786 | 0.196 | 0.044

Section 5.1:

> TrialJev reaches 80.97% on Qwen3.5-27B and 81.84% on Qwen3.8-27B (AUROC 0.885 and 0.888), against a floor of
> 56.47%. At 9B the three-seed mean is 78.27 \pm 0.55% (AUROC 0.862).

> Initialization matters for the small pointer model. Fresh TrialJev at 0.8B averages 54.27% accuracy with weak
> discrimination, whereas initialization from the released MedJev adapter and head raises the mean to 70.71%: a gain
> of 16.44 points [+13.49, +19.31]. This result does not imply that clinical initialization is necessary for all
> small-model approaches. The fresh generative fine-tuned LLM reaches 74.05% (Section 5.2). We did not separate the
> effects of transferring the clinical adapter and pointer head.

Table 4 discussion (MedJev without TREC training):

> The released MedJev adapter and head, which were trained for clinical-variable extraction, predict “eligible” for
> 99.7% of pairs (56.59%, AUROC 0.562).

Discussion, "Where the accuracy comes from":

> The readout matters little for accuracy on Qwen3.5 at 9B and 27B, where TrialJev, the A/B-logit control and the
> fine-tuned LLM lie within 1.4 points of each other, but it determines latency and calibration.

Appendix B.8 (how metrics are aggregated):

> Bootstrap intervals resample the 50 patients with replacement 10,000 times and use the 2.5th and 97.5th
> percentiles. All pairs belonging to each selected patient are retained, including repeated patient selections,
> so the estimand is pair-weighted accuracy with uncertainty clustered by patient.
