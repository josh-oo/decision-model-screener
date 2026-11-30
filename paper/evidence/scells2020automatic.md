# scells2020automatic

Source: Scells, Zuccon, Koopman, Clark, The Web Conference 2020 (DOI 10.1145/3366423.3380185), abstract only (Semantic Scholar API record of the published abstract). The paper is open access (CC BY) at dl.acm.org, but the ACM PDF could not be fetched from this machine (HTTP 403). Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "Generating that query automatically~\citep{scells2020automatic} or with ChatGPT~\citep{wang2023chatgpt} gains precision at the cost of recall."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: NO ACCESS: the abstract describes the five-step formulation method but gives no precision or recall result; secondary evidence (wang2023chatgpt Table 4, CLEF) shows the automatically formulated Conceptual/Objective queries from the same line of work (Scells et al. 2020, IRJ, ref. [63] there) with lower precision than the original queries (0.0015/0.0002 vs 0.0207), so "gains precision" is likely wrong for this work.)
- related_work.tex: "The query can be formulated automatically from the review protocol~\citep{scells2020automatic} or written by ChatGPT, which gains precision at the cost of recall~\citep{wang2023chatgpt}."
  - OBSOLETE 2026-11-30: no longer cited in the paper (paragraph "Search without a Boolean query" dropped: automatic Boolean query formulation still depends on a Boolean query).


## Excerpts (verbatim)

Abstract:

> In this paper, we investigate the possibility of automatically formulating a Boolean query from the systematic review protocol. We propose a novel five-step approach to automatic query formulation, specific to Boolean queries in this domain, which approximates the process by which information specialists formulate queries.

> Automatic query formulation for systematic review literature search has several benefits: (i) it can provide reviewers with an indication of the types of studies that will be retrieved, without the involvement of an information specialist, (ii) it can provide information specialists with an initial query to begin the formulation process, (iii) it can provide researchers that perform rapid reviews with a method to quickly perform searches.

Secondary (wang2023chatgpt, arXiv:2302.03495v3, Section 2, on the companion work Scells et al. 2020, Information Retrieval Journal, ref. [63] there; not evidence for this paper's own results):

> To this end, Scells et al. [63] investigated automating these two query formulation procedures. The main finding of this line of research was that computationalising these procedures could not match the effectiveness of humans; however, further manual refinement of the automatically generated queries dramatically improved retrieval effectiveness.
