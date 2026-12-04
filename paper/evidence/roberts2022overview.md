# roberts2022overview

Source: Roberts, Demner-Fushman, Voorhees, Bedrick & Hersh, "Overview of the TREC 2022 Clinical Trials Track",
TREC 2022 proceedings, https://trec.nist.gov/pubs/trec31/papers/Overview_trials.pdf (12 pages; PDF text extracted
with pypdf, line breaks joined, words unchanged). Sections Overview (p. 1–2), Topics and Data (p. 2), Assessment
(p. 2–4), Results (p. 6). Retrieved 2026-12-03.

## Supports (our text)

- appendix.tex (app:trec): "We use the TREC 2022 Clinical Trials track~\citep{roberts2022overview}: 50 patient
  descriptions, each judged against the trials that the participating systems retrieved, as eligible, excluded (the
  patient has the condition the trial targets, but its exclusion criteria make the patient ineligible) or not
  relevant; 35{,}394 judged pairs, with the trials from a 2021 snapshot of ClinicalTrials.gov."
  - Note: the track reports 3,949 eligible / 3,047 excluded / 28,481 not relevant, which sum to 35,477, not the
    35,394 it states; the qrels file has 3,939 / 3,036 / 28,419 = 35,394 (data/trec_ct/2022.meta.jsonl). The paper
    gives only the total.

## Excerpts (verbatim)

Overview, p. 1:

> In this paradigm, the topic is a (synthetic) patient description and the document collection is a large set of
> clinical trial descriptions (which are, notably, publicly and freely available).

Overview, p. 2:

> The evaluation is further be broken down into Eligible, Excludes, and Not Relevant to allow retrieval methods to
> distinguish between patients that do not have sufficient information to qualify for the trial (Not Relevant) and
> those that are explicitly Excluded. This latter category can be difficult for retrieval systems without strong
> semantic understanding.

Topics, p. 2:

> The 2022 track had 50 topics, which was a slight decrease from 2021 in order to ensure deeper pools could be made
> for evaluation.

Data, p. 2:

> The 2022 track used the same snapshot of ClinicalTrials.gov that was used for the 2021 Clinical Trials track.
> Briefly, the collection is a April 27, 2021 snapshot of all the clinical trials available on ClinicalTrials.gov.

Assessment, p. 2–4:

> Also as in 2021, assessors judged results with a 3-point scale:
> 1. Not Relevant. The patient is not relevant for the trial in any way.
> 2. Excluded. The patient has the condition that the trial is targeting, but the exclusion criteria make the
> patient ineligible.
> 3. Eligible. The patient is eligible to enroll in the trial.

Evaluation, p. 6:

> The highest ranked trials for each topic were pooled and judged by physician graduate students at OHSU, indexers
> at the U.S. National Libary of Medicine, and other biomedical subject matter experts.

Results, p. 6:

> All 41 runs were pooled to depth 40. This resulted in a total of 35,394 runs for judging. The judged results
> include 3,949 Eligible trials (11%) and 3,047 Excluded trials (9%), with the remaining 28,481 trials judged Not
> Relevant.
