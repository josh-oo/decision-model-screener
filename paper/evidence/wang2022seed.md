# wang2022seed

Source: Wang, Scells, Clark, Koopman, Zuccon, SIGIR 2022, arXiv:2204.03096v2 PDF, full text: abstract, Sections 1, 3.1. Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "\citet{scells2017collection} derive 94 topics from Cochrane reviews over about 26 million MEDLINE records, and \citet{wang2022seed} add the seed studies used to build the queries."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: the seed studies come with a new, separate collection of 40 topics (reviews by a Bond University information specialist), not added to the Scells et al. 2017 collection, which "add" next to scells2017collection suggests.)
- related_work.tex: "\citet{scells2017collection} derive 94 topics from Cochrane reviews over about 26 million MEDLINE records, and \citet{wang2022seed} release a 40-topic collection that includes the seed studies used to build each query."
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.


## Excerpts (verbatim)

Abstract:

> To aid query formulation, information specialists use a set of exemplar documents, called ‘seed studies’, prior to query formulation.

> Hence, we provide a test collection with real world seed studies used to assist with the formulation of queries.

Section 1, Introduction:

> To address this issue, this resource paper presents a new Information Retrieval test collection for systematic review literature search; our novel contribution is that our collection includes real seed studies for each systematic review topic.

Section 3.1, Topic Attributes:

> The basis of our collection comes from our co-author at the Bond Institute for Evidence-Based Healthcare, who is a senior information specialist. Each topic is a systematic reviews created using Boolean queries developed by our co-author over the past five years. We were provided unstructured data that we organised into 40 topics.

> Specifically, the PubMed Boolean query, the date restrictions applied to the search (i.e., used to restrict which studies are retrieved based on the publication date), and the seed studies used to assist in the development of the query.
