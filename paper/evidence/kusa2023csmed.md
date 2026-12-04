# kusa2023csmed

Source: Kusa et al., NeurIPS 2023 Datasets and Benchmarks, arXiv:2311.12474 PDF (arxiv.org/pdf/2311.12474), full text: Abstract, Sections 4.1–4.3, 5.1–5.2, Tables 1–5, references. Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "Labelled screening decisions at the title and abstract level, the task we model, are scarce: public collections of them are few, and many are small~\citep{kusa2023csmed}." (Abstract: "many of the available datasets are either too small"; "few" = CSMeD consolidates nine publicly released collections, Table 1)
  - OBSOLETE 2026-11-30: methods data paragraph shortened (scarcity argument now in the introduction). Current text below.
- method.tex: "Final decisions, made after reading the full text, are plentiful: every Cochrane review publishes the studies it included and those it excluded at the full-text stage~\citep{kusa2023csmed}." (Section 4.2; "plentiful" is our own framing, backed by our 3,436 pretraining reviews, not by this source)
  - OBSOLETE 2026-11-30: methods data paragraph shortened (scarcity argument now in the introduction). Current text below.
- (planned) evaluation-landscape table in the paper
- related_work.tex: "CSMeD consolidates nine collections into 325 reviews and finds many existing datasets too small or affected by data leakage~\citep{kusa2023csmed}; the largest resource to date covers more than 8,600 reviews and 540,000 abstracts across 51 topic areas~\citep{chan2025comprehensive}."
- introduction.tex: "Decisions made at the title and abstract stage, the task we model, are published for few reviews, and many of these collections are small~\citep{kusa2023csmed}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "Cochrane reviews, by contrast, list the studies they included for thousands of reviews, but these are decisions made after reading the full text, so they only approximate the screening task~\citep{kusa2023csmed,chan2025comprehensive}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- methods.tex: "Title and abstract decisions are scarce, while the final decisions of Cochrane reviews, made after reading the full text, are plentiful~\citep{kusa2023csmed} (\S\ref{sec:intro})."
- introduction.tex: "Title and abstract decisions, the task we model, are published for few reviews~\citep{kusa2023csmed}."
- introduction.tex: "Cochrane reviews list the studies they included for thousands of reviews, but these are decisions made after reading the full text, so they only approximate the task~\citep{kusa2023csmed,chan2025comprehensive}."
- related_work.tex: "CSMeD consolidates nine collections into 325 reviews and finds many existing datasets too small or affected by data leakage~\citep{kusa2023csmed}."
- (2026-12-04, duplicate citations removed, user) intro.tex: second citation in the paragraph removed; "so they only approximate abstract-level ones~\citep{chan2025comprehensive}" now rests on chan2025comprehensive alone, kusa2023csmed stays on "are scarce" in the same paragraph.

## Excerpts (verbatim)

Abstract:

> In this paper, we analyse the citation screening evaluation datasets, revealing that many of the available datasets are either too small, suffer from data leakage or have limited applicability to systems treating automated literature screening as a classification task, as opposed to, for example, a retrieval or question-answering task. To address these challenges, we introduce CSMeD, a meta-dataset consolidating nine publicly released collections, providing unified access to 325 SLRs from the fields of medicine and computer science.

Section 1, Introduction (p. 2):

> In addition, the limited applicability of older datasets arises from their small size and lack of crucial metadata, restricting their use to classification tasks. Finally, data leakage and dataset overlap is another issue, with some SLRs present in multiple collections.

Section 6, Discussion:

> Our analysis revealed limitations such as small size and data leakage issues.

## Evaluation datasets and metrics (verbatim)

Abstract:

> To address these challenges, we introduce CSMeD, a meta-dataset consolidating nine publicly released collections, providing unified access to 325 SLRs from the fields of medicine and computer science.

Section 4.1, Table 1 caption and rows:

> Table 1: A list of source citation screening datasets included in the CSMeD. The first four datasets contain non-Cochrane SLRs, whereas the other five are based on Cochrane reviews. ‘Avg. ratio of included’ column presents ratio of included publication from the title and abstract screening stage, ‘Avg. size’ refers to averaged across SLRs document count in the dataset.

> [11] 15 Drug 1,249 7.7% — —
> [80] 3 Clinical 3,456 7.9% — —
> [27] 5 Mixed 19,271 4.6% — —
> [22] 7 Comp. Science 340 11.7% B —
> [69] 93/176 ‡ Clinical 1,159 1.2% A ✓
> [30] 50 DTA 5,339 4.4% B ✓
> [31] 30 DTA 7,283 4.7% B ✓
> [32] 49 Mixed 2,659 8.9% B ✓
> [2] 25 Clinical 4,402 0.4% C ✓
> Total 360 † 3,471 4.4%

References for the Table 1 sources (first line of each entry):

