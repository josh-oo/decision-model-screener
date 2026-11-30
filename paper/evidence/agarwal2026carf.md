# agarwal2026carf

Source: Agarwal et al. 2026, arXiv:2610.38041v1, abstract (arXiv API). Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "and CARF adapts language models with expert feedback on their reasoning~\citep{agarwal2026carf}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- (planned) evaluation-landscape table in the paper
- related_work.tex: "Bio-SIEVE instruction-tunes 7B LLaMA and Guanaco models on decisions of Cochrane reviews~\citep{robinson2023biosieve}, and CARF adapts language models with expert feedback on their reasoning~\citep{agarwal2026carf}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "Few studies train screening models on other reviews: Bio-SIEVE instruction-tunes 7B models on Cochrane decisions~\citep{robinson2023biosieve}, \citet{chan2025comprehensive} train a small model on Cochrane reference lists, and CARF learns from expert feedback~\citep{agarwal2026carf}."


## Excerpts (verbatim)

Abstract:

> We investigate whether language models can assist with this bottleneck by learning from expert feedback on title and abstract screening decisions and model-generated reasoning. We introduce the Context-Aware Reasoning Framework (CARF), a human-in-the-loop framework that uses expert feedback on model-generated reasoning to adapt language models to context-dependent screening tasks.

## Evaluation datasets and metrics (verbatim)

Source of this section: full text, arXiv:2610.38041v1 PDF (sections 4.1-4.9, 5, Table 1, Appendix E.4, H).
Line-break hyphens of the PDF extraction removed. Retrieved 2026-11-25.

Abstract:

> We evaluate CARF on systematic reviews of verbal autopsy and cause-of-death ascertainment methods used in global public health mortality surveillance.

4.2 Screening Dataset Construction:

> Screening decisions were exported from DistillerSR using the title and abstract screening form. The exported dataset contained 5,263 screening records but did not include article abstracts.

> The expert labeled corpus comprised 1,072 included studies (20.8%), 3,838 studies excluded for lacking cause-of-death data (74.4%), 144 studies excluded for reporting fewer than 15 deaths (2.8%), 3 studies excluded due to missing abstract or full text (0.06%), 71 non-human studies (1.4%), and 33 duplicate records (0.6%).

4.3 Human Annotation:

> Title and abstract screening was performed by three domain experts following predefined eligibility criteria. Each article was assigned to a single reviewer, who determined whether the study met the review inclusion criteria and selected one of the six screening decisions within DistillerSR.

4.5 Experimental Data Splits:

> The 5,161 retrieved articles were partitioned into training, validation, and held-out test sets to preserve the distribution of screening decisions. A total of 1,000 articles were reserved exclusively for testing and were not used during model fine-tuning. Of the remaining articles, 300 were held out as a validation set for checkpoint selection during model adaptation, while the remaining 3,861 articles were used as a training set for expert correction and reasoning dataset construction described in section 3.3 and model training.

4.7 Model Adaptation:

> We adapt DeepSeek-R1-Distill-Qwen-14B as the student model using Low-Rank Adaptation (LoRA) (Hu et al., 2022).

> The checkpoint with the lowest validation loss was retained. No test-set information was used for checkpoint selection.

4.8 Baselines and Comparison Methods:

> We compare CARF against four baselines spanning conventional classification, fine-tuning without expert reasoning, and inference-time prompting: (1) a PubMedBERT encoder baseline (Gu et al., 2022), fine-tuned end-to-end as a binary Include/Exclude classifier; (2) a label-only fine-tuning baseline that fine-tunes DeepSeek-R1-Distill-Qwen-14B to predict the screening decision alone, without reasoning traces or expert feedback; (3) a reasoning-only teacher-distillation baseline that fine-tunes the same model on the teacher's blind-screening reasoning traces with no human supervision, isolating the contribution of expert reasoning supervision; and (4) a zero-shot baseline evaluating three frontier reasoning models: DeepSeek-V3.2, Grok-4.3, and Claude Sonnet-5, under the same screening instructions without task-specific fine-tuning.

4.9 Evaluation Metrics:

> Because systematic reviews prioritize identifying all relevant studies, recall (sensitivity) for the Include class serves as the primary evaluation metric: false negatives correspond to eligible studies incorrectly excluded, which may compromise the completeness of the review and are typically unrecoverable in later screening stages. False positives, by contrast, are corrected at low cost during full-text review. To characterize this trade-off we additionally report precision, F1-score, and specificity for the Include class. Because the screening task is highly class-imbalanced due to the large majority of articles being excluded, we focus on Include-class metrics rather than overall accuracy, which is dominated by the majority class and can mask differences in the model's ability to identify eligible studies.

Table 1 header and caption:

> Method Rec. 95% CI Spec. Prec. F1 FP

> Table 1: Include-class screening performance on the held-out test set ( n=1,000; 166 eligible studies). CARF achieves the most favorable combination of recall (0.964) and F1 score (0.719) among all evaluated methods, outperforming zero-shot frontier models on both metrics. Fine-tuned results are from a single training run; zero-shot results are from a single inference pass. 95% confidence intervals for recall use the Clopper–Pearson method.

Appendix E.4 Zero-shot Language Model Baseline:

> Parameter counts are not disclosed for these hosted models.

Appendix H, Table H1 caption:

> Table H1: Screening performance of CARF trained with different amounts of expert feedback, on the 1000 test articles (166 true includes). Single training run per configuration. 95% CI: exact Clopper–Pearson interval for recall.
