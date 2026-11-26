# dettmers2023qlora

Source: QLoRA code release, github.com/artidoro/qlora, qlora.py at commit 7f4e95a (main), lines 203-209; paper: Dettmers et al., NeurIPS 2023. Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "Cochrane pretraining uses a learning rate of $2 \cdot 10^{-4}$ and a warmup over 3\% of the steps, the defaults of the QLoRA code release~\citep{dettmers2023qlora}; the main training on the CLEF TAR 2019 development set trains a new adapter on the merged pretrained model with a learning rate of $10^{-4}$ and 10\% warmup." (updated 2026-11-26: warmup_ratio 0.03 as in the code; check the excerpt shows lr 2e-4 and warmup_ratio 0.03)


## Excerpts (verbatim)

qlora.py, line 203:

>     learning_rate: float = field(default=0.0002, metadata={"help": 'The learnign rate'})

qlora.py, lines 208-209:

>     lr_scheduler_type: str = field(default='constant', metadata={"help": 'Learning rate schedule. Constant a bit better than cosine, and has advantage for analysis'})
>     warmup_ratio: float = field(default=0.03, metadata={"help": 'Fraction of steps to do a warmup for'})
