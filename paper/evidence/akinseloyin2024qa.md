# akinseloyin2024qa

Source: Akinseloyin, Jiang, Palade, JAMIA 31(9) 2024, open-access full text PMC11339526 (Europe PMC fullTextXML): Abstract, Methods "Experimental setup", "Large language models", Results, Tables 1–4. Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- related_work.tex: "On CLEF TAR, zero-shot LLMs have been used as screeners~\citep{wang2024zeroshot}, in a question-answering framework~\citep{akinseloyin2024qa}, and as relevance judges combined with a neural ranker~\citep{jaumann2025lgar}, the strongest published zero-shot system."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- related_work.tex: "On CLEF TAR, zero-shot LLMs have been used as screeners~\citep{wang2024zeroshot}, in a question-answering framework~\citep{akinseloyin2024qa}, and as relevance judges combined with a neural ranker~\citep{jaumann2025lgar}, the strongest published zero-shot system on CLEF TAR 2019 by MAP."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "On CLEF TAR, the strongest zero-shot system by MAP uses LLMs as relevance judges combined with a neural ranker~\citep{jaumann2025lgar}; other systems prompt LLMs directly~\citep{wang2024zeroshot,akinseloyin2024qa}."
- results.tex (Speed and cost, 2026-12-03): "The QA framework of \citet{akinseloyin2024qa} asks an LLM one question per selection criterion, five for almost every test review, and so generates several answers per record."
  - Supported by the Abstract excerpt ("treating each selection criterion as a question addressed by LLM") and the supplement's Appendix A (excerpt below); the count (154 questions, 5 for 30 reviews, 4 for one) is ours, from data/raw/akinseloyin2024qa/questions.json.
- discussion.tex (Comparing screening systems, 2026-12-03): "while LGAR generates text with a 70B model for every record and the QA framework of \citet{akinseloyin2024qa} for every criterion of every record" (same support).

