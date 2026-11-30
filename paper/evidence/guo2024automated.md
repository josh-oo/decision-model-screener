# guo2024automated

Source: Guo et al., J Med Internet Res 2024;26:e48996 (doi 10.2196/48996), version of record, full text from Europe PMC (PMC10818236, fullTextXML): abstract, Methods, Results, Tables 1 and 3, Textbox 1, Acknowledgments. Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- introduction.tex: "Generative LLMs now screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, and LLM-based pipelines lead the CLEF TAR benchmark~\citep{wang2024zeroshot,jaumann2025lgar}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- related_work.tex: "\paragraph{LLMs for screening.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, sometimes as an ensemble~\citep{sanghera2025ensembles}; a scoping review finds them ``not yet ready for use''~\citep{lieberum2025scoping}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- introduction.tex: "Generative LLMs now screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,cao2025prompt}, and LLM-based rankers are the strongest methods on CLEF TAR that use no labels of the review~\citep{jaumann2025lgar}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "\paragraph{LLMs for screening.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, sometimes as an ensemble~\citep{sanghera2025ensembles}; a scoping review of LLMs across systematic-review tasks finds few validated applications and calls them ``not yet ready for use''~\citep{lieberum2025scoping}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- introduction.tex: "Generative LLMs can screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,cao2025prompt}, and LLM-based rankers are the strongest methods on CLEF TAR that use no labels of the review~\citep{jaumann2025lgar}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "Generative LLMs can screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,cao2025prompt}."
- related_work.tex: "\paragraph{Neural screening models.} Most LLM screening studies prompt large, closed generative models for an include/exclude decision on a few reviews~\citep{guo2024automated,tran2024sensitivity,cao2025prompt,sanghera2025ensembles}, and a scoping review finds them ``not yet ready for use''~\citep{lieberum2025scoping}."


## Excerpts (verbatim)

Abstract, Methods:

> We introduce a novel workflow using the Chat GPT and GPT-4 APIs for screening titles and abstracts in clinical reviews. A Python script was created to make calls to the API with the screening criteria in natural language and a corpus of title and abstract data sets filtered by a minimum of 2 human reviewers. We compared the performance of our model against human-reviewed papers across 6 review papers, screening over 24,000 titles and abstracts.

Methods, Overview:

> Subsequently, we created a Python script that provides the screening criteria for each paper to the OpenAI Chat GPT or GPT-4 API, depending on the input token length. We then passed each paper to the API using a consistent instruction prompt to determine whether a paper should be included or excluded based on the contents of its title and abstract.

Methods, App Creation:

> Given a data set, df_info, containing information about inclusion and exclusion criteria of the data sets containing titles and abstracts to be reviewed, the app calls the OpenAI GPT API to classify each paper to be screened as either included or excluded.

## Evaluation datasets and metrics (verbatim)

Abstract, Methods:

> We introduce a novel workflow using the Chat GPT and GPT-4 APIs for screening titles and abstracts in clinical reviews. A Python script was created to make calls to the API with the screening criteria in natural language and a corpus of title and abstract data sets filtered by a minimum of 2 human reviewers. We compared the performance of our model against human-reviewed papers across 6 review papers, screening over 24,000 titles and abstracts.

Abstract, Results:

> Our results show an accuracy of 0.91, a macro F1-score of 0.60, a sensitivity of excluded papers of 0.91, and a sensitivity of included papers of 0.76.

Methods, Overview:

> In our study, we obtained a corpus of title and abstract data sets that have already been filtered by a minimum of 2 human reviewers to train our model (Figure 1). Subsequently, we created a Python script that provides the screening criteria for each paper to the OpenAI Chat GPT or GPT-4 API, depending on the input token length. We then passed each paper to the API using a consistent instruction prompt to determine whether a paper should be included or excluded based on the contents of its title and abstract. The overall accuracy (computed by dividing papers selected by both GPT and human reviewers by the total number of papers), sensitivity of both included and excluded papers, and interrater reliability through Cohen κ and prevalence-adjusted and bias-adjusted κ (PABAK) were computed against the human-reviewed papers:

Methods, Overview (after Figure 1):

> All data and code are available in Mendeley data sets [27].

Methods, Data Collection:

> To validate our proposed inclusion and exclusion methodology, we obtained 6 title and abstract screening data sets from different systematic and scoping reviews previously published by the authors of this study, each screened by 2 independent reviewers with conflicts resolved through consensus. These projects cover various medical science topics and vary in size, methodology, and complexity of screening criteria (Table 1 and Table S1 in Multimedia Appendix 1 [28-33]). We obtained the inclusion and exclusion decision from expert reviewers for each title and abstract entry, as well as the criteria provided to the expert reviewers during the screening process.

Table 1, caption:

> Included studies and their characteristics. The first 5 data sets are systematic reviews with meta-analyses. The last study is a scoping review.

Table 1, header row:

> Study title | Data set name | Included studies (538/24,307), n/N | Study type | Study topic

Table 1, row 1 (study title | data set name | included/N | study type | study topic):

> Efficacy and Safety of Ivermectin for the Treatment of COVID-19: A Systematic Review and Meta-Analysis [29] | IVM^a | 35/279 | Systematic review and meta-analysis of randomized and nonrandomized trials | COVID-19 treatment and antimalarials

Table 1, row 5:

> Comparative Efficacy of Adjuvant Non-Opioid Analgesia in Adult Cardiac Surgical Patients: A Network Meta-Analysis [33] | NOA^e | 354/14,771 | Systematic review and meta-analysis of randomized and nonrandomized trials | Postoperative pain and analgesics

Table 1, row 6 (from the data set name cell onward):

> LLM | 23/2870 | Scoping review | Machine learning in clinical medicine

Textbox 1 (prompt given to the GPT API):

> Instructions: You are a researcher rigorously screening titles and abstracts of scientific papers for inclusion or exclusion in a review paper. Use the criteria below to inform your decision. If any exclusion criteria are met or not all inclusion criteria are met, exclude the article. If all inclusion criteria are met, include the article. Only type “included” or “excluded” to indicate your decision. Do not type anything else.

Methods, Assessment and Data Analysis:

> After the app was run on all data sets included in our analysis, the following metrics were computed: accuracy, macro F1-score, sensitivity for decision tags, κ, and PABAK.

Results:

> On the nonopioid analgesia (NOA) data set (354/14,771 included abstracts), the model ran for 643 minutes and 50.8 seconds, with an approximate cost of US $25.

Table 3, caption:

> Performance of generative pretrained transformer (GPT) in screening titles and abstracts against a human reviewer’s ground truth. κ (human) is the agreement between 2 independent human reviewers. κ (screen) is the agreement between GPT and the final papers included and excluded in each data set.

Table 3, header row:

> Data set | Accuracy | Macro F1-score | Sensitivity (included) | Sensitivity (excluded) | κ (human) | κ (screen) | PABAK^a

Acknowledgments:

> We would like to acknowledge the following expert reviewers for providing the screening decisions in the review data sets used in this study and for agreeing to make the data sets publicly available:
