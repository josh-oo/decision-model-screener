# cohen2006reducing

Source: Cohen, Hersh, Peterson, Yen, JAMIA 13(2):206-219, 2006, full text (PMC1447545; PMC article page as archived by the Wayback Machine on 2022-01-20, since pmc.ncbi.nlm.nih.gov and the publisher page block automated access): abstract, Methods (Building the Text Collections, Classifier System, Evaluating the Classifier), Results, Tables 1, 3, 6. Retrieved 2026-11-25. Excerpts for the Supports claims: title, abstract (Objective) and Conclusions.

## Supports (our text)

- evaluation.tex: "work saved over sampling at 95\% recall (WSS@95\%)~\citep{cohen2006reducing}"
- evaluation.tex (2026-12-08): "We compute three metrics per review and macro-average them over reviews: MAP and work saved over sampling (WSS@95\%)~\citep{cohen2006reducing}, both official measures of CLEF TAR 2019, and TNR@95\%, which LGAR~\citep{jaumann2025lgar} adds on this benchmark." WSS as defined by Cohen et al.
- (planned) evaluation-landscape table in the paper
- introduction.tex: "Automating it has been studied for two decades, as citation classification~\citep{cohen2006reducing}, active learning~\citep{cormack2014evaluation,vandeschoot2021asreview} and ranking on shared benchmarks~\citep{kanoulas2019clef,wang2022neural}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- related_work.tex: "Collections for classification-style screening include the drug-class reviews of \citet{cohen2006reducing} and SYNERGY~\citep{debruin2023synergy}."
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.
- evaluation.tex: "Per review we compute mean average precision (MAP), the recall after reading the top 10\% of records (R@10\%), work saved over sampling at 95\% recall (WSS@95\%)~\citep{cohen2006reducing}, and the true negative rate at 95\% recall (TNR@95\%), and we macro-average over reviews."
- introduction.tex: "Automating it has been studied for two decades, as citation classification~\citep{cohen2006reducing}, active learning, first evaluated for legal e-discovery~\citep{cormack2014evaluation} and then for systematic reviews~\citep{vandeschoot2021asreview}, and ranking on shared benchmarks~\citep{kanoulas2019clef,wang2022neural}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "Other collections are smaller or record only the final decision: the drug-class collection of \citet{cohen2006reducing} has 15 reviews, SYNERGY~\citep{debruin2023synergy} has 26, and its extension SYNERGY+ has 119 datasets from four research domains, more than half of which record only which studies were included after full-text reading~\citep{vanderkuil2026synergyplus}."
- evaluation.tex (2026-12-01, R@10% dropped): "work saved over sampling (WSS@95\%)~\citep{cohen2006reducing} is the share of records left unread, minus the 5\% that random reading would also save" (excerpts: "work saved over and above the work saved by simple sampling", recall fixed at 0.95).

- appendix.tex (app:synergy, 2026-12-03): "We compute WSS@95\% for every system as \citet{cohen2006reducing} define it and as in the rest of this paper: the share of all records left unread once 95\% of all includes are found, minus 5\%." and "Their paper cites \citet{cohen2006reducing} for the measure" (excerpts: "work saved over and above the work saved by simple sampling", "N is the total number of samples in the test set", recall fixed at 0.95; recall over TP and FN, i.e. all positives; the equations themselves are images in the PMC version)
- (2026-12-04, duplicate citations removed, user) appendix.tex (SYNERGY+): second citation replaced: "Their paper cites the same source for the measure".

## Excerpts (verbatim)

Title:

> Reducing Workload in Systematic Review Preparation Using Automated Citation Classification

Abstract, Objective:

> Objective: To determine whether automated classification of document citations can be useful in reducing the time spent by experts reviewing journal articles for inclusion in updating systematic reviews of drug class efficacy for treatment of disease.

Conclusions, last paragraph:

> Therefore, we are publicly releasing the text collection and data set built and used in this work.

## Evaluation datasets and metrics (verbatim)

Abstract, Design and Measurements:

> Design: A test collection was built using the annotated reference files from 15 systematic drug class reviews. A voting perceptron-based automated citation classification system was constructed to classify each article as containing high-quality, drug class–specific evidence or not. Cross-validation experiments were performed to evaluate performance.
> Measurements: Precision, recall, and F-measure were evaluated at a range of sample weightings. Work saved over sampling at 95% recall was used as the measure of value to the review process.

Methods, opening paragraph:

> In the first phase, we built test collections for each of 15 review topics. In the second phase, we trained a machine learning–based classifier on the test collections. In the final phase, we evaluated the approach on each of the review topics.

Methods, Building the Text Collections:

> The initial data set consisted of 15 EndNote (http://www.endnote.com/) reference files with annotations (in the user-defined fields) made available to the investigators by the EPC.

> We decided to use the TREC 2004 Genomics Track document corpus, a general MEDLINE subset that has been widely used in other experimental systems. The corpus consists of all MEDLINE records (not just genomics records, as might be inferred from the name) for the years 1994 through the end of 2003. Using this document corpus allows straightforward replicability of our results and allows other research groups to directly compare their results with our own.

Methods, Building the Text Collections (label level):

> In this study, we sought to distinguish articles included at the abstract and full text levels from all excluded ones; however, we chose to preserve the information provided in the exclusion reason codes for use in future work.

> Note that even though the data set will only include citations and not full text articles, the expert EPC reviewers had access to the full text articles and made their triage decisions in two stages, the first based on the abstract and the second based on the full text article. It is this final triage decision that we would like to predict using a machine-learning algorithm using only the information contained within the article citation.

Table 3 (caption and header):

> Table 3. Descriptive Statistics on the Number of Citations for Each Study
> Drug Review Name | No. of Citations and Articles Reviewed by EPC | No. of Citations Included in Test Collection | % Retained in Test Collection | % Retained Included in EPC Review

Methods, Classifier System:

> We have previously had success in classifying document collections with highly asymmetric positive and negative sample frequency (e.g., a small number of positives in a collection with a large number of negatives) using a variation of the voting perceptron classifier first proposed by Freund and Schapire.

Methods, Evaluating the Classifier:

> We wanted to evaluate how our classifier approach performs on identifying new articles for inclusion in future updates of the drug evidence reviews. In order to do that, we needed to decide on an appropriate metric as well as optimize the normalized FNLR weight w for each drug review. To make the most efficient use of the data sets and to get the best estimate of system performance on future data, we chose to use 5 × 2 cross-validation.

> Precision and recall are commonly combined into a weighted harmonic mean called F-measure, usually weighting both components equally and defined as 2*P*R/(P + R).
> However, neither precision, recall, nor F-measure captures what we were interested in measuring for this task.

> Rather than simply reporting the highest precision obtained at a recall at or above 0.95, we chose to use as our metric a measure of the work saved at a recall fixed at 0.95. We define the work saved as the percentage of papers that meet the original search criteria that the reviewers do not have to read (because they have been screened out by the classifier).

> Therefore, we measure the work saved over and above the work saved by simple sampling for a given level of recall. We define the work saved over sampling (WSS) as:

> For the present work, we have fixed recall at 0.95 and therefore work saved over sampling at 95% recall (WSS@95%) is

Results:

> The results of our cross-validation experiments are presented in ▶. Precision, recall, F-measure, FNLR, and WSS for each drug review at eight different values of the parameter w, from 0.25 to 8.00 are shown.

Table 6 (caption and header):

> Table 6. Results of 5 × 2 Cross-validation on Data Set for Each Drug Review
> Drug Review | WSS@95% | w | FNLR | P | R | F | WSS

Methods, Evaluating the Classifier, the sentence after equation (4) (PMC1447545 as archived by the Wayback Machine, 2022; retrieved 2026-12-03; equations (4) and (5) are images):

> where TP is the number of true positives identified by the classifier, TN is the number of true negatives identified by the classifier, FN is the number of false negatives identified by the classifier, R is recall and N is the total number of samples in the test set.
