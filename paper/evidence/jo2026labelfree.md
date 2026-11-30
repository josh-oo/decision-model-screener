# jo2026labelfree

Source: Jo, Lee & Lee, medRxiv preprint doi 10.64898/2026.10.09.26365173, version posted October 12, 2026; full text
PDF (abstract, Results, Methods, Table 1-3 and figure legends). Retrieved 2026-11-25. Excerpts for the Supports claims: abstract, Introduction, Results (Comparison with generative LLMs), Methods (Study design, Comparators).

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- introduction.tex: "First studies show that the proprietary decision model Jev screens as well as generative LLMs at a fraction of their cost~\citep{matsui2026jev,jo2026labelfree}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: Jev was 0.011 AUC (95% CI 0.005-0.019) below the strongest LLM, Claude Opus 5.5, and above GPT-4o-mini and DeepSeek-V3.1; the authors call this "comparably" (pre-set criterion C2 met), so "as well as" slightly overstates it relative to the best LLM.)
- related_work.tex: "For screening, the proprietary model Jev matched generative LLMs on two reviews at a fraction of their cost~\citep{matsui2026jev}, ranked records of 128 reviews within 0.011 AUC of a frontier LLM at about 1/700 of its cost~\citep{jo2026labelfree}, and has been combined with embedding-ordered screening and a stopping rule~\citep{suntoyo2026stopping}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: 128 reviews were scored overall, but the comparison with the frontier LLM (within 0.011 AUC, about 1/700 of the cost) was made on 1999 held-out records from the 23 held-out reviews, not on the records of 128 reviews; the cost ratio compares Jev in ten-record batches with Claude Opus 5.5 list-price equivalent.)
- introduction.tex: "First studies show that the proprietary decision model Jev screens comparably with generative LLMs at a fraction of their cost~\citep{matsui2026jev,jo2026labelfree}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "For screening, the proprietary model Jev matched generative LLMs on two reviews at a fraction of their cost~\citep{matsui2026jev}, and scored records of 128 reviews and, on 1{,}999 held-out records, came within 0.011 AUC of a frontier LLM at about 1/700 of its list-price cost~\citep{jo2026labelfree}; a proprietary System One decision endpoint has also been combined with embedding-ordered screening and a stopping rule~\citep{suntoyo2026stopping}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- introduction.tex: "Decision models, which return a probability from a single forward pass instead of generating text, screen comparably with generative LLMs at a fraction of their cost~\citep{matsui2026jev,jo2026labelfree}, but so far only with the proprietary model Jev."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "Decision models, which return a probability from a single forward pass, screen comparably at a fraction of the cost~\citep{matsui2026jev,jo2026labelfree}, but so far only with the proprietary model Jev."
- related_work.tex: "For screening, the decision model Jev screened about as well as generative LLMs at a fraction of their cost~\citep{matsui2026jev,jo2026labelfree}, but it is proprietary and cannot be adapted to the task."


## Excerpts (verbatim)

Abstract:

> Jev, a low-cost AI decision model, scores records against eligibility criteria without screening labels. We scored 169,982 records from 128 reviews and, after tuning on development reviews, evaluated 23 held-out reviews once and 31 Cochrane reviews post hoc. Jev outranked the best free ranker in all 23 held-out reviews (mean AUC 0.966 vs 0.831) and came within 0.011 AUC of Claude Opus 5.5 on 1999 records at about 1/700 of its list-price cost (US$0.02/1000 records).

Results, Comparison with generative LLMs (p. 3):

> Of the 2002 held-out records selected for this comparison (Methods), 1999 were scored by all models; the requests to Claude Opus 5.5 for the other three were refused. The mean AUC was 0.962 for Jev, 0.973 for Claude Opus 5.5, 0.937 for GPT-4o-mini, and 0.919 for DeepSeek-V3.1 (Fig. 2b). Jev exceeded GPT-4o-mini by 0.025 (95% CI 0.010–0.040) and was 0.011 (0.005–0.019) below Claude Opus 5.5; these results met criterion C2.

Results, Comparison with generative LLMs (p. 3):

> Jev cost $0.020 per 1000 records in ten-record batches and $0.042 with single-record requests. With single-record requests, GPT-4o-mini cost $0.11, DeepSeek-V3.1 $0.16, and Claude Opus 5.5 $14.65 at list-price equivalent (Supplementary Note 2).

Introduction (p. 2):

> We asked whether it ranks records better than free rankers (criterion C1) and comparably with generative LLMs (C2)

Methods, Study design (p. 8):

> C2 required non-inferiority to GPT-4o-mini, with the lower 95% confidence limit of the difference above −0.02, and an AUC deficit to Claude Opus 5.5 of at most 0.03 on the point estimate.

Methods, Comparators (p. 10):

> Because the gateway limited each chat model to five requests per minute, the LLMs were compared on 2002 held-out records comprising all 597 included studies and 1405 excluded records sampled at about 4.3% per review, drawn before the held-out evaluation (Supplementary Note 15).

## Evaluation datasets and metrics (verbatim)

