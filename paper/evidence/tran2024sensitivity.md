# tran2024sensitivity

Source: (a) Published version, Ann Intern Med 2024;177(6):791-799 (doi 10.7326/M23-3389): PubMed abstract only (PMID 38768452); the full text is paywalled and was not read. (b) medRxiv preprint v1 (posted 2023-12-17), "Sensitivity, specificity and avoidable workload of using a large language models for title and abstract screening in systematic reviews and meta-analyses", doi 10.1101/2023.12.15.23300018, full text (medRxiv JATS XML): Methods, Results, Discussion. The preprint differs from the published version (preprint: 22,666 citations, reference standards 1 and 2; published abstract: 22 665 citations, a balanced and a sensitive rule); check the published full text before citing method details that only the preprint gives. Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- introduction.tex: "Generative LLMs now screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, and LLM-based pipelines lead the CLEF TAR benchmark~\citep{wang2024zeroshot,jaumann2025lgar}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: NOT SUPPORTED (for "without labels from the review at hand"): per the preprint, prompts and program were developed on 10-20% of each review's citations against the authors' decisions, and the published abstract lists "Time needed to fine-tune prompt" and prompt-sensitive performance as limitations (published Methods not read: paywalled).)
- related_work.tex: "\paragraph{LLMs for screening.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, sometimes as an ensemble~\citep{sanghera2025ensembles}; a scoping review finds them ``not yet ready for use''~\citep{lieberum2025scoping}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- introduction.tex: "They are \emph{sensitive} to how criteria~\citep{delgado2025transforming} and prompts~\citep{cao2025prompt,tran2024sensitivity} are worded."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "\paragraph{LLMs for screening.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, sometimes as an ensemble~\citep{sanghera2025ensembles}; a scoping review of LLMs across systematic-review tasks finds few validated applications and calls them ``not yet ready for use''~\citep{lieberum2025scoping}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "\paragraph{Neural screening models.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt,sanghera2025ensembles}, and a scoping review finds them ``not yet ready for use''~\citep{lieberum2025scoping}."


## Excerpts (verbatim)

Published version, PubMed abstract: Objective, Setting, Measurements:

> OBJECTIVE: To investigate the sensitivity and specificity of GPT-3.5 Turbo, from OpenAI, as a single reviewer, for title and abstract screening in systematic reviews. DESIGN: Diagnostic test accuracy study. SETTING: Unannotated bibliographic databases from 5 systematic reviews representing 22 665 citations. PARTICIPANTS: None. MEASUREMENTS: A generic prompt framework to instruct GPT to perform title and abstract screening was designed.

Published version, PubMed abstract: Limitations:

> LIMITATIONS: Time needed to fine-tune prompt. Retrospective nature of the study, convenient sample of 5 systematic reviews, and GPT performance sensitive to prompt development and time.

medRxiv preprint v1, Methods, Prompt development:

> Each prompt was focused on one element of the PICOS framework and instructed the model to 1) extract relevant information from the title and abstract of citations retrieved from electronic searches and; 2) assess whether the extracted information corresponded to the criteria reported in the protocol of the systematic review (using the same words as those used in the protocol); and 3) give a recommendation to “include” or “exclude” the citation 26.

medRxiv preprint v1, Methods, Prompt development:

> Both prompts and the program were developed with 10 to 20% of citations by comparing the output from the model to the decisions from the authors of systematic reviews and optimizing the ability of the model to “rule out” citations.

medRxiv preprint v1, Methods, Avoidable workload:

> Time required for the use of GPT models for title and abstract screening involved 1) human screening for 20% of the number of citations retrieved from electronic searches and 2) a conservative and arbitrary quantity of 8 hours of work to adapt and fine-tune the prompt.

medRxiv preprint v1, Discussion:

> First, the tool functions as a zero-shot classifier: decision to exclude a citation is provided without prior training, using solely a prompt based on the PICOS elements reported in the protocol of the review 31.

## Evaluation datasets and metrics (verbatim)

Published version (Ann Intern Med 2024), PubMed abstract: Objective, Design, Setting, Measurements:

> OBJECTIVE: To investigate the sensitivity and specificity of GPT-3.5 Turbo, from OpenAI, as a single reviewer, for title and abstract screening in systematic reviews. DESIGN: Diagnostic test accuracy study. SETTING: Unannotated bibliographic databases from 5 systematic reviews representing 22 665 citations. PARTICIPANTS: None. MEASUREMENTS: A generic prompt framework to instruct GPT to perform title and abstract screening was designed. The output of the model was compared with decisions from authors under 2 rules. The first rule balanced sensitivity and specificity, for example, to act as a second reviewer. The second rule optimized sensitivity, for example, to reduce the number of citations to be manually screened.

Published version, PubMed abstract: Results:

> RESULTS: Under the balanced rule, sensitivities ranged from 81.1% to 96.5% and specificities ranged from 25.8% to 80.4%. Across all reviews, GPT identified 7 of 708 citations (1%) missed by humans that should have been included after full-text screening at the cost of 10 279 of 22 665 false-positive recommendations (45.3%) that would require reconciliation during the screening process. Under the sensitive rule, sensitivities ranged from 94.6% to 99.8% and specificities ranged from 2.2% to 46.6%. Limiting manual screening to citations not ruled out by GPT could reduce the number of citations to screen from 127 of 6334 (2%) to 1851 of 4077 (45.4%), at the cost of missing from 0 to 1 of 26 citations (3.8%) at the full-text level.

Published version, PubMed abstract: Limitations:

> LIMITATIONS: Time needed to fine-tune prompt. Retrospective nature of the study, convenient sample of 5 systematic reviews, and GPT performance sensitive to prompt development and time.

Preprint (medRxiv v1), 2.1 Data sources:

> Unannotated bibliographic databases from five systematic reviews conducted by researchers from Cochrane Austria, Germany and France were used in this study: 1) a review on the efficacy of primary treatment of confirmed COVID-19 in outpatient settings (Sommer et al., 2022) 22; 2) a review on the efficacy of outpatient treatment options for the omicron variant of SARS-CoV-2 (Sommer et al., 2023) 23; 3) a methodological review on the epidemiology and reporting characteristics of non-randomized studies of pharmacologic treatment (unpublished); 4) a review on the effects of dairy intake on intermediate disease markers in adults (Kiesswetter et al., 2023) 24; and 5) a Cochrane review on systemic pharmacological treatments for chronic plaque psoriasis (Sbidian et al., 2023) 25. In all systematic reviews, decisions to include a citation beyond title and abstract screening were performed by two reviewers in duplicate and independently. All systematic reviews were published after January 2022 and hence were not in the training data set from GPT 3.5-Turbo.

Preprint (medRxiv v1), 2.1 Data sources:

> Unannotated bibliographic databases contained the deduplicated list of citations (i.e., studies identified by their title and abstracts) retrieved from electronic search, the list of citations selected after examination of title and abstracts only, and the list of citations selected based on their full texts.

Preprint (medRxiv v1), 2.2 Prompt development:

> We used temperature hyperparameters of “0”, so as to have deterministic outputs.

Preprint (medRxiv v1), 2.2 Prompt development:

> Both prompts and the program were developed with 10 to 20% of citations by comparing the output from the model to the decisions from the authors of systematic reviews and optimizing the ability of the model to “rule out” citations. Final prompts were run on all citations through the application programming interface (API) of GPT. Final output for each review was a binary recommendation (Yes/No) to include or not each citation.

Preprint (medRxiv v1), 2.3 Evaluation of the performance:

> For each systematic review, we compared the recommendations from GPT models (considered as the index test) to rule-out citations based on title and abstract and the original decisions from the authors of the systematic review, at title and abstract level, (considered as the reference standard) by calculating the sensitivity and specificity with 95% confidence intervals.

Preprint (medRxiv v1), 2.3 Evaluation of the performance:

> We therefore considered two reference standards. Reference standard 1 was the original decisions from authors, after title and abstract screening. Reference standard 2 involved the reappraisal of all discrepancies between recommendations from GPT models and original decisions from authors (i.e., “over inclusion”, “missed citation because of a screening error” or “correct original decision”) 27,28.

Preprint (medRxiv v1), 2.3 Evaluation of the performance:

> Pooled estimates for sensitivity and specificity across all reviews were obtained using the bivariate model from Reitsma et al. for meta-analysis of diagnostic accuracy studies.

Preprint (medRxiv v1), 2.3 Evaluation of the performance:

> We performed a sensitivity analysis where the performance of GPT models was tested only in citations not used to fine-tune models (i.e., from 80 to 90% citations per review).

Preprint (medRxiv v1), 2.4 Avoidable workload:

> Avoidable workload was obtained by subtracting the time required for human screening and the time required to use GPT models in two hypothetical scenarios: 1) in systematic reviews and meta-analyses where two reviewers performed screening on title and abstract, one reviewer was replaced by the use of a GPT model; and 2) human screening on title and abstract was limited to citations which were not “ruled out” by a GPT model.

Preprint (medRxiv v1), 3.1 Systematic reviews:

> After screening of title and abstracts, 1,485 (6.5%) citations were included (ranging from 1.2% to 35%). After full-text screening, 432 (1.9%) citations were included (ranging from 0.1% to 4%) (Table 1).

Preprint (medRxiv v1), Table 2 title:

> Sensitivity and specificity of GPT models to rule out citations during title and abstract screening.

Preprint (medRxiv v1), 4 Discussion:

> First, the tool functions as a zero-shot classifier: decision to exclude a citation is provided without prior training, using solely a prompt based on the PICOS elements reported in the protocol of the review 31.
