# thomas2021rct

Source: Thomas et al., J Clin Epidemiol 133:140-151, 2021, open-access full text (Europe PMC PMC8168828, fullTextXML): abstract, Sections 2.2-2.9, 3.1-3.2, Tables 2 and 3. Retrieved 2026-11-25. Excerpts for the Supports claims: Sections 1, 2.1 and 4.3.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- related_work.tex: "Screening a whole database instead has so far been done for one fixed question, whether a record reports a randomised trial~\citep{thomas2021rct,marshall2020trialstreamer}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: the Cochrane RCT classifier screens the stream of records retrieved by Cochrane's Centralised Search Service (sensitive searches of several databases) to populate CENTRAL, not a whole database; it does work across reviews rather than for one review.)
- related_work.tex: "Screening beyond a single review's search results has so far been done for one fixed question, whether a record reports a randomised trial~\citep{thomas2021rct,marshall2020trialstreamer}."
  - OBSOLETE 2026-11-30: paragraph "Search without a Boolean query" dropped; sentence reworded and moved, current text below.
- related_work.tex (\paragraph{Neural screening models}): "Screening outside a review's search has so far answered one fixed question, whether a record reports a randomised trial~\citep{thomas2021rct,marshall2020trialstreamer}."
  - OBSOLETE 2026-11-30: sentence dropped (user: RCT classification is a different task). Still cited in the landscape table.


## Excerpts (verbatim)

Section 2.1, Cochrane Evidence Pipeline workflow:

> To populate CENTRAL, Cochrane regularly searches a range of online resources (e.g., biomedical literature databases) through the “Centralised Search Service,” which is described elsewhere [12]. Abstracts of these candidate articles (of which the majority are not RCTs) are “fed” into the top of the Pipeline. (The scope and detail of these searches is described here: https://www.cochranelibrary.com/central/central-creation). The machine learning classifier (described in this article) is used to filter out records that are highly unlikely to be an RCT study report. The remaining articles are then handed over to the Cochrane Crowd, which filters out all further records that do not report an RCT [13].

Section 1, Introduction:

> To date, most automation approaches operate at the level of individual reviews [8,9], rather than addressing structural deficiencies in research curation [10]. This paper describes an important component in an alternative approach, which aims to improve the efficiency of study identification across multiple systematic reviews of RCTs.

Section 4.3, Next steps: the “Screen4Me” service:

> Given that the RCT classifier and Cochrane Crowd have already classified more than 800,000 study records (and increasing by >10,000 per month)

## Evaluation datasets and metrics (verbatim)

Abstract, Methods:

> A machine learning classifier for retrieving randomized controlled trials (RCTs) was developed (the “Cochrane RCT Classifier”), with the algorithm trained using a data set of title–abstract records from Embase, manually labeled by the Cochrane Crowd. The classifier was then calibrated using a further data set of similar records manually labeled by the Clinical Hedges team, aiming for 99% recall. Finally, the recall of the calibrated classifier was evaluated using records of RCTs included in Cochrane Reviews that had abstracts of sufficient length to allow machine classification.

Abstract, Results:

> A classification threshold was set using 49,025 calibration records (1,587 of which reported RCTs), and our bootstrap validation found the classifier had recall of 0.99 (95% confidence interval 0.98–0.99) and precision of 0.08 (95% confidence interval 0.06–0.12) in this data set. The final, calibrated RCT classifier correctly retrieved 43,783 (99.5%) of 44,007 RCTs included in Cochrane Reviews but missed 224 (0.5%).

Section 2.3, Training data:

> The data set used to train the classifier comprises a corpus of 280,620 title–abstract records retrieved from Embase using a highly sensitive search for RCT (https://www.cochranelibrary.com/central/central-creation).

> Next, each record in the training data set was labeled by Cochrane Crowd members according to whether it reported an RCT (n = 20,454) or not (n = 260,166).

Section 2.4, Calibration data:

> Clinical Hedges data set (Fig. 2) was built during 2000 and 2001 for the purposes of testing and validating sensitive search filters for RCTs [15].

> Three records from this data set were no longer available in PubMed, so our final calibration data set comprised 49,025 PubMed title–abstract records, of which 1,587 reported an RCT (and the remaining 47,438 did not report an RCT).

> the Clinical Hedges Team's assessments were based on full-text reports, and there is no indication in some of the corresponding titles and abstracts that they actually report an RCT. We used this data set to identify the threshold for achieving 99% recall and thereby calibrate our classifier, and we also present results concerning the precision with which these records can be identified.

Section 2.5, Validation data:

> This validation data set (“Cochrane Included Studies” in Fig. 2) comprises title and abstract records of all study reports included in Cochrane Reviews in which eligible study designs are restricted to “RCTs only,” published up to April 2017. The data set comprises 94,305 records of 58,283 included studies across 4,296 Cochrane Reviews.

Section 2.7 (model):

> We therefore selected an ensemble of two SVM variants for use in the study (see Fig. 2).

> To achieve this, we calibrated the ensemble SVM scores on the Clinical Hedges data set using a logistic regression model (known as Platt scaling) [18].

Section 2.9 (metrics):

> In this article, we use the conventional information retrieval terminology recall and precision, which are synonymous with sensitivity and positive predictive value, respectively.

> We evaluate the quality of the probabilities via a calibration plot and by calculation of the Brier score and C statistics [20].

> As the Cochrane Reviews we examined contain only RCTs (and the non-RCTs excluded during searches are not usually comprehensively recorded), we were not able to calculate precision on the Cochrane Reviews dataset and report recall only.

> We present absolute values of the total number of eligible studies “lost” to Cochrane Reviews.

Section 3.1 (workload):

> Setting the classifier at this level of recall resulted in 58% of records in this data set being automatically discarded as highly unlikely to be reporting a randomized trial.

Table 2 (caption and header):

> Table 2 Bootstrap estimates of model performance on Clinical Hedges data set, with 95% confidence intervals
> Validation precision | Validation recall | Validation specificity | C statistic | Brier score

Table 3 (caption and header):

> Table 3 Number of included studies in Cochrane Reviews classified as RCTs
> RCTS correctly identified by the classifier (recall) | RCTS not identified by the classifier
> All studies (N = 58,283) | 54,683 (93.8%) | 3,600 (6.2%)
> Studies with sufficient information for machine classification (N = 44,007 studies) | 43,783 (99.5%) | 224 (0.5%)

Discussion (reviews affected):

> Although our results indicated that 0.5% of studies could have been “lost” to Cochrane Reviews if authors had used this classifier (affecting 178 reviews, leaving 4,118 reviews unaffected),
