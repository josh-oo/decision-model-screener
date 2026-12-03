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