- appendix.tex (app:qa, Table tab:qa row "GPT-3.5, published" and caption, 2026-12-03): "GPT-3.5, published: the full system of \citet{akinseloyin2024qa} with the same questions, which also re-ranks by embedding similarity to the questions and criteria (their GPT\_QA\_Soft\_Both\_ReRank, mean over the 31 reviews from their Table~3), not rerun by us; they do not state the label level and do not report TNR@95\%." Row values 39.6 MAP, 58.5 WSS@95%.
  - Supported by Table 3 row GPT_QA_Soft_Both_ReRank, "Average" column (0.396, 0.585), the "averaged across all 31 SRs" sentence, and Table 2 (the same system per category; its values equal Table 3's). Re-ranking: Question-level re-ranking (Eq. 3) and Criteria-level re-ranking (Eq. 5) excerpts. TNR@95% is not among their seven metrics (Dataset and evaluation metrics excerpt above). Label level: the full text contains no statement of which CLEF TAR qrels were used (searched for qrel, abstract level, content level, relevance judgment; 2026-12-03).
  - OBSOLETE 2026-12-03: first version used the ablation row GPT_QA_Soft (35.2 / 47.1); replaced by their full system (user: an ablation row would be unfair).
  - OBSOLETE 2026-12-03 (later): caption shortened, row label "GPT-3.5" (user: too long). Current caption: "GPT-3.5: the best system of \citet{akinseloyin2024qa} with the same questions, as published (not rerun), abstract level only."; text: "for their best system (GPT\_QA\_Soft\_Both\_ReRank, their Table~3)" and "they do not report TNR@95\%". "Best": highest MAP and WSS@95% in Table 3 and among the 12 variants of their Appendix C (0.396 / 0.585; Hard Composite 0.395 / 0.577).
- appendix.tex (app:qa, text, 2026-12-03): "With the same questions, \citet{akinseloyin2024qa} report 39.6 MAP and 58.5 WSS@95\% for their full system: GPT-3.5 answers each question in free text, a BART sentiment classifier scores the answers, and the scores are averaged and re-ranked by embedding similarity to the questions and the criteria."
  - Supported by the Hard/Soft Answer definitions (BART classifies the LLM's responses; Eq. 2), Eq. 3, Eq. 4, Eq. 5 and the Table 3 row (excerpts below). That the questions are the same is ours: the 154 questions of Appendix A of their supplement, scored by us.

- appendix.tex (app:qa, text and caption, 2026-12-03): "Their supplement also gives the results per review. Their recall values match our abstract-level labels once the records without an abstract are left out, so we compare at the abstract level only, on record sets that differ slightly from ours (we keep every record). Our fine-tuned models score higher than their system on average at every size, but only the 9B is significantly better and only on WSS@95\% ..."; caption "abstract level only (see text)".
  - Supported by Appendix C of the supplement (Tables 9–12, per-review scores; excerpt below), parsed by scripts/akinseloyin_appendix_c.py; their per-review means of GPT QA Soft Composite ReRank equal Table 3 (0.396, 0.585). The label level is our inference, not their statement: their per-review recall values fit our abstract-level include counts in 23/31 reviews when includes without an abstract are removed (13/31 with all), content level in 0/28. The comparison and its p values are ours (results/akinseloyin_ablation/vs_published.csv).
- (2026-12-04, duplicate citations removed, user) appendix.tex tab:qa caption: second citation replaced: "GPT-3.5: their best system with the same questions".
- (2026-12-11) OBSOLETE: the Discussion paragraph "Comparing screening systems" was cut (commented out in latex/sections/discussion.tex); the citation in Results "Speed and cost" stays.
- (2026-12-11) OBSOLETE: results.tex "We did not rerun the QA framework of \citet{akinseloyin2024qa}, which asks an LLM one question per selection criterion. Appendix~\ref{app:qa} reports our models on its published questions for the same 31 reviews, next to its published results." Current text below.
- results.tex (Comparison with baselines, 2026-12-11; user: argue the missing rerun with the published per-review results): "We did not rerun the QA framework of \citet{akinseloyin2024qa}, which asks an LLM one question per selection criterion, because its authors publish its results for each of the 31 test reviews. Compared review by review with these published results, PicoJev-0.8B's abstract-level MAP is 14.0 points higher [9.4, 19.1] and its WSS@95\% 14.7 points higher [10.2, 19.4]. Their record sets differ slightly from ours; Appendix~\ref{app:qa} gives the details and our models' results on its published questions."
  - "One question per selection criterion": Abstract excerpt. "Publish its results for each of the 31 test reviews": Results excerpt "Appendix C contains the results for each individual SR." and the Appendix C excerpt below (31 reviews per variant, parsed by scripts/akinseloyin_appendix_c.py). The differences, intervals and the statement on the record sets are ours (FINDINGS 56, 71; results/akinseloyin_ablation/vs_published_single.csv); the label level is our inference, not their statement.
- appendix.tex (app:qa, 2026-12-11): "With all criteria in one question (Table~\ref{tab:main}), the fine-tuned models are 14.0, 19.0 and 21.1 MAP points above their system (WSS@95\% $+$14.7, $+$18.0 and $+$18.1) and better on at least 28 of the 31 reviews; all six differences are significant (same test, Holm-corrected over the six)." Their per-review values: Appendix C excerpt below; the comparison is ours (same file).
- discussion.tex (2026-12-14): "With the published per-criterion questions of \citet{akinseloyin2024qa}, PicoJev ranks 13 to 17 abstract-level MAP points lower than with all criteria in one question, the format it was trained in, and screens three to four times slower (Appendix~\ref{app:qa})." Cited for the questions only (same use as appendix.tex app:qa); the numbers are ours (tab:qa vs tab:main).
  - OBSOLETE 2026-12-14 (evening): sentence reworded after the user's Overleaf edit (paper commit 8847ab6); current text below.
- discussion.tex (2026-12-14, evening): "Asked the published per-criterion questions of \citet{akinseloyin2024qa}, PicoJev is at least on par with their system, and it is significantly ahead of it when it reads all criteria in one question." Cited for the questions and for their published per-review results (same use and same excerpts as appendix.tex app:qa); the comparison is ours (app:qa: with their questions only PicoJev-9B is significantly better, on WSS@95% only; with one question all three sizes are, MAP +14.0 / +19.0 / +21.1).
- related_work.tex (Prompted LLMs, 2026-12-16; replaces the user's draft "manually split the selection criteria into multiple distinct questions using the mean probability as final inclusion score"): "\citet{akinseloyin2024qa} turn each selection criterion into a question, let an LLM answer each one in free text, and average the scores of the answers."
  - Supported by the Abstract excerpt ("treating each selection criterion as a question addressed by LLM"), the Soft Answer excerpt (BART scores each answer) and the Ensemble excerpt (Eq. 4, scores averaged). "Manually" is not in the excerpts (Appendix A: "Questions Generated") and was left out.

## Excerpts (verbatim)

Abstract, Objective and Methods:

> Objective This paper aims to address the challenges in abstract screening within systematic reviews (SR) by leveraging the zero-shot capabilities of large language models (LLMs). Methods We employ LLM to prioritize candidate studies by aligning abstracts with the selection criteria outlined in an SR protocol. Abstract screening was transformed into a novel question-answering (QA) framework, treating each selection criterion as a question addressed by LLM.

Methods, Experimental setup, Dataset and evaluation metrics:

> We employed the TAR2019 test set comprising 31 SRs grouped into 4 topic categories: 20 about clinical intervention trials (Intervention), 8 about diagnostic technology assessment (DTA), 2 for qualitative studies (Qualitative), and 1 for Prognosis.

Methods, Experimental setup, Dataset and evaluation metrics:

> We refrained from using the training set provided by TAR2019, aiming to highlight the effectiveness of our zero-shot methodology that eliminates the need for prior training.

## Evaluation datasets and metrics (verbatim)

Methods, Experimental setup, Dataset and evaluation metrics:

> This study utilized the widely used benchmark for evaluation: CLEF eHealth 2019 Task 2: Technology-Assisted Reviews in Empirical Medicine (TAR2019). 53 This benchmark provides valuable insights into the prevailing scientific consensus on various topics, making it a suitable resource for evaluating re-ranking methodologies in systematic reviews. 64 We employed the TAR2019 test set comprising 31 SRs grouped into 4 topic categories: 20 about clinical intervention trials (Intervention), 8 about diagnostic technology assessment (DTA), 2 for qualitative studies (Qualitative), and 1 for Prognosis. Appendix B in the online supplementary material contains detailed statistics of the SRs in each category. We refrained from using the training set provided by TAR2019, aiming to highlight the effectiveness of our zero-shot methodology that eliminates the need for prior training. 23 , 65 Selection criteria for each SR are included in TAR2019. Seven evaluation metrics were employed, including the rank position of the last relevant document ( L_Rel ), Mean Average Precision ( MAP ), Recall at k % ( R @ k % , k  =   5, 10, 20, 30), and Work Saved Over Sampling (WSS) at a r % recall level ( WSS @ r % , r  =   95, 100). Notably, WSS @ r % measures the screening workload saved by halting the examination process once r % of relevant documents are identified, compared to screening the entire document set. 25 For each SR, we calculated the performance metrics. They were averaged over all the SRs in each category.

Methods, Large language models:

> While we focus on GPT-3.5 (more precisely “gpt-3.5-turbo-16K”) as a case study to demonstrate the effectiveness of the proposed framework, 3 additional successful mainstream LLMs were also employed on the more challenging DTA subset on which GPT-3.5 underperformed: LLaMA 2 (“llama-2-70b-chat-hf”), Gemini (“gemini-pro”), and Claude 3 (“claude-3-haiku-20240307”).

Table 2 caption and header:

> Table 2. Overview and comparisons of model performances on 4 systematic review categories. Dataset Papers Models L_Rel MAP R@5% R@10% R@20% R@50% WSS@95% WSS@100%

Table 1 caption and header:

> Table 1. The results of using 3 types of queries to match abstracts of candidate studies: selection criteria, review titles, and search queries. Dataset Models L_Rel MAP R@5% R@10% R@20% R@30% R@50% WSS@95% WSS@100%

Results (per-review results):

> Consistent with the baselines, we reported the average performances of each metric for each SR topic category. Appendix C contains the results for each individual SR.

Results, ablation:

> Table 3 shows the results of the ablation study. Due to space limit, we focused on 3 metrics: MAP , R @ 50 % , and WSS @ 95 % .

Supplementary data (ocae166_supplementary_data.docx), Appendix A, title, Table 1 caption and the questions of CD012661:

> Appendix A: Table Containing Selection Criteria and Questions Generated

> Table 1: Selection criteria and Questions generated for the SRs in the Prognosis Category

> Does the study investigate the development of type 2 diabetes mellitus (T2DM) in individuals with impaired glucose tolerance (IH)?
> Does the study use standard definitions of IH as described by the American Diabetes Association (ADA) or World Health Organization (WHO)?
> Is the study a prospective cohort study?
> Does the study exclude intervention trials and studies on cohorts with additional comorbidities at baseline?
> Does the study include complete data on the transition from IH to T2DM and evaluate T2DM incidence using methods other than documents or self-report?

## Per-criterion question rows of Table tab:qa (verbatim, added 2026-12-03)

Source: Europe PMC fullTextXML of PMC11339526, fetched 2026-12-03 (tags stripped, whitespace collapsed).

Methods, Answer scoring:

> Given a candidate study d i and each question answer A i , k , we defined 2 methods, namely, the Hard Answer and Soft Answer, to assign the answer score, denoted as score ( d i , A i , k ) , using BART, which reflects the likelihood of an abstract meeting a selection criterion.

> Soft Answer: In the Soft Answer method, each answer is scored by the probability of its sentiment being positive, which is calculated by BART. Thus, (2) score ( d i , A i , k ) = Pro b BART ( Positive | A i , k ) .

Methods, Decision engine:

> Ensemble Given a candidate study d i , the answer scores for each selection criterion are “averaged” as the score for the candidate study, denoted by score ( d i ) : (4) score ( d i ) = 1 K ∑ k = 1 K s c o r e * ( d i , A i , k ) .

Results, Ablation study (variant definitions):

> GPT_QA_Soft/Hard: Both question-level and criteria-level re-ranking components were removed.

> To gain better insights into the latter question, we averaged the performance metrics across all 31 SRs, resulting in the “Average” columns in the table.

Table 3 (caption, header and the two rows used; cell values as in the XML):

> Table 3. Results of ablation study by removing one or several components from the processed question-answering framework.

> Models | MAP | WSS@95%
> Prognosis | Qualitative | DTA | Intervention | Average | Prognosis | Qualitative | DTA | Intervention | Average
> GPT_QA_Soft | 0.350 | 0.157 | 0.255 | 0.411 | 0.352 | 0.434 | 0.599 | 0.408 | 0.486 | 0.471
> GPT_QA_Soft_Both_ReRank | 0.430 | 0.159 | 0.315 | 0.450 | 0.396 | 0.543 | 0.576 | 0.556 | 0.600 | 0.585

Methods, Answer scoring (Hard Answer, for "BART classifies LLMs' responses"):

> Hard Answer: In the Hard Answer method, BART classifies LLMs’ responses into 3 distinct categories: Positive, Neutral, and Negative, and accordingly, we assign a fixed score 1, 0.5, and 0 to each category, denoted by score ( d i , A i , k ) .

Methods, Question-level re-ranking:

> For each Yes/No question, the cosine similarity between the question (selection criterion) and the abstract is computed based on their text embeddings encoded by an LLM, 63 and averaged with the original answer score, producing K re-ranked scores, defined by (3) scor e * ( d i , A i , k ) = 1 2 ( score ( d i , A i , k ) + cos ( d i , Q k ) ) , where cos ( d i , Q k ) is the cosine similarity between (the abstract of) a candidate study d i and one selection criterion question Q k .

Methods, Criteria-level re-ranking:

> Criteria-level re-ranking is done by averaging the score for candidate study d i with the cosine similarity between its abstract and the selection criteria Q . Note that we use the original selection criteria paragraph in the review protocol for calculation instead of the questions generated from it.

Results, Effectiveness of the question-answering framework:

> Table 2 compares our QA-based approaches (ie, the GPT_QA_Soft_Both_ReRank and GPT_QA_Hard_Both_ReRank 2 rows) against other zero-shot baselines. “Both_ReRank” means both re-raking methods were used.

Table 2 (caption, header and the GPT_QA_Soft_Both_ReRank rows per category; cell values as in the XML):

> Table 2. Overview and comparisons of model performances on 4 systematic review categories.

> Dataset | Papers | Models | L_Rel | MAP | R@5% | R@10% | R@20% | R@50% | WSS@95% | WSS@100%
> Prognosis: GPT_QA_Soft_Both_ReRank | 2373 | 0.430 | 0.400 | 0.653 | 0.800 | 0.984 | 0.543 | 0.289
> Qualitative: GPT_QA_Soft_Both_ReRank | 1682 | 0.159 | 0.505 | 0.600 | 0.673 | 0.978 | 0.576 | 0.507
> DTA: GPT_QA_Soft_Both_ReRank | 1136 | 0.315 | 0.438 | 0.593 | 0.766 | 0.941 | 0.556 | 0.506
> Intervention: GPT_QA_Soft_Both_ReRank | 801 | 0.450 | 0.526 | 0.697 | 0.816 | 0.959 | 0.600 | 0.526

Supplement (ocae166_supplementary_data.docx, retrieved 2026-12-03), Appendix C, title and first table (header and one row; "Composite ReRank" = Both_ReRank, whose per-review means equal Table 3):

> Appendix C: Table Containing the Metrics of all SRs
> Table 9: Scores for each SR topic in the Prognosis Category
> Topic | Models | L_Rel | MAP | R@5% | R@10% | R@20% | R@30% | R@50% | WSS@95 | WSS@100
> CD012661 | GPT QA Soft Composite ReRank | 2373 | 0.43 | 0.4 | 0.653 | 0.8 | 0.884 | 0.984 | 0.543 | 0.289
