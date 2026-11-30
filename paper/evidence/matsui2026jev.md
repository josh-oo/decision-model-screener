# matsui2026jev

Source: Matsui & Takaesu, Information 17(11) 1160 (2026), doi 10.3390/info17111160: journal abstract (Crossref
metadata); the MDPI full text refused automated access (HTTP 403). Full text read from the medRxiv preprint of the
same study, doi 10.64898/2026.09.25.26364021, version posted October 1, 2026 (medRxiv HTML full text, sections 1-5;
Tables 1-2 are images, only their captions were available). The preprint wording differs from the journal abstract
in places (e.g. costs per run vs per 1000 records). Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- introduction.tex: "First studies show that the proprietary decision model Jev screens as well as generative LLMs at a fraction of their cost~\citep{matsui2026jev,jo2026labelfree}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- related_work.tex: "For screening, the proprietary model Jev matched generative LLMs on two reviews at a fraction of their cost~\citep{matsui2026jev}, ranked records of 128 reviews within 0.011 AUC of a frontier LLM at about 1/700 of its cost~\citep{jo2026labelfree}, and has been combined with embedding-ordered screening and a stopping rule~\citep{suntoyo2026stopping}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- introduction.tex: "First studies show that the proprietary decision model Jev screens comparably with generative LLMs at a fraction of their cost~\citep{matsui2026jev,jo2026labelfree}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "For screening, the proprietary model Jev matched generative LLMs on two reviews at a fraction of their cost~\citep{matsui2026jev}, and scored records of 128 reviews and, on 1{,}999 held-out records, came within 0.011 AUC of a frontier LLM at about 1/700 of its list-price cost~\citep{jo2026labelfree}; a proprietary System One decision endpoint has also been combined with embedding-ordered screening and a stopping rule~\citep{suntoyo2026stopping}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- introduction.tex: "Decision models, which return a probability from a single forward pass instead of generating text, screen comparably with generative LLMs at a fraction of their cost~\citep{matsui2026jev,jo2026labelfree}, but so far only with the proprietary model Jev."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "Decision models, which return a probability from a single forward pass, screen comparably at a fraction of the cost~\citep{matsui2026jev,jo2026labelfree}, but so far only with the proprietary model Jev."
- related_work.tex: "For screening, the decision model Jev screened about as well as generative LLMs at a fraction of their cost~\citep{matsui2026jev,jo2026labelfree}, but it is proprietary and cannot be adapted to the task."


## Excerpts (verbatim)

medRxiv preprint, abstract:

> For light therapy and adjunctive pharmacotherapy, sensitivity was 92.3% and 90.0% with Jev using explicit options at 50%, 87.2% and 90.0% with GPT-5 mini, and 92.3% and 80.8% with GPT-6 Astra. Costs for screening all 4527 records once were US$0.20 for Jev using explicit options, US$2.59 for GPT-5 mini, and US$33.45 for GPT-6 Astra.

medRxiv preprint, box "What is new":

> Jev screened records without generating text or requiring training on records labeled for each review. In two reviews, screening cost substantially less than with the tested LLM configurations.

medRxiv preprint, 4. Discussion:

> In these reviews, Jev screened titles and abstracts without generating text or training on records labeled for each review. Jev Choice used the same prompts as the LLMs; at the prespecified cutoff, its sensitivity and specificity were similar to or higher than those of the LLMs with default reasoning, and its cost was lower.

## Evaluation datasets and metrics (verbatim)

Journal abstract (Information 17(11) 1160, via Crossref):

> We evaluated Jev, a non-generative decision model, for title and abstract screening using 4527 records from two systematic reviews of bipolar disorder treatments previously used in our 2024 Journal of Medical Internet Research study. Human decisions to retain records for full-text assessment served as the reference. In the primary analysis, Jev answered yes-or-no questions (Noul); at a prespecified 50% cutoff, sensitivity and specificity were 99.6% and 98.9% for light therapy and 93.2% and 93.5% for adjunctive pharmacotherapy. For direct model comparison, Jev used explicit include/exclude options (Choice) and the same prompts as GPT-5 mini and GPT-6 Astra. Jev Choice achieved sensitivity and specificity similar to or higher than those of GPT-5 mini and GPT-6 Astra, while API charges per 1000 records were US$0.043 for Jev, US$0.57 for GPT-5 mini, and US$7.39 for GPT-6 Astra. Jev retained all reports ultimately included in both reviews across all tested conditions and runs.

