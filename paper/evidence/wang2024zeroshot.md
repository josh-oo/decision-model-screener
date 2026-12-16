# wang2024zeroshot

Source: Wang et al., ECIR 2024, arXiv:2401.06320v2 (HTML), Sections 2 and 6, footnote 8; arXiv v2 PDF for the excerpts so labelled (Abstract, Sections 2, 5.2, 7). Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- related_work.tex: "On CLEF TAR, zero-shot LLMs have been used as screeners~\citep{wang2024zeroshot}"
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "Because Bio-SIEVE was trained on most CLEF TAR topics, it can be compared on that benchmark only on the remaining ones~\citep{wang2024zeroshot}"
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- introduction.tex: "Generative LLMs now screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, and LLM-based pipelines lead the CLEF TAR benchmark~\citep{wang2024zeroshot,jaumann2025lgar}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: Wang et al. study LLM screening as set-based classification (balanced accuracy, recall, WSS) and say explicitly that this is a different task from the CLEF TAR screening-prioritisation task; their best system is an ensemble that includes a fine-tuned BioBERT; they beat their BioBERT baseline and Bio-SIEVE, not the CLEF TAR ranking runs.)
- related_work.tex: "Because Bio-SIEVE was trained on most CLEF TAR topics, it can be compared on that benchmark only on the remaining ones~\citep{wang2024zeroshot}; its training reviews include 14 of the 20 test reviews we evaluate on."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "On CLEF TAR, zero-shot LLMs have been used as screeners~\citep{wang2024zeroshot}, in a question-answering framework~\citep{akinseloyin2024qa}, and as relevance judges combined with a neural ranker~\citep{jaumann2025lgar}, the strongest published zero-shot system on CLEF TAR 2019 by MAP."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "On CLEF TAR, the strongest zero-shot system by MAP uses LLMs as relevance judges combined with a neural ranker~\citep{jaumann2025lgar}; other systems prompt LLMs directly~\citep{wang2024zeroshot,akinseloyin2024qa}."
  - OBSOLETE 2026-12-15: Wang et al. do not generate text (excerpts "Section 3" below); current text in the next two entries.
- (2026-12-15) latex/sections/related_work.tex, Zero-shot screening: "\citet{wang2024zeroshot} instead read the likelihoods of yes and no as the next token of 7B to 13B LLMs, without generating text, and calibrate a threshold for a target recall."
- (2026-12-15) latex/sections/discussion.tex, Thresholds depend on the review: "Labels of the review at hand could set this threshold, as seed studies do for \citet{wang2024zeroshot}."
- related_work.tex: "The Cochrane labels come from full-text screening, and Bio-SIEVE was trained on most CLEF TAR topics~\citep{wang2024zeroshot}, including at least 14 of our 31 test reviews."
- (2026-12-11) latex/sections/related_work.tex: "Bio-SIEVE's training reviews include most CLEF TAR topics~\citep{wang2024zeroshot}." (same claim as the Baselines sentence above).
- (2026-12-16; user TODO: argue in the setup that Bio-SIEVE is polluted and already inferior; the Related Work sentence on its training reviews was removed) latex/sections/evaluation.tex, "Baselines": "According to \citet{wang2024zeroshot}, it was trained on most CLEF TAR topics, and on the 27 remaining ones it has a low recall and is outperformed by their calibrated ensemble."
  - Supported by Section 6, footnote 8 ("used most of the datasets we consider here for fine-tuning"; "the only 27 topics from CLEF-TAR that were not used"), Section 6 ("Bio-SIEVE's low recall and success rate") and Section 7 ("when calibrated, our ensemble method outperforms ... Bio-SIEVE"). Excerpts below. The 14 of 31 test reviews are our own count.
- (2026-12-16, later; user: keep the low recall, drop the ensemble, which is not one of our baselines) latex/sections/evaluation.tex, "Baselines": "It was trained on most CLEF TAR topics, including at least 14 of our 31 test reviews, and has a low recall on the remaining ones~\citep{wang2024zeroshot}." Supported by Section 6, footnote 8 and Section 6 ("Bio-SIEVE's low recall and success rate"); the 14 of 31 are our own count. The entry above is obsolete.

## Excerpts (verbatim)

Abstract:

> This study investigates the effectiveness of using zero-shot large language models~(LLMs) for automatic screening.

Section 6, footnote 8:

> Comparison is however not straightforward as Bio-SIEVE used most of the datasets we consider here for fine-tuning; we then evaluate effectiveness using the only 27 topics from CLEF-TAR that were not used to fine-tune Bio-SIEVE.

Section 6:

> Another noteworthy observation is Bio-SIEVE’s low recall and success rate, especially when not calibrated (original). These results raise concerns regarding Bio-SIEVE’s practical utility for the screening task, as a low recall is often not accepted by the researchers conducting the review as it translates into missing important studies.

Section 2:

> Higher classification accuracy than ChatGPT was displayed by Bio-SIEVE [35], a model fine-tuned from the Guanaco checkpoint [19] – which in turn is based on the Llama architecture. However, Bio-SIEVE also displayed severe consistency issues across review topics.

Abstract (arXiv v2 PDF):

> Our comprehensive evaluation using five standard test collections shows that instruction fine-tuning plays an important role in screening, that calibration renders LLMs practical for achieving a targeted recall, and that combining both with an ensemble of zero-shot models saves significant screening time compared to state-of-the-art approaches.

Section 2 (Related Work) (arXiv v2 PDF):

