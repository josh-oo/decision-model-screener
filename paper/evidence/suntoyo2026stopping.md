# suntoyo2026stopping

Source: Suntoyo et al., JMIR Preprints, doi 10.2196/preprints.113069; abstract only (Crossref and OpenAlex metadata).
The full text was not accessible (preprints.jmir.org returned no article text to automated access; not in Europe
PMC). Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- related_work.tex: "For screening, the proprietary model Jev matched generative LLMs on two reviews at a fraction of their cost~\citep{matsui2026jev}, ranked records of 128 reviews within 0.011 AUC of a frontier LLM at about 1/700 of its cost~\citep{jo2026labelfree}, and has been combined with embedding-ordered screening and a stopping rule~\citep{suntoyo2026stopping}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: NO ACCESS: only the abstract is available; it describes cosine-similarity (embedding) ordering, screening with "System-One Nouls" (TypeSafe's API primitive) and a consecutive-exclude stopping rule with "the proprietary decision endpoint used here", but does not name Jev.)
- related_work.tex: "For screening, the proprietary model Jev matched generative LLMs on two reviews at a fraction of their cost~\citep{matsui2026jev}, and scored records of 128 reviews and, on 1{,}999 held-out records, came within 0.011 AUC of a frontier LLM at about 1/700 of its list-price cost~\citep{jo2026labelfree}; a proprietary System One decision endpoint has also been combined with embedding-ordered screening and a stopping rule~\citep{suntoyo2026stopping}."
- discussion.tex: "A per-review stopping rule could close this gap; a rule that stops after a run of consecutive excludes has been combined with a proprietary decision endpoint~\citep{suntoyo2026stopping}, and our open models make it possible to test such rules on the full ranking without per-call cost."
  - OBSOLETE 2026-12-14: Discussion rewritten (user); current text below.
- discussion.tex (2026-12-14): "A per-review stopping rule could close the gap. One that stops after a run of consecutive excludes has been combined with a proprietary decision endpoint~\citep{suntoyo2026stopping}; open models allow testing such rules on the full ranking without per-call cost." Same excerpts.
  - OBSOLETE 2026-12-14 (evening): paragraph rewritten around the active-learning comparison (user TODO in paper commit 8847ab6); the Discussion no longer cites this work. Still cited in related_work.tex and the landscape table.


## Excerpts (verbatim)

Abstract, METHODS:

> The SOCES framework operates over a pre-indexed vector corpus stored in a vector database (PostgreSQL with pgvector) or in columnar Parquet embedding archives. Candidate citations are ranked by cosine similarity to the systematic review objective and screened sequentially using non-autoregressive typed prospective propositions (System-One Nouls). Rather than enforcing an arbitrary numeric similarity floor, SOCES terminates screening dynamically after n consecutive proposition rejections (P < .50), resetting the counter on each inclusion.

Abstract, CONCLUSIONS:

> Planned extensions include prospective multi-database evaluation, hybrid integration with citation graph engines, and investigation of open-weight locally deployable scorers as alternatives to the proprietary decision endpoint used here.

## Evaluation datasets and metrics (verbatim)

Abstract, OBJECTIVE:

> To formulate and evaluate Similarity-Ordered Consecutive-Exclude Screening (SOCES), an adaptive consecutive-exclude stopping framework for typed probabilistic title and abstract screening that replaces a fixed similarity threshold with an interpretable stopping parameter while maintaining high clinical recall.

Abstract, METHODS:

> Candidate citations are ranked by cosine similarity to the systematic review objective and screened sequentially using non-autoregressive typed prospective propositions (System-One Nouls). Rather than enforcing an arbitrary numeric similarity floor, SOCES terminates screening dynamically after n consecutive proposition rejections (P < .50), resetting the counter on each inclusion. We evaluated SOCES across sweeps of n in {5, 10, 20, 30, 50, 100} on a 66-review medical benchmark. Performance was assessed via dual macro- and micro-aggregation of sensitivity, precision, inference call savings, and workload reduction.

Abstract, RESULTS:

> Across 66 benchmark systematic reviews, SOCES with optimal stopping parameter n = 100 achieved 96.69% macro-average recall (95% CI 94.85%-98.14%) and 97.48% micro-average recall at 19.30% precision across 57,741 model calls. Early termination triggered in all 66 of 66 reviews within the validation corpus. When projected onto an unstopped real-world baseline of 15,957 candidates per review, the n = 100 parameter yielded a 94.52% reduction in total inference calls (saving 995,421 calls relative to the 1,053,162 unstopped baseline).

Abstract, CONCLUSIONS:

> Planned extensions include prospective multi-database evaluation, hybrid integration with citation graph engines, and investigation of open-weight locally deployable scorers as alternatives to the proprietary decision endpoint used here.
