# madeyski2026llm4screenlit

Source: Madeyski, Kitchenham & Shepperd, Information and Software Technology 198 (2026) 108204; abstract of
arXiv:2511.12635v3 (arXiv API; journal_ref = the journal version). Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "A review of 29 LLM screening studies finds that only 10\% report the Matthews correlation coefficient and only 24\% a full confusion matrix~\citep{madeyski2026llm4screenlit}."
- related_work.tex: "Recommendations for evaluating LLM screening ask for designs that guard against leakage and include non-LLM baselines~\citep{madeyski2026llm4screenlit}."
  - OBSOLETE 2026-11-30: removed from related work (merged into "Neural screening models"); current text below.
- (planned) evaluation-landscape table in the paper
- discussion.tex: "It cannot fail to answer, as some generative models do~\citep{delgado2025transforming}, and evaluation guidelines then ask to count such records as includes~\citep{madeyski2026llm4screenlit}."
  - OBSOLETE 2026-12-14: moved to methods.tex (Decision model) with the Discussion rewrite; current text below.
- methods.tex (2026-12-14, moved from the Discussion): "It therefore cannot fail to answer, as some generative models do~\citep{delgado2025transforming}; evaluation guidelines ask to count such records as includes~\citep{madeyski2026llm4screenlit}." Same excerpts.
  - OBSOLETE 2026-12-14: sentence dropped the same day (user: "the fail to answer thing is not really interesting"); the work is no longer cited in the main text (only in the commented-out landscape table).
- discussion.tex: "Recommendations for evaluating LLM screening ask for designs that guard against leakage and for non-LLM baselines~\citep{madeyski2026llm4screenlit}."
- (2026-12-04, duplicate citations removed, user) discussion.tex: citation kept in "Probabilities and stopping"; "Comparing screening systems" now says "The same guidelines ask for designs that guard against leakage and for non-LLM baselines." (no second citation).
- (2026-12-11) OBSOLETE: the Discussion paragraph "Comparing screening systems" ("The same guidelines ask for ...") was cut (commented out); the citation in "Probabilities and stopping" stays.

## Excerpts (verbatim)

Abstract, Objective:

> We develop and justify LLM4SCREENLIT-practical recommendations for researchers conducting LLM-screening evaluations and for editors and reviewers assessing such studies-differentiated by study type (retrospective benchmarking vs deployment for a specific SR).

Abstract, Conclusions:

> Conclusions: SR-screening evaluations should prioritize Lost Evidence and use cost-sensitive WMCC alongside MCC for ranking. Reporting must include the full confusion matrix and treat unclassifiable outputs as positives requiring human review. Designs should be leakage-aware, with non-LLM baselines when the study aims to inform SR practice and labels are available.

## Evaluation datasets and metrics (verbatim)

Source of this section: full text, arXiv:2511.12635v3 PDF (= Information and Software Technology 198 (2026) 108204,
journal layout): abstract, sections 1, 2.3, 3, 3.1, 3.3-3.4, Tables 1-5. Line-break hyphens of the PDF extraction
removed. Retrieved 2026-11-25.

### Own analyses (datasets and metrics)

Abstract, Method:

> Using Delgado-Chaves et al. (2025), an 18-LLM benchmark across three biomedical SRs, as a motivating example, we reviewed 28 additional papers and extracted their reported metrics. We propose a Weighted Matthews Correlation Coefficient (WMCC) that integrates MCC's chance-correction with asymmetric misclassification costs, and validated it on three software-engineering (SE) reanalyses (Felizardo et al. 2024; Syriani et al. 2024; Huotala et al. 2025), the largest covering 9 LLMs × 24 SE secondary studies (34,528 articles).

1. Introduction:

> Delgado-Chaves et al. [7] (hereafter referred to as DC+) recently evaluated 18 LLMs for screening studies in three SRs covering physiotherapy, neurology, and digital health topics (hereafter referred to as SR-I, SR-II, and SR-III), comparing selections with human reviewers and using confusion matrix metrics.

Table 1 caption and row labels:

> Performance metrics for four of the LLMs used in SR-I, revealing problems with using Accuracy and other non-chance adjusted metrics, and ignoring relative costs.

> True Negatives (TNs) [...] False Negatives (FNs) [...] True Positives (TPs) [...] False Positives (FPs) [...] Total Articles (N*) [...] Evidence Lost [...] Accuracy [...] MCC [...] Weighted MCC (WMCC)** [...] Precision [...] Recall [...] Specificity [...] F1 [...] Cost

(The "[...]" mark omitted per-model numbers between the row labels of Table 1.)

2.2. The critical importance of lost evidence:

> Recall, also referred to as Sensitivity (the proportion of relevant studies identified), and Lost Evidence (1-Recall) are therefore fundamental performance metrics.

Table 3 caption:

> SE-specific worked example: reanalysis of ChatGPT-4 screening results from Felizardo et al. [4] (ESEM'24) on two SE SLRs (using Felizardo et al.'s original dataset names). Confusion-matrix counts are taken verbatim from [4]; MCC and WMCC (𝑤 = 10) are computed by us.

Table 3 header:

> SLR Threshold Confusion matrix N Acc Recall Lost Ev. MCC WMCC

3.4, Syriani et al. reanalysis:

> Syriani et al. [6] report Recall, Specificity, and the number of included/excluded papers for each of five SE datasets (see their Table 1).

Table 4 caption (start) and header:

> Reanalysis of Syriani et al. [6]: ChatGPT (API model GPT-3.5-turbo-0613; best prompt per dataset) vs. best non-LLM baseline on five SE datasets.

> Dataset Classifier Confusion matrix Lost Ev. MCC WMCC

3.4, SESR-Eval reanalysis:

> To test whether the patterns observed with Felizardo's four configurations and Syriani's five datasets generalise, we computed MCC and WMCC(𝑤 = 10) for all 216 LLM×study cells (9 LLMs × 24 secondary studies) from the SESR-Eval replication package [2].

Table 5 caption (start):

> SESR-Eval reanalysis: Accuracy, MCC, and WMCC (𝑤 = 10) each select a different "best" LLM on the same 9695-article SE secondary study (515 included, 9180 excluded).

3.4, Contamination-risk sensitivity analysis:

> As an orthogonal check, we reran the analyses on the complete confusion matrices from DC+ [7] (18 LLMs × 3 biomedical SRs; SI Figs. S1–S3)

4. Discussion and conclusions:

> While MCC and WMCC summarise performance at a single operating point, we acknowledge that reporting performance across multiple operating points would strengthen evaluation studies when continuous LLM outputs (e.g., confidence scores) are available. In such cases, researchers could report Lost Evidence–workload curves, decision curve analysis, or performance at multiple Lost Evidence levels to help practitioners understand the Lost Evidence–workload trade-off. The specific levels should be determined by the domain and SR type. However, most current LLM screening studies use binary prompts (include/exclude) that naturally produce single operating points rather than tunable thresholds.

### Findings on the metrics reported by the 29 reviewed papers

Abstract, Results:

> Across the 29 papers, only 10% reported MCC, only 24% reported full confusion matrices, and none of the five papers claiming workload savings priced false-negative cost.

3. Current LLM literature screening evaluation practices:

> To assess whether the performance metric problems in the DC+ paper were representative of current research practice, we also reviewed 28 additional papers on literature screening, including any supplementary materials (see Table 2).