Abstract:

> Jev, a low-cost AI decision model, scores records against eligibility criteria without screening labels. We scored 169,982 records from 128 reviews and, after tuning on development reviews, evaluated 23 held-out reviews once and 31 Cochrane reviews post hoc. Jev outranked the best free ranker in all 23 held-out reviews (mean AUC 0.966 vs 0.831) and came within 0.011 AUC of Claude Opus 5.5 on 1999 records at about 1/700 of its list-price cost (US$0.02/1000 records). Combined with active learning, it raised work saved at 95% recall from 0.659 to 0.806.

Methods, Data sources (p. 8):

> SYNERGY+. The primary data source was SYNERGY+ (version 3.0),30 an open collection of systematic reviews with search results, final inclusion labels, and eligibility criteria. It was downloaded with the synergy-dataset package (version 2.2), whose default export contains only open-access records with a valid abstract and omits reviews with fewer than three such included records.

> We used the official split of the package, which assigns 91 development and 23 held-out reviews. Development analyses used the 73 development reviews with at most 2000 records (Table 1), to limit the number of model requests. The primary label was final inclusion; 12 held-out reviews also report title and abstract decisions.

> CLEF 2019. The post-hoc external validation used the 31 Cochrane reviews of the CLEF 2019 Technology Assisted Reviews test set.31 Topics and relevance files were taken from the public repository of the task (task 2, test set), and 82,418 of 82,421 PubMed records were retrieved by PMID, of which 882 were relevant at the CLEF content (full-text) level. We call this label the CLEF content-level label

Methods, Data sources, Pilot review (pp. 8-9):

> Pilot review. The pilot review is a systematic review by our group of genetic variants and domain-specific cognitive function in the Alzheimer's disease continuum

Table 1 (Characteristics of the review collections), footnote:

> SYNERGY+ reviews span medicine, psychology, and computer science, and their positive records are finally included studies.

> *Eight diagnostic test accuracy, 20 intervention, one prognosis, and two qualitative reviews; three reviews had no content-relevant record among retrievable records and were used only with title and abstract labels

Methods, Model, access, and provenance (p. 9):

> For a yes or no question about a block of text, it returns a score between 0 and 1 that the vendor describes as a calibrated probability;21 we used it as a zero-shot classifier.

Methods, Prompts and input formatting (p. 9):

> All models received a criteria block followed by a record block, and no screening label was sent to any model.

Methods, Comparators (pp. 10-11):

> Free zero-shot rankers scored each record by its similarity to the criteria text with TF-IDF, BM25, and two sentence-embedding models (all-MiniLM-L6-v2 and bge-base-en-v1.532).

> LLMs. The generative LLMs, used as zero-shot classifiers, were GPT-4o-mini (OpenAI), DeepSeek-V3.1 (DeepSeek), and Claude Opus 5.5 (Anthropic).

> Active learning. Active learning was simulated with the default model of ASReview4 (elas_u4)

Methods, Outcomes (pp. 11-12):

> The primary outcomes were the AUC, work saved over sampling at 95% recall (WSS@95),2 and, for stopping rules, reliability (the proportion of reviews with recall of at least 95%) and workload (the proportion of records read). AUC was computed per review with scikit-learn, with tied scores receiving mid-ranks. WSS@95=1−k95/N−0.05, where k95 is the rank of the ⌈0.95n⌉-th of the n included records, so that in reviews with at most 19 included records 95% recall means all included records. A secondary outcome was WSS@100=1−k100/N. Post hoc, we also computed the average time to discovery,5 the proportion of records screened when an included study is found, averaged across included studies. Mean average precision13 and the true negative rate at 95% recall,34 which are reported only in the Supplementary Information, are defined in Supplementary Note 19.

Methods, Statistical analysis (p. 12):

> Metrics were computed within each review, averaged over seeds for simulations, and then averaged across reviews.

> calibration was assessed with the observed-to-expected ratio and the slope of a logistic recalibration model,38

Results, Comparison with generative LLMs (p. 3):

> Jev cost $0.020 per 1000 records in ten-record batches and $0.042 with single-record requests.

Results, Stopping (p. 4):

> Post hoc, against title and abstract labels, the threshold kept recall at 95% or higher in seven of 12 held-out reviews (Fig. 5b). In these 12 reviews, the AUC of Jev was 0.903 against title and abstract labels and 0.962 against final inclusion (Supplementary Note 5).

Figure legends, Fig. 2 and Fig. 3:

> a) Area under the receiver operating characteristic curve (AUC) of Jev against that of bge-base, the best of four free rankers evaluated, in each of the 23 held-out SYNERGY+ reviews (filled diamonds) and the 28 Cochrane reviews with at least one content-relevant record (open circles, post hoc).

> c) Work saved over sampling at 95% recall (WSS@95) per review; grey lines join the values of one review, and black bars and the numbers above them are means over reviews.

Table 2 caption and Table 3 caption:

> Table 2 Outcomes on the 23 held-out reviews against the decision criteria

> Table 3 Stopping options in the held-out and Cochrane reviews
