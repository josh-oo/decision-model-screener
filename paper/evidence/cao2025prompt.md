# cao2025prompt

Source: (a) Published version, Ann Intern Med 2025;178(3):389-401 (doi 10.7326/ANNALS-24-02189): PubMed abstract only (PMID 39993313); the full text is paywalled and was not read. (b) medRxiv preprint v1 (posted 2024-06-03), "Prompting is all you need: LLMs for systematic review screening", doi 10.1101/2024.06.01.24308323, full text (medRxiv JATS XML): Results, Methods. The preprint differs from the published version (preprint: test samples of about 400 articles per review; published abstract: 48 425 citations tested for abstract screening across 10 SRs); check the published full text before citing method details that only the preprint gives. Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- introduction.tex: "Generative LLMs now screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, and LLM-based pipelines lead the CLEF TAR benchmark~\citep{wang2024zeroshot,jaumann2025lgar}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- related_work.tex: "\paragraph{LLMs for screening.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, sometimes as an ensemble~\citep{sanghera2025ensembles}; a scoping review finds them ``not yet ready for use''~\citep{lieberum2025scoping}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- introduction.tex: "They are \emph{sensitive} to how criteria~\citep{delgado2025transforming} and prompts~\citep{cao2025prompt,tran2024sensitivity} are worded."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- introduction.tex: "Generative LLMs now screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,cao2025prompt}, and LLM-based rankers are the strongest methods on CLEF TAR that use no labels of the review~\citep{jaumann2025lgar}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "\paragraph{LLMs for screening.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, sometimes as an ensemble~\citep{sanghera2025ensembles}; a scoping review of LLMs across systematic-review tasks finds few validated applications and calls them ``not yet ready for use''~\citep{lieberum2025scoping}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- introduction.tex: "Generative LLMs can screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,cao2025prompt}, and LLM-based rankers are the strongest methods on CLEF TAR that use no labels of the review~\citep{jaumann2025lgar}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "Generative LLMs can screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,cao2025prompt}."
- related_work.tex: "\paragraph{Neural screening models.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt,sanghera2025ensembles}, and a scoping review finds them ``not yet ready for use''~\citep{lieberum2025scoping}."


## Excerpts (verbatim)

Published version, PubMed abstract: Objective, Setting, Measurements:

> OBJECTIVE: To develop generic prompt templates for large language model (LLM)-driven abstract and full-text screening that can be adapted to different reviews. DESIGN: Diagnostic test accuracy. SETTING: 48 425 citations were tested for abstract screening across 10 SRs. Full-text screening evaluated all 12 690 freely available articles from the original search. Prompt development used the GPT4-0125-preview model (OpenAI). PARTICIPANTS: None. MEASUREMENTS: Large language models were prompted to include or exclude articles based on SR eligibility criteria.

Published version, PubMed abstract: Results:

> Across LLMs, Claude-3.5 (Anthropic) and GPT4 variants had similar performance, whereas Gemini Pro (Google) and GPT3.5 (OpenAI) models underperformed.

medRxiv preprint v1, Methods, Prompt Testing Methodology:

> Our iterative prompt optimization process was only performed on train splits, and we validated the performance of our optimized prompting strategy on validation splits.

medRxiv preprint v1, Methods, Prompt Testing Methodology:

> Following our prompt-optimization procedures, we also tested the performance of our prompting strategy on the ST Test split, and 9 other SR abstract datasets to model its real-world performance and generalizability across different SR domains. As these datasets were held-out from any prompt engineering steps, we included all ‘included’ articles, and randomly sampled ‘excluded’ articles to reach a test sample size of 400 articles.

medRxiv preprint v1, Discussion:

> Furthermore, we did not modify or attempt to optimize the eligibility criteria or study objectives from each review, highlighting that our approach can be readily implemented.

## Evaluation datasets and metrics (verbatim)

Published version (Ann Intern Med 2025), PubMed abstract: Objective, Design, Setting, Measurements:

> OBJECTIVE: To develop generic prompt templates for large language model (LLM)-driven abstract and full-text screening that can be adapted to different reviews. DESIGN: Diagnostic test accuracy. SETTING: 48 425 citations were tested for abstract screening across 10 SRs. Full-text screening evaluated all 12 690 freely available articles from the original search. Prompt development used the GPT4-0125-preview model (OpenAI). PARTICIPANTS: None. MEASUREMENTS: Large language models were prompted to include or exclude articles based on SR eligibility criteria. Model outputs were compared with original SR author decisions after full-text screening to evaluate performance (accuracy, sensitivity, and specificity).

Published version, PubMed abstract: Results:

> RESULTS: Optimized prompts using GPT4-0125-preview achieved a weighted sensitivity of 97.7% (range, 86.7% to 100%) and specificity of 85.2% (range, 68.3% to 95.9%) in abstract screening and weighted sensitivity of 96.5% (range, 89.7% to 100.0%) and specificity of 91.2% (range, 80.7% to 100%) in full-text screening across 10 SRs. In contrast, zero-shot prompts had poor sensitivity (49.0% abstract, 49.1% full-text). Across LLMs, Claude-3.5 (Anthropic) and GPT4 variants had similar performance, whereas Gemini Pro (Google) and GPT3.5 (OpenAI) models underperformed. Direct screening costs for 10 000 citations differed substantially: Where single human abstract screening was estimated to require more than 83 hours and $1666.67 USD, our LLM-based approach completed screening in under 1 day for $157.02 USD.

Published version, PubMed abstract: Limitations:

> LIMITATIONS: Further prompt optimizations may exist. Retrospective study. Convenience sample of SRs. Full-text screening evaluations were limited to free PubMed Central full-text articles.

Preprint (medRxiv v1, 'Prompting is all you need'), Results: Datasets and BenchSR:

> We curated BenchSR, a collection of 10 SR datasets comprising over 170,000 articles, spanning four of six Oxford Center for Evidence-Based Medicine (CEBM) question types,15,16 and nine different clinical domains17 (Table 1, Fig. 1). This compilation includes SR metadata (inclusion/exclusion criteria, study objectives), and the complete set of labeled articles (included, excluded) for each review.

Preprint (medRxiv v1), Methods: Datasets and data acquisition:

> We acquired abstract screening data from 10 distinct SRs spanning eight unique clinical domains through purposeful convenience sampling based on Oxford CEBM SR question types. To compile these datasets, we engaged with systematic review investigators at the University of Calgary and the University of Toronto.

Preprint (medRxiv v1), Methods: Datasets and data acquisition:

> Included and excluded abstracts were downloaded from Covidence (Veritas Health Innovation, Melbourne, Australia), a systematic review screening software. Abstracts were stored in csv files. We downloaded all ‘Included’ (included articles at full-text screening), ‘Excluded’ (excluded articles at full-text screening), and ‘Irrelevant’ (excluded articles at abstract screening) articles. Excluded and irrelevant articles were collated to form our excluded article dataset.

Preprint (medRxiv v1), Methods: Datasets and data acquisition:

> The datasets described here including labeled abstract sets, and all associated metadata, are available at (link made available upon publication).

Preprint (medRxiv v1), Methods: Prompt Testing Methodology:

> To avoid concerns of prompting ‘overfitting’ during training and testing our prompt engineering process, we apply principles of sound testing methodology for machine learning studies and randomly sampled train/validation/test splits for our downstream analysis. Our iterative prompt optimization process was only performed on train splits, and we validated the performance of our optimized prompting strategy on validation splits. Test splits were held out from prompt engineering consideration until the final testing phase to assess real world, or ‘eyes-off’ performance.

Preprint (medRxiv v1), Methods: Prompt Testing Methodology:

> Due to its substantial dataset, we utilized data from the SeroTracker SR (n=130k excluded abstracts, n=3000 included abstracts) to derive balanced sets of included and excluded abstracts for our train, validation, and test splits (Train: n=200 included, n=200 excluded; Validation: n=200 included, n=200 excluded; Test: n=200 included, n=200 excluded;).

Preprint (medRxiv v1), Methods: Prompt Testing Methodology:

> Following our prompt-optimization procedures, we also tested the performance of our prompting strategy on the ST Test split, and 9 other SR abstract datasets to model its real-world performance and generalizability across different SR domains. As these datasets were held-out from any prompt engineering steps, we included all ‘included’ articles, and randomly sampled ‘excluded’ articles to reach a test sample size of 400 articles.

Preprint (medRxiv v1), Results: Generalizability of Abstract ScreenPrompt:

> To test this, we applied our prompt to 10 distinct SR datasets within our BenchSR (Fig. 2c, Supplementary Table 8), using original study objectives and eligibility criteria for each dataset without modification.

Preprint (medRxiv v1), Methods: LLM API and LLM Evaluations:

> We used GPT3.5-Turbo-0125 (GPT3.5), GPT4-0125-preview, GPT4-Turbo-0409, GPT4o-0513, Gemini Pro, open Mixtral-8×22-0424, and Mistral-Large-0224 models and compared their performance for abstract and full-text screening with our optimized ‘Abstract ScreenPrompt’ and ‘ISO-ScreenPrompt prompts’, respectively.

Preprint (medRxiv v1), Methods: Self-consistency:

> For our AUROC analysis, we adjusted the self-consistency threshold, which dictates the number of votes required for an article’s inclusion or exclusion, within a range from 0 to 12 votes (0 always include; 12 always exclude).

Preprint (medRxiv v1), Methods: Data analysis:

> We assessed the performance of our prompts by analyzing accuracy, sensitivity, and specificity metrics, and calculated binomial 95% confidence intervals (CIs) for sensitivity and accuracy. “Unparseable requests” were discarded and the metrics computed only for those responses that were parseable.

Preprint (medRxiv v1), Results: Real World Implementation Assessment and Benefit:

> We derived cost- and time-estimates for our LLM and human screening workflows (Supplementary Table 21-22; Methods, Cost Analysis). Traditional dual screening costs ranged from $1,385.67 to $67,872.00 USD (2,257-130,436 articles), while ISO-ScreenPrompt costs ranged from $196.43 to $12,661.30 USD at a compensation rate of $20 USD per hour.
