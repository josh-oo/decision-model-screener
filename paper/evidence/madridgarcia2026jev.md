# madridgarcia2026jev

Source: Madrid-García & Merino-Barbancho, "Jev in Medicine: A Benchmark Evaluation. Preliminary results", arXiv:2609.34024v4 (10 Oct 2026; v1 27 Sep 2026), arXiv HTML full text: abstract, Sections 2.2, 2.4, 3.2, 3.3, 4.2, 4.3, Supplementary S1-S3. Inline math rendered from the HTML (≥, minus signs); citation brackets and whitespace normalised, words unchanged. Code, sample identifiers and shareable model outputs: Zenodo record 23008156 (not downloaded). Preprint, not peer reviewed; the authors call the results preliminary. Retrieved 2026-12-01.

## Supports (our text)

- (planned, not in the .tex yet) PubMedQA transfer check (paper/NOTES.md decision 2026-12-01; runs/pubmedqa.sh): zero-shot Jev 1.13 on the same 500 PQA-L test items as a reference point (numbers copied from this paper go only in the related-work table; a per-item comparison needs their released outputs). Our option texts and state layout are taken from their Supplementary S2 (scripts/pubmedqa_rows.py).
- (possible) related work: decision models have so far been evaluated on medical QA zero-shot only.

## Excerpts (verbatim)

Abstract, Results:

> Results: Jev’s accuracy was similar to that of GPT-6 Sol with medium reasoning on PubMedQA (78.4% vs 78.2%), lower on MetaMedQA (74.8% vs 82.7%) and much lower on DiagnosisArena-MCQ (59.8% vs 82.4%) and the NEJM cases (61.8% vs 82.4%, adjusted P = 0.078). On MetaMedQA, Jev’s probabilities were the best calibrated (expected calibration error 0.063 vs 0.146), and its answers with a probability ≥ 0.9 (52.9% of questions) were 93.4% accurate, but GPT-6 Sol was as accurate when it accepted a similar proportion of questions. On DiagnosisArena-MCQ, Jev’s probabilities discriminated poorly (AUROC 0.645 vs 0.768). Of the 162 questions whose correct answer was “I don’t know or cannot answer”, Jev chose that option for 10.5% (GPT-6 Sol, 8.6%). Median latency was 0.27–0.31 s; all 2,823 items cost US$0.08.

Abstract, note:

> NOTE: These findings are preliminary. Independent replication, clinical adjudication of reference answers, and assessment of run-to-run stability remain pending. The results may change after further verification and should not be used to guide clinical care.

2.2 Benchmarks:

> The four benchmarks span a gradient from the recall of medical knowledge to diagnostic reasoning in complex published cases (Table 1). MetaMedQA extends United States Medical Licensing Examination (USMLE)-style questions from MedQA with questions modified so that no substantive option is correct, malformed questions and questions about a fictional organ [23]. For PubMedQA, we used the expert-annotated test split and removed the conclusions of each abstract, which reveal the answer. For DiagnosisArena-MCQ, we used the publicly released test cases. Finally, we used a personal subscription to retrieve the 35 NEJM Case Challenges published between May 2020 and September 2026, each of which ends with a reader poll among six candidate diagnoses. Of these, 34 had a published final diagnosis and were scored, and 33 also had a closed poll. Because Jev accepts text only, figures were replaced by their captions and laboratory tables were transcribed as text. All items were otherwise used as published, and reference answers were not re-adjudicated; for the NEJM cases, the correct option was matched by hand to the final diagnosis published in the Case Record (Supplementary S1).

2.4 Evaluation procedure:

> For Jev, the case content formed the “state” and the answer options formed the criteria of a single Choice question; for GPT-6 Sol, the same instruction, content and options were placed in one user message, without a system prompt or examples. Prompts were not optimised (Supplementary S2). Jev was used out of the box, with one question per item, rather than with the task decomposition and input preparation its developer recommends. Each model and condition was run once per benchmark, between 26 and 27 September 2026.

3.2 Accuracy across task types (Q1):

