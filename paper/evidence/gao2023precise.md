# gao2023precise

Source: Gao, Ma, Lin, Callan, "Precise Zero-Shot Dense Retrieval without Relevance Labels", ACL 2023 (Volume 1: Long
Papers), pp. 1762–1777, doi 10.18653/v1/2023.acl-long.99: abstract on the ACL Anthology page
https://aclanthology.org/2023.acl-long.99/ (same text as the abstract field of the Anthology BibTeX record). Abstract
only. Retrieved 2026-11-29 (fetched in excerpts of at most 125 characters each; the sentence pieces below are
consecutive in the abstract).

## Supports (our text)

- method.tex: "As the query, an LLM writes one hypothetical included study, a title and an abstract of about 250 words, from
  the review's selection criteria alone (HyDE;~\citealp{gao2023precise}); it sees no title, objectives, label or record
  of the review."
- (2026-12-11) the sentences of the section "Screening without a Boolean query" moved unchanged from latex/sections/evaluation.tex to latex/sections/search.tex (own section "Screening beyond the Boolean query").

## Excerpts (verbatim)

Abstract:

> Given a query, HyDE first zero-shot prompts an instruction-following language model

> (e.g., InstructGPT) to generate a hypothetical document.

> Then, an unsupervised contrastively learned encoder (e.g., Contriever) encodes the document into an embedding vector.

> This vector identifies a neighborhood in the corpus embedding space,

> from which similar real documents are retrieved based on vector similarity.

> The document captures relevance patterns but is “fake” and may contain hallucinations.

> it remains difficult to create effective fully zero-shot dense retrieval systems when no relevance labels are available.

Note: we cite HyDE for the method (an LLM writes a hypothetical document that is embedded and used as the dense query).
Our variants (the review's selection criteria as the input, a hypothetical included study as the document, the MedCPT
article encoder instead of Contriever) are ours and are described as such in method.tex.