> 1. The column labelled Performance Metrics, identifies the metrics reported in each paper, excluding simple confusion metric counts. The performance metrics referred to by shortened labels are Acc (Accuracy or Correctness), BalAcc (Balanced Accuracy), Rec (Recall or Sensitivity), Spec (specificity), Prec (Precision), NegPred (Negative Prediction), RecInc (Sensitivity Included), RecExc (Sensitivity Excluded, Pos (Positive), RecAT% (Recall at % checked from an ordered list), Neg (Negative), Null (Number of null or otherwise invalid outcomes), PropMissed (Proportion Missed). The term WS was used to refer to some form of work saved metric irrespective of the specific term used by the authors. In addition, Akinseloyin et al. [25] investigated prioritising papers in terms of relevance, rather than classifying them. They used metrics appropriate to that task, but did not fully define them. Their Recall statistics and Work saved statistics were calculated relative to the percentage of prioritised papers evaluated.

> 2. The seven papers that reported confusion metric counts or percentages (in the paper itself or in supplementary material from which counts can be reconstructed) are identified in the column labelled CM.

3.1. Review results:

> 1. Limited MCC adoption: Only 3 papers (10% of the sample) employed MCC, including DC+ and the two papers by Syriani et al. [5,6], despite MCC's advantages for handling imbalanced datasets common in systematic review screening. However, Syriani et al. rescaled MCC from its standard [−1, 1] range to [0, 1], which may complicate cross-study comparisons.

> 2. Insufficient confusion matrix reporting: After searching not only the papers but also any reported supplementary material, we found only 7 papers reported complete confusion matrices, though 4 additional papers provided sufficient information (in terms of total positives, total negatives, sensitivity, and specificity) to enable reconstruction.

> 3. Sensitivity/Recall and Accuracy as dominant metrics:
> • 22 papers used standard Recall/Sensitivity, while the additional 3 papers reported some form of recall-related metric, including weighted variants and partial metrics such as RecAT%, RecInc/RecExc, or Weighted Recall. While this prevalence is encouraging and reflects the field's appropriate concern with minimising FNs, the use of recall often occurred without complementary chance-anchored metrics (such as MCC) to assess the trade-offs with overall efficiency, and none of the five papers reporting workload savings incorporated FN costs into their calculations.
> • The widespread use of accuracy (17 papers) alongside high sensitivity reporting suggests many researchers may not fully appreciate accuracy's limitations for imbalanced datasets.
> • The very modest adoption of balanced accuracy (only 4 papers, 14%) and extremely low MCC usage indicates insufficient awareness of metrics specifically designed for class imbalance scenarios or the need for chance-anchoring.
> • Seven papers used Kappa variants (some employing multiple versions), which is appropriate when there is no well-defined baseline.

> 4. Failure to address costs as well as benefits: None of the five papers that explicitly claimed to measure workload savings, nor the Sandner SR [16] that explicitly investigated workload savings, considered the cost of False Negatives when specifying their WS metric.

3.2. Additional good practices:

> Seven papers reported performance metric confidence intervals, standard errors, or standard deviations, and five of the papers were undertaking studies based on samples.

> Two papers considered the internal consistency of LLMs, and three other papers reported the rate of null outcomes.

> Nine studies were prospective studies (as opposed to retrospective studies, which re-analyse previously published studies).

> Only Tran et al. [42] reported that their retrospective study used data published after the LLM they studied was released.

> In contrast, ten papers explicitly considered the differential costs of FNs vs. FPs, but with substantial variations in their approaches:

Table 2 (Summary of the screening papers), columns ID | Performance metrics | CM | Origin | Type | Other baselines (PDF text, cell borders lost in extraction; wrapped rows joined):

> ID Performance metrics CM Origin Type Other baselines
> Akinseloyin-2024 [25] L-Rel; MAP; RecAT%; WS No Sandner J No
> Attri-2024 [26] Acc; %Pos; Rec; Spec No Kim A No
> Cai-2023 [27] F1; Prec; Rec; WS No Both J No
> Cao-2024 [28] Acc; Rec; Spec No Sandner; A GL No
> Castillo-2023 [29] Acc; F1; NegPred; Nulls; Prec; Rec; Spec Yes A C No
> Datta-2024 [30] Acc; F1; Prec; Rec No Kim A No
> DC+ [7] Corr; F1; MCC; PABAK; Prec; Rec; Spec Yes A A Yes
> Dennstadt-2024 [8] Acc; F1; Prec; Sens; Spec Yes Kim J Yes
> Du-2024 [31] Acc; F1; Prec; Rec No Kim J Yes
> Felizado-2024 [4] Acc Yes A J No
> Gargari-2024 [32] Acc; F1; Rec; Spec No Sandner L No
> Guo-2024 [33] Acc; F1; Kappa; PABAK; RecExc; RecInc Yes Both;A J No
> Huotala-2024 [1] %Exc; %Inc; Prec; Rec No Kim; A J No
> Huotala-2025 [2] Acc; F1; Prec; Rec Yes A C No
> Issaiy-2024 [34] BalAcc; Jaccard; Kappa; NegPred; Pos&Neg Likelihood; Prec; PropMissed; Rec; Spec; WS No Both J No
> Kaur-2024 [35] Acc; Rec; Spec No Kim A No
> Khraisha-2024 [9] Acc; Kappa; PABAK; Rec; Spec; Weighted Kappa No Both;A J No
> Li-2024 [36] Acc; Rec; Spec No Sandner J No
> Lin-2023 [37] Acc; F1; Prec; Rec; ROC; Spec No Kim J Yes
> Rai-2024 [38] Acc; Prec No Kim A Yes
> Robinson-2024 [39] Acc; Prec; Rec No A GL Yes
> Royer-2023 [40] Rec; Spec No Kim A Yes
> Spillias-2024 [41] Kappa Yes Sandner J No
> Syriani-2023 [5] BalAcc; F2; Fleiss' Kappa; MCC; NegPred; Prec; Rec; Spec No A GL Yes
> Syriani-2024 [6] BalAcc; MCC; NegPred; Prec; Rec; Spec No A J Yes
> Thode-2025 [3] Prec; Rec No A J No
> Tran-2023 [42] Rec; Spec; WS No Sandner GL No
> Wang-2024 [13] BalAcc; F3; Prec; Rec; Success Rate; WS No Both;A C No
> Wilkins-2023 [43] Acc; Kappa; Weighted Kappa; Weighted Rec; Weighted Spec No A GL No