> Jev’s accuracy was well above chance in every benchmark, but its gap to GPT-6 Sol widened as the tasks moved from research abstracts to examination questions and complex diagnostic cases (Table 2; Figure 2). On PubMedQA, Jev’s accuracy (78.4%) was similar to that of GPT-6 Sol with medium reasoning (78.2%; difference 0.2 percentage points, 95% CI −2.2 to 2.6) and to the single-annotator accuracy reported by the dataset authors (78.0%). On MetaMedQA, Jev was 7.9 percentage points less accurate (74.8% vs 82.7%). On the diagnostic benchmarks, the difference reached 22.6 points on DiagnosisArena-MCQ (59.8% vs 82.4%) and 20.6 points on the NEJM cases (61.8% vs 82.4%). The differences on MetaMedQA and DiagnosisArena-MCQ remained significant after Holm adjustment, but that on the NEJM cases did not (P = 0.078). In DiagnosisArena-MCQ, 237 cases were answered correctly by GPT-6 Sol alone and 30 by Jev alone (Supplementary Table S2).

> On PubMedQA, both models seldom recognised inconclusive evidence. Jev’s recall of maybe was 27.3% (15/55), compared with 85.1% for yes and 84.0% for no, so its macro-F1 (0.654) was below the single-annotator value (0.722); GPT-6 Sol with medium reasoning showed the same pattern (recall of maybe, 25.5%). Jev’s accuracy on DiagnosisArena-MCQ was close to the 61.9% that the benchmark’s authors reported for o1 on the full set of 1,113 cases, of which 915 are publicly available [21]. In the 33 polled NEJM cases, the proportion of reader votes for the correct option averaged 31.2%; Jev exceeded it by 32.5 percentage points (95% CI 18.6 to 45.7) and GPT-6 Sol with medium reasoning by 50.6 (95% CI 38.9 to 61.5) (Supplementary Table S3).

3.3 Calibration and selective prediction (Q2):

> All models were overconfident on average: the mean probability of the selected option exceeded accuracy for every model in every benchmark, by 5.8 to 13.6 percentage points for Jev and by 8.4 to 16.0 for GPT-6 Sol (Table 3; Supplementary Table S3). The models differed, however, in how they distributed their probabilities. GPT-6 Sol with medium reasoning assigned a probability of at least 0.9 to 93.2% of its MetaMedQA answers and to 71.1% of its DiagnosisArena-MCQ answers, whereas Jev did so for 52.9% and 17.3% (Figure 3).

> On PubMedQA, the three models behaved similarly (ECE 0.140–0.141; at a threshold of 0.9, coverage 69.6–76.8% and accuracy 86.0–87.9%), with a slightly smaller AURC for Jev than for GPT-6 Sol with medium reasoning (0.109 vs 0.126; difference −0.017, 95% CI −0.035 to −0.001).

4.2 Interpretation:

> On MetaMedQA, Jev’s probabilities were better calibrated than those of GPT-6 Sol, but Jev remained overconfident on average in every benchmark, so its probabilities should not be used as thresholds without local validation. The number of answers that can be accepted at a target accuracy, moreover, depends both on how accurate a model is and on how well its scores rank its own answers. Once its threshold has been set on local data, a more accurate model whose scores rank its answers adequately can accept as many answers at the same accuracy, even if it is miscalibrated; this is what we observed on MetaMedQA. Where ranking failed, as on DiagnosisArena-MCQ, no threshold compensated: even the most confident sixth of Jev’s answers (probability ≥ 0.9) were wrong about once in four. Jev’s calibration also varied across tasks (ECE from 0.063 on MetaMedQA to 0.141 on PubMedQA), in line with the recommendation of a previous evaluation of Jev in radiology to recalibrate its probabilities for each task [15].

> These findings support evaluating Jev as a component of clinical workflows, not as a decision-maker. Its speed and cost make it attractive for high-volume, text-based decisions among predefined options, such as screening articles for systematic reviews, checking trial eligibility criteria or verifying the outputs of generative models with uncertain answers deferred to clinicians. Our results suggest that such uses are most promising when the answer depends on reading a single text, as in PubMedQA, and least promising for multi-step diagnostic reasoning. It remains to be tested whether decomposing complex judgements into atomic questions combined by explicit rules, or converting numerical data into named categories before the question is asked narrows the gap on complex cases.

4.3 Limitations:

