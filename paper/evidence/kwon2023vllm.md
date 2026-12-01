# kwon2023vllm

Source: Kwon et al., SOSP 2023, abstract (via Semantic Scholar). Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "A serving engine with prefix caching~\citep{kwon2023vllm} therefore computes the review once and continues from its cached state for each record"
- method.tex: "we merge the adapters into the model and serve it with vLLM~\citep{kwon2023vllm} with prefix caching"
- related_work.tex: "because all records of a review share the question prefix, prefix caching~\citep{kwon2023vllm} makes this cheap."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "Architecturally, they are pointwise scorers that read a score from one position of a pretrained model, as in monoT5~\citep{nogueira2020monot5} and RankLLaMA~\citep{ma2024rankllama}; because all records of a review share the question prefix, prefix caching~\citep{kwon2023vllm} makes this cheap."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- method.tex: "\subsection{Screening at scale} \label{sec:method-serving} For scoring, we merge the adapters into the model and serve it with vLLM~\citep{kwon2023vllm} with prefix caching, so the criteria are encoded once per review."
- method.tex: "A serving engine with prefix caching~\citep{kwon2023vllm} therefore computes the review once and continues from its cached state for each record, and records cannot influence each other's scores."
- related_work.tex: "Like monoT5~\citep{nogueira2020monot5} and RankLLaMA~\citep{ma2024rankllama}, the models score each record pointwise; since all records of a review share the question prefix, prefix caching~\citep{kwon2023vllm} makes this cheap, and the sizes allow a cascade~\citep{chen2023frugalgpt} in which the smallest model filters the records for the larger ones."
- methods.tex: "Since an open decision model is a language model whose answer is read from the logits at the last token, it runs on common serving engines such as vLLM~\citep{kwon2023vllm}." (cited for vLLM as a serving engine only; that OneJev runs on it is our own setup)


## Excerpts (verbatim)

Abstract:

> To address this problem, we propose PagedAttention, an attention algorithm inspired by the classical virtual memory and paging techniques in operating systems. On top of it, we build vLLM, an LLM serving system that achieves (1) near-zero waste in KV cache memory and (2) flexible sharing of KV cache within and across requests to further reduce memory usage.
