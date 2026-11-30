# cohen2009crosstopic

Source: Cohen et al., JAMIA 16(5) 2009, structured abstract (Europe PMC, PMC2744720). Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "for screening, data from other reviews have been used to rank the records of a new one since \citet{cohen2009crosstopic}."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- (planned) evaluation-landscape table in the paper
- method.tex: "Training first on a larger, related labelled task and then on the target task improves pretrained models, and most when the target data are small~\citep{phang2018stilts, pruksachatkun2020intermediate}; for screening, data from other reviews have been used to rank the records of a new one since \citet{cohen2009crosstopic}."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- related_work.tex: "Few studies train models for screening, although data from other reviews have been used to rank the records of a new one since \citet{cohen2009crosstopic}."
  - OBSOLETE 2026-11-30: removed from related work (merged into "Neural screening models"); current text below.


## Excerpts (verbatim)

Abstract, Objective:

> This work investigates whether a topic-specific automated document ranking system for SRs can be improved using a hybrid approach, combining topic-specific training data with data from other SR topics.

Abstract, Design:

> This approach was compared to both a baseline system, which used only topic-specific training data, and to a system using only the nontopic data sampled from the remaining topics.

Abstract, Results:

> On average, the hybrid system improved mean AUC over the baseline system by 20%, when topic-specific training data were scarce.

## Evaluation datasets and metrics (verbatim)

Source for this section: full text (PMC2744720; PMC article page as archived by the Wayback Machine in 2022, since pmc.ncbi.nlm.nih.gov and the publisher page block automated access): abstract, Methods (Data Corpus, Initial Cross-Topic Analysis, reversed cross-validation), Results, Tables 1, 3, 4, 5. Retrieved 2026-11-25.

Abstract, Design and Measurements:

> A test collection was built using annotated reference files from 24 systematic drug class reviews. A support vector machine learning algorithm was evaluated with cross-validation, using seven different fractions of topic-specific training data in combination with samples from the other 23 topics. This approach was compared to both a baseline system, which used only topic-specific training data, and to a system using only the nontopic data sampled from the remaining topics.

> Mean area under the receiver-operating curve (AUC) was used as the measure of comparison.

Abstract, Objective:

> Machine learning systems can be an aid to experts performing systematic reviews (SRs) by automatically ranking journal articles for work-prioritization.

Methods, Data Corpus (label level):

> In all the experiments described here, the corpus used is based on SR inclusion/exclusion judgments collected by the expert reviewers of the Oregon Evidence-based Practice Center for the Drug Effectiveness Review Project (DERP), during the process of performing initial SRs, and SR updates, on 24 separate topics.

> For a given article, reviewers base initial inclusion judgments on abstract-level information alone. Citations that are judged “excluded” after reviewing the abstract do not have the associated full-texts retrieved; these are considered excluded at the full text level as well. Those articles that are retrieved after abstract review are read in full, and subsequently given a final inclusion judgment.

> The topic ACEinhibitors has the greatest number of total samples (5,558), 2.5% of which are included in the final review.

Table 1 (caption and header):

> Table 1 Absolute and Relative Percentages of Included and Excluded Articles Across 24 Separate Review Topics, and Across the Collection as a Whole
> Topic | Included | %Included | Excluded | %Excluded | Total

Methods (model):

> Briefly, the system is support vector machine-based (SVM), 19 and uses one- and two-token n-grams from article titles and abstracts, along with the associated MeSH terms, as a feature set. We use the SVMLight implementation of the SVM algorithm, with a linear kernel and default settings.

> No feature selection is performed, and articles are ranked using the signed margin distance—the distance in front of, or behind, the SVM separating hyperplane.

> As in our prior research, AUC is computed using a varying cutoff parameter which is based on the margin distance.

Methods (reversed cross-validation):

> We used 2, 4, 8, 16, 32, 64, and 128 as the values for N, allowing us to measure the performance of our system using a range of training data—from 1/128th of the available data, up to one half of the available data (corresponding to a standard two-way cross-validation).

Results:

> ▶ shows the AUC in numeric form for all three systems across all levels of reverse cross-validation for each topic.

Table 3 (caption):

> Table 3 Mean AUC Performance Comparison of the Three Systems Studied on Each Individual Topic, at Each Level of Reverse Cross-Validation

Table 4 (caption and header):

> Table 4 Performance for Proposed Hybrid System Compared to the Baseline System of Training Only on the Available Topic-Specific Training Data. These Results are from the 128-Way Cross-Validation, Where Only 1/128th of the Topic-specific Data are Available for Training
> Topic | AUC
> Hybrid | Baseline | Delta | %Gain

Table 5 (caption):

> Table 5 Mean AUC Performance Comparison of the Three Systems Studied Averaged Across All Topics. Statistical Significance Shown for Pairs of Systems at the Different Amounts of Training Data Represented by Differing Levels of Reverse Cross-Validation. p Values Computed Using the Nonparametric Paired Wilcoxon Test, Comparing Pairs of System Performance on Each of the 24 SR Topics
