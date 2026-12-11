# grattafiori2024llama3

Source: Grattafiori et al. (Llama Team, AI @ Meta), "The Llama 3 Herd of Models", arXiv:2407.21783v3 (last revised 23
Nov 2024): abstract on the arXiv abs page https://arxiv.org/abs/2407.21783. Abstract only. Retrieved 2026-11-29 (fetched
in excerpts of at most 125 characters each).

## Supports (our text)

- method.tex: "We use Llama-3.3-70B-Instruct~\citep{grattafiori2024llama3}, an open-weight model, at temperature~0, so that
  the query step can be rerun."
  VERDICT: PARTLY. The paper describes the Llama 3 herd and its public release (excerpts below); Llama 3.3 and the 70B
  size are not named in the abstract. Before submission: add the Llama-3.3-70B-Instruct model card
  (huggingface.co/meta-llama/Llama-3.3-70B-Instruct, pinned revision) as the source for the model name, size and
  open weights, or cite it next to this paper.
- (2026-12-11) the sentences of the section "Screening without a Boolean query" moved unchanged from latex/sections/evaluation.tex to latex/sections/search.tex (own section "Screening beyond the Boolean query").

## Excerpts (verbatim)

Abstract:

> It is a herd of language models that natively support multilinguality, coding, reasoning, and tool usage.

> Our largest model is a dense Transformer with 405B parameters and a context window of up to 128K tokens.

> We publicly release Llama 3, including pre-trained and post-trained versions of the 405B parameter language model

> and our Llama Guard 3 model for input and output safety.
