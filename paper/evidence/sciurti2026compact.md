# sciurti2026compact

Source: Sciurti et al., Research Synthesis Methods 17(2):332-347 (doi 10.1017/rsm.2025.10044), version of record, full text from Europe PMC (PMC12873614, fullTextXML): abstract, Methods, Results, Tables 2 and 4, Discussion. Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- introduction.tex: "They are \emph{costly}: most studies use large closed models, pipelines on open models need tens of billions of parameters and thousands of GPU hours~\citep{jaumann2025lgar}, and compact models still take hours per review~\citep{sciurti2026compact}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: "hours" holds only for the larger reviews (Llama 3.1 8B ~1 h 4 min and ~3 h 11 min, Gemma 2 9B ~1 h 28 min and ~4 h 15 min for 7,693 and 21,116 records); the smallest review (1,757 records) took ~14-20 min (Table 4), on one workstation GPU (RTX A2000 12 GB) via Ollama; GPT-4o mini took at most ~42 min.)
- related_work.tex: "Compact models of 8--9B parameters reach high sensitivity but low precision~\citep{sciurti2026compact}."
- introduction.tex: "They are \emph{costly}: most studies use large closed models, the strongest open-model pipeline uses a 70B LLM and its experiments took about 11{,}000 GPU hours~\citep{jaumann2025lgar}, and compact 8--9B models run locally took up to four hours for a review of 21{,}000 records~\citep{sciurti2026compact}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- introduction.tex: "But they are costly: the strongest open-model pipeline uses a 70B LLM and its experiments took about 11{,}000 GPU hours~\citep{jaumann2025lgar}, and compact 8--9B models run locally took up to four hours for a review of 21{,}000 records~\citep{sciurti2026compact}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- discussion.tex: "Prompted compact models of 8--9B parameters reach high sensitivity only at low precision~\citep{sciurti2026compact}; at 95\% abstract-level sensitivity the fine-tuned 0.8B model screens out 82\% of the irrelevant records."
  - OBSOLETE 2026-12-14: sentence removed with the Discussion rewrite (user); the work is no longer cited in the main text (only in the commented-out landscape table).


## Excerpts (verbatim)

Abstract:

> The aim of this study is to assess the feasibility, accuracy, and workload reduction by three compact LLMs (GPT-4o mini, Llama 3.1 8B, and Gemma 2 9B) in screening titles and abstracts.

Abstract:

> Across the systematic reviews, LLMs achieved high sensitivity (up to 100%) and low precision (below 10%) for records included by full text. Specificity and workload savings improved at higher thresholds, with the 50- and 75-rating thresholds offering optimal trade-offs. GPT-4o-mini, accessed via application programming interface, was the fastest model (~40 minutes max.) and had usage costs ($0.14–$1.93 per review). Llama 3.1-8B and Gemma 2-9B were run locally in longer times (~4 hours max.) and were free to use.

Methods, Statistical analysis (hardware):

> All computations were run on a 13th Gen Intel® Core™ i9-13900K 3.00 GHz CPU with 64 GB RAM and a NVIDIA RTX A2000 12GB RAM GPU, on a 64-bit Windows 11 Pro system.

Results 3.1, Characteristics of systematic reviews:

> The VL systematic review screened 1,757 records by title and abstract, published between 1976 and 2022.

Results 3.1, Characteristics of systematic reviews:

> The AB systematic review had the largest number of records screened, 21,116 (published between 1956 and 2023), of which 322 (1.5%) were included after screening by title and abstract, and 25 (0.1%) after the screening by full-text. In the COVID-19 systematic review, 7,693 records were screened by title and abstract (published between 1985 and 2024), 72 (0.9%) of which were included after title/abstract screening, and 37 (0.5%) after full-text screening.

Results 3.4, Invalid responses, requests per minute, overall time to responses, and costs:

> GPT-4o mini had the highest responses per minute rate (500 per minute), leading to the shortest overall time to responses (~3 minutes for VL, ~42 minutes for AB, and ~ 15 minutes for COVID-19 systematic reviews, respectively). Llama 3.1 8B had a consistent response rate of ~110–118 per minute across all reviews, with the overall time notably longer, especially for the AB review (~3 hours 11 minutes). Gemma 2 9B had the slowest response rate (~82–87 per minute) and the longest times across all three reviews, reaching the longest observed overall time in the AB review (~4 hours 15 minutes).

Discussion:

> Conversely, LLMs were also found to be highly imprecise, tending to overinclude irrelevant records.

## Evaluation datasets and metrics (verbatim)

Abstract:

> Records were sourced from three previously published systematic reviews and LLMs were requested to rate each record from 0 to 100 for inclusion, using a structured prompt. Predefined 25-, 50-, 75-rating thresholds were used to compute performance metrics (balanced accuracy, sensitivity, specificity, positive and negative predictive value, and workload-saving). Processing time and costs were registered.