> Second, data contamination cannot be excluded. The public benchmarks and their answers were published before the release of both models, the final diagnoses of the NEJM cases are available online, and the training data of neither model have been disclosed; exposure could inflate accuracy and bias the comparison in either direction. The benchmarks may also overlap, as DiagnosisArena includes NEJM case reports, and reference answers were used as published, without clinical adjudication. An evaluation on items released after the models’ training would provide an estimate free of contamination.

> Third, each model and condition was run once, with options in their original order, so repeatability and sensitivity to option order were not assessed.

> GPT-6 Sol was evaluated at two of its six reasoning-effort levels, with a single unoptimised prompt, and its probabilities were verbalised rather than native. Because the verbalised confidence of LLMs is often poorly calibrated, differences in probability quality partly reflect how the probabilities were obtained. Jev was accessed through an intermediary, which may have added latency. The developer reports that most requests complete in about 100 ms, whereas our median client-side latency was 0.27–0.31 s. Finally, the study was not designed to establish equivalence, so the similar accuracy on PubMedQA should not be read as such. The comparison with NEJM readers is descriptive: readers were self-selected and of unknown expertise, only 33 cases were available, and the published poll percentages summed to 96–101%.

## Evaluation datasets and metrics (verbatim)

Supplementary S1 Datasets:

> PubMedQA. Test split generated from the official repository with the unmodified split script, which reproduced the distributed ground-truth file in identifiers, labels and order, 500 instances (276 yes, 169 no and 55 maybe), identified by their PubMed identifier. The input contained the abstract sections other than the conclusions, each preceded by its original heading.

Supplementary S2 Prompts and requests:

> Jev. Each item was sent as one request to the System One endpoint, with a single Choice question:

> {"model": "typesafe/jev-1.13", "state": <case content>, "questions": {"answer": {"type": "choice", "instructions": <instruction>, "criteria": {"<option key>": "<option text>", ...}}}}

> The question key (“answer”, or “diagnosis” for DiagnosisArena-MCQ and the NEJM Case Challenges) only labels the answer and is not passed to the model. For PubMedQA, the criteria were yes, “The evidence reported in the abstract supports a positive answer to the research question.”; no, “The evidence reported in the abstract supports a negative answer to the research question.”; and maybe, “The evidence reported in the abstract is inconclusive or mixed, so it supports neither a definite yes nor a definite no.”

Supplementary S3 Statistical methods:

> Accuracy and paired comparisons. Accuracy was computed over all scored items, with items lacking a valid response counted as incorrect, and reported with Wilson 95% CIs; for PubMedQA, macro-F1 was the unweighted mean of the F1 scores of the three labels. Accuracy was scored from the answer returned by the API, without replacing it with the highest-probability option. In three responses the returned answer was not the highest-probability option: one from Jev in MetaMedQA (scored as correct; the highest-probability option was incorrect), one from Jev in DiagnosisArena-MCQ (scored as incorrect; the highest-probability option was correct) and one from GPT-6 Sol without reasoning in MetaMedQA (incorrect under either rule). Paired differences in accuracy and Brier score were estimated with a percentile bootstrap (2,000 resamples of matched items), accuracy was also compared with the exact two-sided McNemar test, and agreement on the selected option was summarised with Cohen’s kappa. For the main contrast (Jev vs GPT-6 Sol with medium reasoning), the four P values were Holm-adjusted.

> Probability-based measures. All probability vectors were rescaled to sum to 1. Calibration, discrimination and selective-prediction measures used the probability of the selected option. The expected calibration error (ECE) used ten equal-width bins, omitting empty bins. The AUROC was computed from ranks, with average ranks for ties and correct answers as the positive class. The Brier score used the complete vector, the sum, over all options, of the squared difference between the probability of each option and 1 for the correct option or 0 otherwise (range 0–2), averaged over items. For selective prediction, coverage was computed over all scored items and accuracy over the accepted answers at thresholds of 0.5, 0.8 and 0.9; in MetaMedQA, accepted “None of the above” and “I don’t know” answers were also counted separately. The area under the risk–coverage curve (AURC) was the area under the step function of risk (1 - accuracy of the accepted answers) against coverage over all observed probability values; a model whose probabilities did not rank its answers would have an AURC close to its error rate. The ECE, AUROC, selective prediction and AURC were not computed for the NEJM Case Challenges; their mean selected-option probability and Brier score are reported in Tables S2 and S3.