> [2] Amal Alharbi and Mark Stevenson. A dataset of systematic review updates.
> [11] A. M. Cohen, W. R. Hersh, K. Peterson, and Po Yin Yen. Reducing workload in systematic review preparation using automated citation classification.
> [22] Abdelhakim Hannousse and Salima Yahiouche. A semi-automatic document screening system for computer science systematic reviews.
> [27] Brian E. Howard, Jason Phillips, Kyle Miller, Arpit Tandon, Deepak Mav, Mihir R. Shah, Stephanie Holmgren, Katherine E. Pelch, Vickie Walker, Andrew A. Rooney, Malcolm Macleod, Ruchir R. Shah, and Kristina Thayer. SWIFT-Review: A text-mining workbench for systematic review.
> [30] Evangelos Kanoulas, Dan Li, Leif Azzopardi, and Rene Spijker. CLEF 2017 technologically assisted reviews in empirical medicine overview.
> [31] Evangelos Kanoulas, Dan Li, Leif Azzopardi, and Rene Spijker. CLEF 2018 technologically assisted reviews in empirical medicine overview.
> [32] Evangelos Kanoulas, Dan Li, Leif Azzopardi, and Rene Spijker. CLEF 2019 Technology Assisted Reviews in Empirical Medicine Overview.
> [69] Harrisen Scells, Guido Zuccon, Bevan Koopman, Anthony Deacon, Leif Azzopardi, and Shlomo Geva. A test collection for evaluating retrieval of studies for inclusion in systematic reviews.
> [80] Byron C Wallace, Thomas A Trikalinos, Joseph Lau, Carla Brodley, and Christopher H Schmid. Semi-automated screening of biomedical citations for systematic reviews.

Section 4.2 (label level of the Cochrane expansion):

> Cochrane reports a list of included and excluded publications at the full text screening stage (this can be treated as approximately all included publications during the title and abstract screening stage).

Table 2 (rows) and Section 4.2:

> CSMED-TRAIN -BASIC 30 128,438 7,958 4,281 9.6% 229
> CSMED-TRAIN -COCHRANE 195 372,422 7,589 1,910 21.9% 180
> CSMED-DEV-COCHRANE 100 229,376 4,365 2,294 20.8% 201
> CSMED-ALL 325 730,236 19,912 2,247 20.5% 195

> In total, the new expanded dataset consists of 295 unique Cochrane SLRs and 30 non-Cochrane SLRs. The entire set of basic SLRs is designated for training. From the Cochrane reviews, we randomly selected 195 to the training split and the remaining 100 to the development split. We abstain from designating a test split because CSMeD aggregates existing datasets.

Section 4.3 Baseline experiments:

> We evaluate two models in a zero-shot setting: the traditional BM25 ranking function and the MiniLM-L6-v28 Transformer-based model implemented in the retriv Python package [6]. Predictions are run on the CSMeD-DEV-COCHRANE split, and we test three different input representations using the following sections from the SLR protocol: (1) title, (2) abstract, and (3) eligibility criteria section. We evaluate models using nDCG@10, MAP, Recall at rank k with k in {10, 50, 100} (R@k). Additionally, we compute three measures specifically designed for the task of CS: True Negative Rate at 95% Recall (TNR@95%) [40, 41], normalised Precision at 95% Recall (nP@95%) [41], and average position at which the last relevant item is found [30, 31, 32], calculated as a percentage of the dataset size, where a lower value indicates better performance (Last Rel).

Table 3 caption and header:

> Table 3: Baseline results on CSMeD-DEV-COCHRANE dataset. Bold values indicate best score.
> Model Representation TNR@95% nP@95% Last Rel NDCG@10 MAP R@10 R@50 R@100

Section 5.1 (CSMeD-FT, full-text screening):

> We establish canonical splits considering the timestamps, such that the newest reviews belong to the test set. Specifically, we select 31 Cochrane reviews published in the last year (between 01/06/2022 and 31/05/2023) to create a test set, another 60 reviews (mentioned in Nussbaumer-Streit et al. [56]) for the development set, and 176 reviews (listed by Scells et al. [69]) as the training set. Filtering out reviews with no associated available full text publications results in 148/36/29 reviews in train/dev/test splits.

Table 4 caption and rows:

> Table 4: Details of the CSMeD-FT dataset. Column ‘#docs’ refers to the total number of documents included in the dataset and ‘#included’ mentions number of included documents on the full text step.
> CSMED-FT-TEST 29 636 278 43.7% 4,957 2,318
> CSMED-FT-TEST-SMALL 16 50 22 44.0% 5,042 2,354

Section 5.2 (full-text experiment):

> We fine-tune the open-domain Longformer and BigBird, and domain-specific models pre-trained on clinical data: Clinical-BigBird and ClinicalLongformer. For zero-shot evaluation, we select GPT-3.5-turbo-0301, GPT-4-8k and GPT-3.5-turbo-16k accessed via OpenAI API.

> We fine-tune the Transformer models on CSMeD-FT-TRAIN for four epochs and run evaluation on CSMeD-FT-DEV. Due to the budget limitation, for the GPT-4-8k model, we run the evaluation only on CSMeD-FT-TEST-SMALL (see Appendix F for further details on experimental settings). Finally, we evaluate the models using macro-averaged Precision, Recall and F1-score measures.

Table 5 caption (start) and header:

> Table 5: Results of the full text screening experiment averaged over documents.
> CSMED-FT-TEST-SMALL CSMED-FT-TEST
> % incl. Precision Recall F1-score % incl. Precision Recall F1-score