> The datasets that we consider in our experiments, including the CLEF TAR datasets [22, 24, 23], specifically considered the task of screening prioritisation. In our paper, we consider a different task, the one of automating the screening phase of the systematic review; we discuss previous work related to this direction next.

Section 5.2 (Evaluation Measures) (arXiv v2 PDF):

> We use set-based metrics for evaluation: precision, recall, and F-3, which emphasize the importance of recall over precision.

Section 7 (Conclusion) (arXiv v2 PDF):

> We comprehensively evaluated zero-shot LLMs for systematic review document screening and introduced a calibration method for tuning the model output. We further explored the utility of an ensemble method that combines the top zero-shot LLMs with the BioBERT baseline.

Section 7 (Conclusion) (arXiv v2 PDF):

> Furthermore, when calibrated, our ensemble method outperforms the current state-of-the-art fine-tuned model, Bio-SIEVE [35].

Section 3, Uncalibrated Screening (arXiv v2 HTML, retrieved 2026-12-15; inline formulas not reproducible from the HTML text, marked […]):

> To ensure deterministic output, we forgo actual text generation with LLM. Instead, we represent the model decision using solely the probability of the next predicted token either to be ‘yes’ or ‘no’. In this setting, the LLM returns an answer to the provided prompt of the decision with respect to the highest likelihood from the two tokens.

Section 3, Calibrated Screening (arXiv v2 HTML, retrieved 2026-12-15):

> We then use min-max normalisation to normalise scores across all documents for a review topic […]: Next, we identify a threshold […] using training data; […] is determined such that when used as the lower bound on scores for inclusion decisions, it ensures a minimum recall rate […].

Section 5.3 (Threshold Setting), second method (arXiv v2 HTML, retrieved 2026-12-15):

> 2. Calibration with Seed Studies: we employ the uncalibrated LLM to generate inclusion scores for a set of seed studies (exemplar documents that are often identified prior to searching and screening). If the lowest score for a seed study is below the classifier’s threshold for inclusion (decision boundary), then the threshold is lowered to the score obtained by that seed study: we use this as the new threshold for the calibrated LLM.

## Evaluation datasets and metrics (verbatim)

Source for this section: arXiv:2401.06320v2 PDF (arxiv.org/pdf/2401.06320), full text. Retrieved 2026-11-25.

Section 4.1 (models):

> Overall, we select eight models in our study: LlaMa-7b, Alpaca-7b-ins, Guanaco-7b-ins, LlaMa2-7b, LlaMa2-13b, Falcon-7b-ins, LlaMa2-7b-ins, LlaMa2-13b-ins.

Section 4.2 Datasets:

> We experiment on the CLEF TAR datasets and the Seed Collection dataset. Four datasets were released as part of CLEF TAR [22, 24, 23], covering different types of systematic reviews. The 2017 dataset contains 50 Diagnostic Test Accuracy (DTA) topics; 2018 adds 30 more; while in 2019, a dataset consisted of 8 DTA topics, while another included 40 intervention review (Int) topics. These datasets contain relevance assessments for about 600,000 documents in total, and for each topic, the review title and the protocol file are also provided. These datasets are distributed with standard train-test splits; however, because we consider the zero-shot capabilities of the investigated models, we do not use these splits and instead test on all available topics.

> The Seed Collection dataset consists of 39 review topics and over 50,000 candidate documents [52].6

Footnote 6:

> We removed topic 18 as no relevant document exited in the candidate document list (the topic only contains one relevant document)

Section 5.2 Evaluation Measures (balanced-accuracy formula not reproducible from the PDF text layer, marked […]):

> We use set-based metrics for evaluation: precision, recall, and F-3, which emphasize the importance of recall over precision. Additionally, we adopt balanced accuracy (B-AC) as a pivotal metric, as it particularly suits the nature of the systematic review document screening task, where excluded documents substantially outnumber included ones; […]. We also report the success rate, which quantifies the fraction of topics achieving a pre-specified target recall. We adopt a representative target recall of 0.95, a standard threshold for systematic review document screening [7, 18, 8]: often systems that do not achieve at least 0.95 recall are deemed of no practical use for systematic review automation. Lastly, we gauge the efficiency of automatic document screening using the Work Saved by Sampling at a specific recall level (WSS) [16].

Below Table 4 (WSS definition):

> r signifies the recall level; we set r to 1, representing total recall.

Table 2 caption and header (rows: CLEF-2017, CLEF-2018, CLEF-2019-dta, CLEF-2019-Int, Seed Collection):

> Table 2: Comparison of uncalibrated results between baseline method and generative large language models. Statistical significance, determined by a Student’s two-tailed paired t-test with Bonferroni correction (p <0.05), between the top-performing method LlaMa2-7b-ins and others is marked by *.
> Model P R B-AC F3 Suc WSS

Section 5.3 Threshold Setting (calibration uses labels of the other topics, not of the target topic):

> 1. Extrapolation from Collection: we perform a leave-one-out experiment across all systematic review topics in a dataset. We identify threshold values that have consistently yielded robust results in the sample topics (all other topics except the target topic)—optimizing for a high recall rate—using the median score of candidate documents that achieved the target recall. The obtained threshold is then applied to the target topic under consideration. Note that cross-validation is used to determine the θ value only: the LLMs are still zero-shot.

> 2. Calibration with Seed Studies: we employ the uncalibrated LLM to generate inclusion scores for a set of seed studies (exemplar documents that are often identified prior to searching and screening).

Section 6 (input):

> However, preliminary investigations into these aspects show a similar trend to what is observed when solely using review topic titles as prompts.
