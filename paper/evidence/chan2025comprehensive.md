# chan2025comprehensive

Source: Chan et al., Research Synthesis Methods 16(2) 2025, abstract (Crossref). Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "\citet{chan2025comprehensive} train a small language model on screening labels from more than 8{,}600 Cochrane reviews."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- related_work.tex: "the largest resource to date covers more than 8,600 reviews and 540,000 abstracts across 51 topic areas~\citep{chan2025comprehensive}."
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.
- (planned) evaluation-landscape table in the paper
- related_work.tex: "CSMeD consolidates nine collections into 325 reviews and finds many existing datasets too small or affected by data leakage~\citep{kusa2023csmed}; the largest resource to date covers more than 8,600 reviews and 540,000 abstracts across 51 topic areas~\citep{chan2025comprehensive}."
- method.tex: "Bio-SIEVE instruction-tunes LLMs on include and exclude decisions of Cochrane reviews~\citep{robinson2023biosieve}, and \citet{chan2025comprehensive} train a small language model on screening labels from more than 8{,}600 Cochrane reviews."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- related_work.tex: "\citet{chan2025comprehensive} train a small language model on their Cochrane-derived labels"
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- introduction.tex: "Cochrane reviews, by contrast, list the studies they included for thousands of reviews, but these are decisions made after reading the full text, so they only approximate the screening task~\citep{kusa2023csmed,chan2025comprehensive}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "Bio-SIEVE and \citet{chan2025comprehensive} train screening models on such Cochrane-derived labels~\citep{robinson2023biosieve}; active learning instead uses a few labels of the review being screened~\citep{vandeschoot2021asreview}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "Cochrane reviews list the studies they included for thousands of reviews, but these are decisions made after reading the full text, so they only approximate the task~\citep{kusa2023csmed,chan2025comprehensive}."
- related_work.tex: "Collections with more reviews take their labels from the reference lists of Cochrane reviews: \citet{scells2017collection} derive 94 topics this way, and \citet{chan2025comprehensive} more than 8,600 reviews."
- related_work.tex: "These lists hold the studies included and excluded after reading the full text, so they only approximate the decisions made at the title and abstract stage~\citep{chan2025comprehensive}."
- related_work.tex: "Few studies train screening models on other reviews: Bio-SIEVE instruction-tunes 7B models on Cochrane decisions~\citep{robinson2023biosieve}, \citet{chan2025comprehensive} train a small model on Cochrane reference lists, and CARF learns from expert feedback~\citep{agarwal2026carf}."
- (2026-12-04, duplicate citations removed, user) intro.tex: "Cochrane reviews list the studies they included for thousands of reviews, but these are content-level decisions, so they only approximate abstract-level ones~\citep{chan2025comprehensive}." (kusa2023csmed dropped from this citation as a duplicate in the paragraph; chan excerpt "only approximate").
- (2026-12-11) latex/sections/related_work.tex: "\citet{chan2025comprehensive} evaluate on test sets they compiled themselves" (Section 2.1 below: held-out reviews of their own dataset and 22 reviews whose search they simulated).

## Excerpts (verbatim)

Abstract:

> This study presents two systematic review datasets compiled from more than 8600 systematic reviews and more than 540000 abstracts covering 51 research topic areas in health and medical research. These datasets are the largest of their kinds to date. We demonstrate their utility in training and evaluating language models for title and abstract screening.

Abstract:

> We demonstrated that a small language model trained on this dataset with additional metadata has excellent performance with an average recall above 95% and specificity over 70% across a wide range of review topic areas.

## Evaluation datasets and metrics (verbatim)

Source of this section: full text, Europe PMC PMC12527522 (JATS XML of the open-access article, CC BY), sections 2.1,
2.3, 3 and Tables 1-4. Retrieved 2026-11-25.

2.1 Dataset preparation:

> A total of 8608 reviews and 544157 titles and abstracts were included in our dataset. It should be noted that the set of included, excluded and additional studies only approximate the set of publications that were included in the evidence synthesis, publications that passed through human title and abstract screening but excluded during full-text screening, and publications that were excluded during the title and abstract screening, respectively.

> For our machine learning experiments, we split our dataset into 5 subsets. We withhold all reviews on the topic of heart and HIV as two test sets (Nreview = 205 and Nreview = 100, respectively). These two test sets allow evaluation of model performance on out-of-domain topic areas. For the remaining reviews, we randomly select 90% as the training set (Nreview = 7458). For the remaining 10%, we randomly split it into a validation set (5%; Nreview = 419) and a test set (5%; Nreview = 426).

> However, the disadvantage of using the Cochrane dataset is that it inflates the false-positive rate (false-negative rate was unaffected) during model evaluation. To evaluate the screening performance in actual systematic review, we compiled an additional test set by simulating the searching and screening process of 22 systematic reviews published in the Cochrane Library between 15 December 2023 and 15 May 2024. To do this, we followed the search strategies of these reviews to construct the set of initial publications for each review.

> The two datasets are available at https://data.mendeley.com/datasets/7sgmg89zb6/1 (DOI:10.17632/7sgmg89zb6.1).

2.2 Models:

> Both types of models are developed based on the Siamese Network using BioBERT20,21 (Figure 1), a pre-trained language model based on BERT (Bidirectional Encoder Representations from Transformer22) specifically optimised for biomedical text.

2.3 Evaluation metrics:

> There are two key evaluation metrics, false-positive rate and false-negative rate. False-positive rate is the percentage of publications that were eventually excluded in a systematic review but were determined as included by the model; false-negative rate is the percentage of publications that were eventually included in a systematic review but were determined as excluded by the model. We conduct two levels of analyses, publication level and review level. For publication-level analysis, we calculate the overall rate of false-negative and -positive rates across all publications for different models. Based on this analysis, we determine the optimal model (relevance model trained with title, background, objectives and selection criteria as the query; see Results section) for further review-level analysis. For review-level analysis, we calculate Precision@1, Precision@3 and Precision@5, the mean false-negative and false-positive rates across reviews, and the proportion of reviews that achieve total recall and 95% recall, respectively (0% and 5% false-negative). Precision@1, 3 and 5 are the proportion of 'included' publications in the top ranked 1, 3 and 5 publications based on relevance.

3 Results:

> Test of proportion was conducted to compare the sensitivity and specificity across models.

> Supplementary Figure 1 and 2 show the receiver operating characteristics curve (ROC curve) from the relevant models with and without background, and the area under the curve from the model with background was all higher than the corresponding models without

Table captions (Tables 2-4):

> Table 2 Model performance of the 4 models. False negatives are bold and false positives are underlined

> Table 3 Review-level analysis on the relevance model

> Table 4 Descriptive statistics of a small systematic review data by simulating manual search

Table 3 header (column labels):

> False negative | Total recall | 95% recall | False positive | Precision@1 | Precision@3 | Precision@5 | Mean | SD | % | % | Mean | SD

Table 4 rows (Analysis results):

> False-positive rate (specificity) | Mean | 29.06% (70.94%) | Median | 26.88% (73.12%) | Min | 3.48% (96.52%) | Max | 77.94% (22.06%) | Maximum false-negative rate | 30.82% | Number of reviews with total recall | 16 (out of 22; 72.73%) | Number of reviews with 95% recall | 19 (out of 22; 86.36%)

3 Results (per-review figures):

> Figures 2 and 3 show the false-negative and -positive rates for each review, respectively.