medRxiv preprint, 1. Introduction:

> Like an LLM, Jev does not require training on records labeled for each review.

> We examined sensitivity, the number of records requiring human review, and probability calibration against human retention decisions. We also assessed whether performance was maintained as the number of records per request increased, and measured latency, processing time, and cost.

medRxiv preprint, 2.1. Study design, datasets, and reference standard:

> We analyzed two datasets previously used to evaluate GPT-3.5 and GPT-410: 1381 records from a systematic review of bright light therapy for bipolar disorder (hereafter, light therapy)24 and 3146 from a systematic review of adjunctive pharmacotherapy for bipolar depression.25 Eligibility criteria are described in the source reviews,24,25 and human screening procedures in our previous study.10 The original records had been screened in duplicate by pairs of human evaluators. Their decisions formed the basis of the reference standard; records retained for full-text assessment are referred to as human-retained records.

> The final reference standard comprised 26 human-retained records for light therapy and 87 for adjunctive pharmacotherapy.

medRxiv preprint, Figure 1 caption:

> Human retention refers to retention for full-text assessment, not final inclusion.

medRxiv preprint, 2.2. Jev and prompts:

> A “Noul” question asks for a yes-or-no judgment and returns a single value from 0 to 1: the probability of yes. A “Choice” question presents a set of options and returns a probability for each option; these probabilities sum to 1.21–23 We accessed jev-1.13.0 through the TypeSafe API on September 18, 2026 (UTC).

medRxiv preprint, 2.4. Comparison with generative LLMs:

> We accessed GPT-5 mini (gpt-5-mini-2025-08-07) and GPT-6 Astra (gpt-6-astra) through the OpenAI API on September 19, 2026 (UTC). Each request contained one record, followed by the criteria, query, and response options of the secondary analysis and an instruction to answer with the single letter I or E.10

> For all models, request latency covered dispatch to the parsed response, excluding pacing and retry waits. Run processing time included pacing, rate-limit waits, and retries. Costs were calculated from token usage in saved successful responses at the study list prices, including LLM reasoning tokens as output tokens.

medRxiv preprint, 2.5. Statistical analysis:

> We calculated sensitivity and specificity for each dataset and run, using human screening decisions as the reference. We also calculated the percentage reduction in records requiring human assessment compared with reviewing all records. A 50% probability cutoff was specified before the final evaluation runs: Jev retained records with a probability at or above this cutoff. We evaluated other cutoffs in 5-percentage-point increments. For each dataset, we also identified the highest cutoff, to the nearest percentage point, at which Jev retained every human-retained record in all 10 runs.

> We grouped records by Jev’s probability of retention and calculated the percentage in each group that human reviewers had retained for full-text assessment.

> We measured variation between runs as the percentage of all 4527 records for which the retain-or-exclude decision differed between runs.

medRxiv preprint, 3.1 (Table 1 caption) and 3.3 (Table 2 caption):

> Table 1. Screening with Jev Noul and newly drafted prompts at different probability cutoffs (primary analysis).

> Table 2. Screening with Jev Choice and generative LLMs using the same adapted prompts (secondary analysis).

medRxiv preprint, 3.1. Screening performance in the primary analysis:

> In the primary analysis at the prespecified 50% cutoff, mean sensitivity and specificity were 99.6% and 98.9% for light therapy and 93.2% and 93.5% for adjunctive pharmacotherapy. For light therapy, 49% was the highest cutoff that retained all human-retained records in every run. At this cutoff, mean specificity was 98.7% and the number of records requiring human assessment was reduced by 96.9%.

medRxiv preprint, 3.3. Comparison with generative LLMs:

> Median request latency for Jev was 256 ms in the primary analysis and 258 ms in the secondary analysis.

> Jev cost US$0.22 per run in the primary analysis and US$0.20 in the secondary analysis. Costs per run were US$0.88 for GPT-5 mini with minimal reasoning, US$2.59 with default reasoning, and US$33.45 for GPT-6 Astra.

medRxiv preprint, 4. Discussion (limitations):

> First, both reviews concerned bipolar disorder, limiting generalizability to other clinical areas. The datasets also contained few human-retained records, and no independent external validation was performed. Second, the highest cutoffs retaining all human-retained records were identified from the evaluation data and are therefore optimistic; they would not be known in advance in a prospective review.
