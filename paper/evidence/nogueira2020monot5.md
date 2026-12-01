# nogueira2020monot5

Source: Nogueira, Jiang, Pradeep, Lin, Findings of EMNLP 2020, ACL Anthology PDF (https://aclanthology.org/2020.findings-emnlp.63.pdf), full text: abstract, Sections 2, 3.2, Table 1. Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "Architecturally, they are pointwise scorers that read a score from one position of a pretrained model, as in monoT5~\citep{nogueira2020monot5} and RankLLaMA~\citep{ma2024rankllama}; because all records of a review share the question prefix, prefix caching~\citep{kwon2023vllm} makes this cheap."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- evaluation.tex: "BM25 with the review title as query; the MedCPT cross-encoder and bi-encoder~\citep{jin2023medcpt}, zero-shot; monoT5-3B~\citep{nogueira2020monot5} and the LGAR pipeline~\citep{jaumann2025lgar} from its released code; the proprietary decision model Jev~\citep{almeida2026jev} (version \texttt{jev-1.14-20261014}), zero-shot with the same criteria; the untuned OneJev models~\citep{onejev2026}; and the official CLEF TAR 2019 runs~\citep{kanoulas2019clef}, of which runs that use the review's own labels during screening are reported separately."
  - Note (not a verdict): the paper calls the models T5-base/large/3B; the name "monoT5" does not occur in it (it is used for these models in later work and in the released checkpoints).
- related_work.tex: "Like monoT5~\citep{nogueira2020monot5} and RankLLaMA~\citep{ma2024rankllama}, the models score each record pointwise; since all records of a review share the question prefix, prefix caching~\citep{kwon2023vllm} makes this cheap, and the sizes allow a cascade~\citep{chen2023frugalgpt} in which the smallest model filters the records for the larger ones."
- evaluation.tex (2026-12-01): "monoT5-3B~\citep{nogueira2020monot5}, also with the review title as query, since the criteria do not fit its input of 512 tokens (Appendix~\ref{app:reranker})"
  - The citation names the model only. The 512-token input is the truncation of LGAR's implementation, cited and quoted in jaumann2025lgar.md; the token counts are our own (appendix.tex comment).
- appendix.tex (app:reranker, 2026-12-01): "We do not use monoT5-3B~\citep{nogueira2020monot5}, LGAR's re-ranker, for this comparison: its input is truncated at 512 tokens, as in LGAR's implementation~\citep{jaumann2025lgar}, and on 11 of the 17 validation reviews the selection criteria alone are longer (median 586 tokens), so the record would be cut off."
  - Cited for the model only; the 512-token truncation: jaumann2025lgar.md (code excerpt).

## Excerpts (verbatim)

Abstract:

> We show how a sequence-to-sequence model can be trained to generate relevance labels as “target tokens”, and how the underlying logits of these target tokens can be interpreted as relevance probabilities for ranking.

Section 2, Seq2Seq Ranking:

> We devise the following input template to capture this task: Query: [Q] Document: [D] Relevant: (1) where [Q] and [D] are replaced with the query and document texts, respectively. The model is fine-tuned to produce the tokens “true” or “false” depending on whether the document is relevant or not to the query.

> At inference time, to extract useful probabilities from the model, we apply a softmax only on the logits of the “true” and “false” tokens. In other words, we compute Pr(relevant = 1|q, d), as the probability assigned to the “true” token normalized in this manner. This estimate is interpreted as the relevance score for each query–document pair. Each candidate document from first-stage retrieval is independently fed to the model, and the final document ranking is simply a permutation of the initial candidate documents based on these estimated probabilities in descending order.

Section 3.2, Training and Inference:

> We fine-tune our T5 models (base, large, and 3B) with a constant learning rate of 10−3 for 100K iterations (approx. ten epochs) with class-balanced batches of size 128.

> For inference, we adopt greedy decoding. Since we only use the logits of the first decoding step, beam search and top-k random sampling (Fan et al., 2018) would give the same results.
