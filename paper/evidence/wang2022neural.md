# wang2022neural

Source: Wang, Scells, Koopman, Zuccon, ADCS 2022, arXiv:2212.09017 PDF (arxiv.org/pdf/2212.09017), full text: Sections 3, 4.1, 5.1–5.3, Tables 1–2, Figure 2. Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- introduction.tex: "Automating it has been studied for two decades, as citation classification~\citep{cohen2006reducing}, active learning~\citep{cormack2014evaluation,vandeschoot2021asreview} and ranking on shared benchmarks~\citep{kanoulas2019clef,wang2022neural}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- introduction.tex: "Automating it has been studied for two decades, as citation classification~\citep{cohen2006reducing}, active learning, first evaluated for legal e-discovery~\citep{cormack2014evaluation} and then for systematic reviews~\citep{vandeschoot2021asreview}, and ranking on shared benchmarks~\citep{kanoulas2019clef,wang2022neural}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- (2026-12-11) latex/sections/related_work.tex, "Trained screening models": "On CLEF TAR, \citet{wang2022neural} fine-tune BERT-based rankers on the training reviews and rank the records of a test review with its title as the query"
  (excerpts: Section 3, "In the fine-tuned setting, we further fine-tune the BERT model using the training portion in our dataset and then apply the resulting ranker ... on the test portion"; Section 4.1, "We use the title of the review for each topic as the query to rank documents.")


## Excerpts (verbatim)

Abstract:

> Screening prioritisation is the process of ranking the (unordered) set of retrieved documents, allowing assessors to begin the downstream processes of the systematic review creation earlier, leading to earlier completion of the review, or even avoiding screening documents ranked least relevant.

> In this paper, we apply several pre-trained language models to the systematic review document ranking task, both directly and fine-tuned.

Section 4.1, Dataset & Evaluation:

> We use three CLEF Technological Assisted Review (TAR) datasets to evaluate the effectiveness of the screening prioritisation task [18–20].

## Evaluation datasets and metrics (verbatim)

Section 3 (settings):

> In the fine-tuned setting, we further fine-tune the BERT model using the training portion in our dataset and then apply the resulting ranker on the screening prioritisation task on the test portion of the dataset. For fine-tuning, we experiment with BERT base, BERT fine-tuned on MS MARCO and BioBERT.

Section 4.1 Dataset & Evaluation:

> We use three CLEF Technological Assisted Review (TAR) datasets to evaluate the effectiveness of the screening prioritisation task [18–20]. The CLEF TAR datasets contain 50 systematic review topics in 2017 (20 training, 30 testing) [18] and 80 topics in 2018 (50 training, 30 testing) [20]. All topics in CLEF TAR 2017 and 2018 datasets are Diagnostic Test Accuracy (DTA) systematic reviews. The CLEF TAR 2019 dataset includes 40 intervention systematic review topics (20 training, 20 testing), 88 DTA topics (80 training, 8 testing), one prognosis review and one qualitative review [19]. For each topic, the collection contains the title of the review, the Boolean query used for document retrieval, the documents (retrieved by issuing the Boolean query), and the relevance labels for the documents (abstract-level and full-text level). Our experiments use the training and testing portions pre-defined in the above datasets. We use all systematic review topics from CLEF TAR 2017 and 2018. For CLEF TAR 2019, we only use intervention (2019-intervention) and DTA (2019-dta) topics as there is no training data for the other types of reviews.

> We use the title of the review for each topic as the query to rank documents.

> We consider only abstract-level relevance for our evaluation, as PubMed full-text is not publicly available from its index. We use the same evaluation measures as CLEF TAR: the rank position of the last relevant document in the ranking (Last_Rel), AP, Recall@𝑝% (𝑝 = 1,5,10,20), and Work Saved Over Sampling (WSS) at 𝑘% (𝑘 = 95%,100%). Intuitively, WSS@𝑘 measures the fraction of the screening workload saved if one stops examining the ranking once 𝑘% of the relevant documents have been found compared to screening the entire set of documents [5]. All evaluation measures are computed using the script provided in CLEF TAR 2018.

Table 1 and Table 2 captions:

> Table 1: Results obtained using pre-trained language models in a zero-shot setting.

> Table 2: Results obtained when using pre-trained language models in the fine-tuned setting.

Footnote 1 (zero-shot definition):

> We consider this a zero-shot method because fine-tuning is done for a different dataset than the target one, and a task of Adhoc web search is different to screening prioritisation.

Section 5.3 and Figure 2 caption (per-topic analysis):

> Thus, the average may be highly influenced by outliers, and because of this, we perform a deeper, topic-by-topic analysis of the results. In particular, we compare the BioBERT ranker to the best iterative run for the respective CLEF datasets. This analysis is shown in Figure 2 as a gain-loss plot.

> Figure 2: Per-topic effectiveness difference between BioBERT fine-tuned model and the best iterative runs for in CLEF TAR 2017 and 2018 (i.e., best active learning result of the year).

Section 5.2 (checkpoint):

> In fact, in Table 2, for each ranker, we reported the effectiveness of the last checkpoint – obtained after 100 fine-tuning epochs.
