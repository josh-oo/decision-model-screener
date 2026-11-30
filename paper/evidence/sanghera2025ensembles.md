# sanghera2025ensembles

Source: Sanghera et al., J Am Med Inform Assoc 2025;32(5):893-904 (doi 10.1093/jamia/ocaf050), version of record, full text from Europe PMC (PMC12012331, fullTextXML): abstract, Objectives, Materials and methods, Results, Tables 2-4. Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- related_work.tex: "\paragraph{LLMs for screening.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, sometimes as an ensemble~\citep{sanghera2025ensembles}; a scoping review finds them ``not yet ready for use''~\citep{lieberum2025scoping}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- related_work.tex: "\paragraph{LLMs for screening.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, sometimes as an ensemble~\citep{sanghera2025ensembles}; a scoping review of LLMs across systematic-review tasks finds few validated applications and calls them ``not yet ready for use''~\citep{lieberum2025scoping}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "\paragraph{Neural screening models.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt,sanghera2025ensembles}, and a scoping review finds them ``not yet ready for use''~\citep{lieberum2025scoping}."


## Excerpts (verbatim)

Abstract, Materials and Methods:

> LLMs (GPT-3.5 Turbo, GPT-4 Turbo, GPT-4o, Llama 3 70B, Gemini 1.5 Pro, and Claude Sonnet 3.5) were trialed across 23 Cochrane Library systematic reviews to evaluate their accuracy in zero-shot binary classification for abstract screening.

Abstract, Results:

> In addition, 66 LLM-human and LLM-LLM ensembles exhibited perfect sensitivity with a maximal precision of 0.458 with the development dataset, decreasing to 0.1450 over the comprehensive dataset; but conferring workload reductions ranging between 37.55% and 99.11%.

Materials and methods, Implementation simulation:

> LLM and human screening decisions were combined in 6 distinct ensembled configurations to explore potential deployment strategies for automated abstract screening.

## Evaluation datasets and metrics (verbatim)

Abstract, Materials and Methods:

> LLMs (GPT-3.5 Turbo, GPT-4 Turbo, GPT-4o, Llama 3 70B, Gemini 1.5 Pro, and Claude Sonnet 3.5) were trialed across 23 Cochrane Library systematic reviews to evaluate their accuracy in zero-shot binary classification for abstract screening. Initial evaluation on a balanced development dataset (n = 800) identified optimal prompting strategies, and the best performing LLM-prompt combinations were then validated on a comprehensive dataset of replicated search results (n = 119 695).

Abstract, Results:

> In addition, 66 LLM-human and LLM-LLM ensembles exhibited perfect sensitivity with a maximal precision of 0.458 with the development dataset, decreasing to 0.1450 over the comprehensive dataset; but conferring workload reductions ranging between 37.55% and 99.11%.

Objectives:

> We approached abstract screening as a zero-shot binary classification problem, thereby maximizing generalizability to other systematic reviews and literature syntheses by limiting the requirement for domain-specific fine-tuning or prompt engineering.

Materials and methods: LLM pipelines:

> GPT-3.5 Turbo (gpt-3.5-turbo-0125), GPT-4 Turbo (gpt-4-0125-preview), and GPT-4o (gpt-4o-2024-05-13) models were accessed through the Azure OpenAI Service, using the OpenAI (1.23.2) Python package. Llama 3 70B (meta-llama-3-70b) was hosted on Replicate.com; Claude Sonnet 3.5 (claude-3-5-sonnet@20240620), and Gemini 1.5 Pro (gemini-1.5-pro-001) models were accessed through Google Cloud’s Vertex AI platform.

Materials and methods: Data selection and preparation:

> All systematic reviews from the latest issue of the Cochrane Database of Systematic Reviews at the time of protocol development (2023, Issue 8) were used for experiments.17–39

Materials and methods: Data selection and preparation:

> For each of 23 reviews in Issue 8 (2023), the original search strategy was replicated using identical keyword combinations on the databases specified in the reviews’ appendices. Replicated searches often returned different numbers of records to those reported in the original reviews, likely due to a combination of use of sources other than databases, changes to records stored within databases, as well as errors in search strategy reporting.40 To ensure temporal consistency, records published after the date of search listed in the reviews were excluded from subsequent analyses. The inclusion lists of each review were used as the ground truth: gold standard examples of articles which should have been included on the basis of the reviews’ protocols.

Materials and methods: Data selection and preparation:

> The initial corpus comprised 128 299 articles from replicated and de-duplicated searches across all 23 systematic reviews. During data cleaning, 8604 articles (6.71%) with missing abstracts were excluded from further analysis, resulting in a final dataset of 119 695 articles. We structured our evaluation using 2 datasets: A comprehensive dataset of all 119 695 articles, which was used for final evaluation of optimal LLM-prompt combinations, as a faithful reflection of the real-world task of abstract screening. A balanced development dataset of 800 articles, generated using articles from the inclusion lists and a random sample of 23 excluded articles from each review. To maintain computational feasibility, this subset was used to systematically develop and evaluate a range of prompts with varying inclusion thresholds, characterizing the impact of prompt design on model performance.

Materials and methods: Prompt development:

> This default prompt was then systematically iterated and evaluated on the development dataset (n = 800) by adjusting the threshold for inclusion, producing a spectrum of prompts with progressively higher bias towards inclusion: “mild,” “moderate,” “heavy,” and “extreme.” A control prompt, “title,” was also tested, in which only the title of each record was presented.

Materials and methods: Evaluation methodology:

> For extended validation, the best-performing LLM-prompt combinations for each model were evaluated on the comprehensive dataset to assess real-world performance. Prompt selection for full dataset evaluation was based on balanced accuracy—the arithmetic mean of sensitivity and specificity.

Materials and methods: Performance metrics:

> Sensitivity, specificity, and accuracy calculations were subsequently performed to provide interpretable measures of abstract screening performance. For one review where no eligible records were included, sensitivity was represented as 100% rather than indeterminate to facilitate quantitative comparisons.36 Given the relative scarcity of included articles in systematic review, precision (positive predictive value) and recall (sensitivity) were selected as primary outcome measures, as these provide more informative comparisons than sensitivity and specificity for imbalanced binary classification tasks.41

Materials and methods: Performance metrics:

> For the development dataset, Kappa statistics were calculated for repeat trials of each LLM-prompt combination and between human screeners, to quantify screening consistency.

Materials and methods: Implementation simulation:

> Workload reduction was calculated as the number of correctly excluded articles per 100 screened records; this corresponds to the proportion of articles that human reviewers would not need to appraise subsequently, as all included abstracts would be reappraised at the full-text screening stage.

Results: LLM can match or exceed human screening performance on a balanced dataset:

> Similar comparative performance was observed when results were stratified by review (Supplementary Material S2).

Table 2, header row:

> Human/Model | Optimal prompt | Sensitivity (recall) | Specificity | Balanced accuracy | Precision (PPV) | NPV | F1-score

Table 3, caption:

> Performance of 5 LLMs used with their respective optimal prompts across the comprehensive dataset (n = 119 695), compared to an expected performance ceiling calculated from the reported number of included abstracts in the original Cochrane systematic reviews used for experiments.

Table 4, caption:

> Optimal LLM-LLM ensemble performance across the comprehensive dataset (n = 119 695).
