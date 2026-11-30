# ma2024rankllama

Source: Ma, Wang, Yang, Wei, Lin, SIGIR 2024, arXiv:2310.08319v1 PDF (preprint of the SIGIR paper), full text: abstract, Section 2.3. Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "Architecturally, they are pointwise scorers that read a score from one position of a pretrained model, as in monoT5~\citep{nogueira2020monot5} and RankLLaMA~\citep{ma2024rankllama}; because all records of a review share the question prefix, prefix caching~\citep{kwon2023vllm} makes this cheap."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "Like monoT5~\citep{nogueira2020monot5} and RankLLaMA~\citep{ma2024rankllama}, the models score each record pointwise; since all records of a review share the question prefix, prefix caching~\citep{kwon2023vllm} makes this cheap, and the sizes allow a cascade~\citep{chen2023frugalgpt} in which the smallest model filters the records for the larger ones."


## Excerpts (verbatim)

Abstract:

> We conduct a comprehensive study, fine-tuning the latest LLaMA model both as a dense retriever (RepLLaMA) and as a pointwise reranker (RankLLaMA) for both passage retrieval and document retrieval using the MS MARCO datasets.

Section 2.3, Reranker:

> Our reranker model, referred to as RankLLaMA, is trained as a pointwise reranker. This approach involves passing a query and a candidate document together as model input, with the model generating a score that indicates the relevance of the document to the query (Nogueira et al., 2019). In more detail, RankLLaMA reranks a query–document pair as follows: input = ‘query: {Q} document: {D}</s>’ Sim(Q, D) =Linear(Decoder(input)[−1]) where Linear(·) is a linear projection layer that projects the last layer representation of the end-of-sequence token to a scalar.