Methods 2.1 Data collection:

> Records were sourced from three previously published systematic reviews. In brief, the first systematic review explored the association between vaccine literacy and vaccination intention/status (VL, hereinafter), 22 while the second review investigated the impact of antibiotic exposure on antibiotic-resistant Acinetobacter baumannii isolation (AB, hereinafter). 23 The third systematic review examined the efficacy of vitamin supplements in managing and preventing COVID-19 (COVID-19, hereinafter). 24 Each record was originally screened by title/abstract, and subsequently by full-text and manually labeled as included or excluded by two authors. Disagreements were resolved by a third author. Residual duplicate records were removed from the AB and COVID-19 reviews.

Methods 2.1 Prompt engineering:

> Both context and instructions were tailored for each systematic review. A zero-shot prompting approach was employed, that is, examples of included and excluded records were not provided, and exclusion criteria were avoided to prioritize sensitivity. 12 , 26

Methods 2.1 Interaction with LLMs:

> It was accessed via OpenAI’s API using the oaii R package (ver. 0.5.0) 28 (GPT-4o mini ver. 2024-07-18, last date of training October 2023). 29 In contrast, Llama 3.1 8B and Gemma 2 9B are open-source models, with 8 and 9 billion parameters and developed by Meta and Google, respectively, which can be downloaded and run on local machines, with processing times heavily dependent on the hardware capabilities. 30 , 31 Llama 3.1 8B (id. 365c0bd3c000, last date of training December 2023) 32 and Gemma 2 9B (id. ff02c3702f32, last date of training not disclosed) 33 were accessed locally via the Ollama application (ver. 0.5.1), 34 using the rollama R package (ver. 0.2.0). 35

Methods 2.1 Interaction with LLMs:

> Invalid responses, that is, those different from a number between 0 and 100, were registered and set to 0. Records without abstract were not excluded. If a records’ abstract was missing, only the title was used in the structured prompt.

Methods 2.2 Statistical analysis:

> Performance metrics were calculated using predefined inclusion thresholds at the 25-, 50-, and 75-rating, for each of the three models and estimated against both the original author-labeled screening by title/abstract as the reference standard. In addition, for each of the three predefined thresholds, inclusion decisions by each model were combined using a majority voting ensemble strategy, where the final inclusion decision is based on the majority, i.e., the most frequent, decision of the three models. 38 Moreover, we used original author-labeled screening by full-text as an additional reference standard for a sensitivity analysis. 39 This aimed to verify whether all relevant articles would be included by the models regardless of their performance on title and abstract screening, as truly relevant articles are those included after full-text screening.

Methods 2.2 Statistical analysis:

> As suggested by Syriani et al. 11 performance metrics included sensitivity, specificity, positive predictive value (PPV), negative predictive value (NPV), balanced accuracy, and workload saving.

Methods 2.2 Statistical analysis:

> Finally, workload saving is nonstandard metric to evaluate workload reduction by automated screening tools, expressing records correctly excluded by the model, out of the total number of screened records. 11

Methods 2.2 Statistical analysis:

> As a supplementary analysis, Receiver Operating Characteristic (ROC) curves were plotted, and the area under the curve (AUC) was calculated for each model, using the pROC R package (ver. 1.18.5). 41 With records assigned a number ranging from 0 to 100, thresholds for inclusion could be defined. Optimal thresholds for inclusion were determined according to the Closest Top-Left method, and performance metrics were computed using the selected thresholds.

Methods 2.2 Statistical analysis:

> Datasets and R code are available on Open Science Framework (OSF) (https://osf.io/kjnwt). 42

Results 3.1 Characteristics of systematic reviews:

> The VL systematic review screened 1,757 records by title and abstract, published between 1976 and 2022. In all, 64 records (3.6%) were included after title/abstract screening, and 18 (1.0%) were included after full-text screening. The AB systematic review had the largest number of records screened, 21,116 (published between 1956 and 2023), of which 322 (1.5%) were included after screening by title and abstract, and 25 (0.1%) after the screening by full-text. In the COVID-19 systematic review, 7,693 records were screened by title and abstract (published between 1985 and 2024), 72 (0.9%) of which were included after title/abstract screening, and 37 (0.5%) after full-text screening.

Table 2, caption:

> LLM performance metrics, expressed as percentage (%), by systematic review

Table 2, first block header:

> Records screened by title/abstract used as a reference

Table 2, threshold column headers:

> 25-rating threshold | 50-rating threshold | 75-rating threshold

Table 2, metric column headers:

> bAcc | Sens | Spec | PPV | NPV | WS

Table 2, second block header:

> Records screened by full-text used as a reference

Table 4, caption:

> Characteristics of LLMs, invalid responses, responses per minute, overall time to responses and overall costs, by LLM and systematic review

Discussion, limitations:

> On a similar note, we adopted a zero-shot prompting strategy, which is considered the simplest and most conservative. 11 , 12
