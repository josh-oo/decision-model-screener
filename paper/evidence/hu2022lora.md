# hu2022lora

Source: Hu et al., ICLR 2022, abstract (arXiv:2106.09685v2 via Semantic Scholar). Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "Each stage trains a LoRA adapter~\citep{hu2022lora}"
- method.tex: "CLEF TAR 2018, the main training: abstract-level includes and sampled excludes of the Task~2 training topics (diagnostic test accuracy).} \label{tab:train-data} \end{table} \subsection{Training} \label{sec:method-training} Each stage trains a LoRA adapter~\citep{hu2022lora} (rank 16, $\alpha = 16$, no dropout) on all linear projections for one epoch, with AdamW~\citep{loshchilov2019adamw} (weight decay 0.01), steps of at least 64 rows, a linear warmup and a cosine decay to zero."
- (2026-12-11) the sentence "One LoRA adapter~\citep{hu2022lora} is trained through both stages, one epoch each." moved unchanged from latex/sections/evaluation.tex (Implementation details) to latex/sections/methods.tex (subsection Training).

## Excerpts (verbatim)

Abstract:

> We propose Low-Rank Adaptation, or LoRA, which freezes the pre-trained model weights and injects trainable rank decomposition matrices into each layer of the Transformer architecture, greatly reducing the number of trainable parameters for downstream tasks.
