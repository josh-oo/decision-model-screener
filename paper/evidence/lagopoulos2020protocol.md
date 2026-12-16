# lagopoulos2020protocol

Source: Lagopoulos and Tsoumakas, "From Protocol to Screening: A Hybrid Learning Approach for Technology-Assisted Systematic Literature Reviews", arXiv 2011.09752v1 (19 Nov 2020; no journal reference on arXiv), full text via ar5iv (https://ar5iv.labs.arxiv.org/html/2011.09752): Abstract, Introduction (contributions), Sections 3.1, 3.3, 4.1, 4.2. Retrieved 2026-12-08.

## Supports (our text)

- latex/sections/related_work.tex: "Two later studies used its topics. [...] \citet{lagopoulos2020protocol} retrieve with BM25 from the review's title and objectives, then rerank with learning to rank and with relevance feedback from the reviewer's screening of the review at hand, which our zero-shot setting excludes."
  - "used its topics": they use the CLEF TAR 2019 reviews (Section 4.1, "Task 2" data, which shares its reviews with Subtask 1) and search PubMed without a Boolean query (Abstract, Sections 3.1, 4.2). They do not call their setting Subtask 1.
- (2026-12-16) latex/sections/related_work.tex: "Two later studies address this setting and search all of PubMed." (first version: "used its topics and, like us, search all of PubMed.") Supported by Section 4.2 ("the Elasticsearch search engine along with the PubMed 2019 annual baseline").
- (2026-12-16) latex/sections/related_work.tex: "\citet{lagopoulos2020protocol} retrieve with BM25 from the review's title and objectives and rerank with learning to rank and the reviewer's relevance feedback. Neither study involves an LLM-based screening model." (The reranking half was cut again the same day; the sentence now ends "Neither study involves an LLM-based screening model, so how such a search combines with zero-shot LLM screening remains open.") Supported by Sections 3.1 (BM25), 4.2 (LambdaMart as inter-review ranker) and 3.3 ("a simple supervised learning model that is continuously (re)trained based on the reviewer's relevance feedback").

## Excerpts (verbatim)

Abstract:

> We present a novel method for TAR that implements a full pipeline from the research protocol to the screening of the relevant papers. Our pipeline overcomes the need of a Boolean query constructed by specialists and consists of three different components: the primary retrieval engine, the inter-review ranker and the intra-review ranker, combining learning-to-rank techniques with a relevance feedback method. In addition, we contribute an updated version of the Task 2 of the CLEF 2019 eHealth Lab dataset, which we make publicly available.

Introduction (contributions):

> it relies solely on the protocol of a systematic review, overcoming the need for constructing a specialized Boolean query (preparation).

Section 3.1, Primary Retrieval Engine:

> In the first step of our approach, an initial retrieval of the relevant documents is performed using a traditional IR system based on the BM25 score. The title and the objectives of the systematic review, as defined in its protocol, are separately given as queries to the IR system. The final ranked list of documents is the combination of the retrieved documents from both queries.

Section 3.3, Intra-Review Ranker:

> The intra-review ranker is the last component and last step of our approach and employs the screening process conducted by the researcher, during the appraisal stage. This step consists of a simple supervised learning model that is continuously (re)trained based on the reviewer's relevance feedback.

Section 4.1, Data:

> Our data come from Task 2, TAR in Empirical Medicine, of CLEF e-health lab series from 2019, which extends the data of the 2017 and 2018 versions of the lab. (Kanoulas et al., 2017, 2018, 2019). The training set consists of 90 systematic reviews: 70 Diagnostic Test Accuracy (DTA) studies, and 20 Intervention studies. The test set includes 7 DTA, 16 Intervention, 2 Qualitative, and 1 Prognosis studies.

Section 4.2, Hybrid Learning Implementation:

> As our primary retrieval engine, we use the Elasticsearch search engine along with the PubMed 2019 annual baseline.

> For each systematic review, we submit two queries to the Elasticsearch using the title or the objectives of an SLR's protocol.

> For the second component of our approach, the inter-review ranker, we use the LambdaMart algorithm

(Footnote markers 7 and 8 after "Elasticsearch search engine" and "annual baseline" omitted. The last excerpt ends mid-sentence; it continues with the implementation library.)
