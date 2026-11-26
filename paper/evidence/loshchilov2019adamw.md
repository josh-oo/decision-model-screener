# loshchilov2019adamw

Source: Loshchilov & Hutter, ICLR 2019, abstract (arXiv:1711.05101v3, arXiv API). Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "with AdamW~\citep{loshchilov2019adamw} (weight decay 0.01)"
- method.tex: "CLEF TAR 2018, the main training: abstract-level includes and sampled excludes of the Task~2 training topics (diagnostic test accuracy).} \label{tab:train-data} \end{table} \subsection{Training} \label{sec:method-training} Each stage trains a LoRA adapter~\citep{hu2022lora} (rank 16, $\alpha = 16$, no dropout) on all linear projections for one epoch, with AdamW~\citep{loshchilov2019adamw} (weight decay 0.01), steps of at least 64 rows, a linear warmup and a cosine decay to zero."


## Excerpts (verbatim)

Abstract:

> While common implementations of these algorithms employ L$_2$ regularization (often calling it "weight decay" in what may be misleading due to the inequivalence we expose), we propose a simple modification to recover the original formulation of weight decay regularization by \emph{decoupling} the weight decay from the optimization steps taken w.r.t. the loss function.
