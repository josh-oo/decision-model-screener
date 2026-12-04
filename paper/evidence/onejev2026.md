# onejev2026

Source: OneJev repository, github.com/OmniJev/OneJev at commit 9bacd38: README.md and train/sft.py, train/common.py. Retrieved 2026-11-25.

## Supports (our text)

- evaluation.tex: "the untuned OneJev models~\citep{onejev2026}"
- method.tex: "We start from OneJev~\citep{onejev2026}, open decision models built on Qwen3.5~\citep{qwen35} in 0.8B, 4B and 9B parameters."
- method.tex: "The loss is OneJev's cross-entropy plus a Brier term over the two options, and OneJev's augmentation randomises the option order and the layout of the state."
- introduction.tex: "We fine-tune open decision models~\citep{onejev2026} of 0.8B, 4B and 9B parameters for title and abstract screening without any labels of the target review."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "OneJev provides open models of this kind~\citep{onejev2026}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- method.tex: "\subsection{Decision model and readout} \label{sec:method-model} We start from OneJev~\citep{onejev2026}, open decision models built on Qwen3.5~\citep{qwen35} in 0.8B, 4B and 9B parameters."
- evaluation.tex: "BM25 with the review title as query; the MedCPT cross-encoder and bi-encoder~\citep{jin2023medcpt}, zero-shot; monoT5-3B~\citep{nogueira2020monot5} and the LGAR pipeline~\citep{jaumann2025lgar} from its released code; the proprietary decision model Jev~\citep{almeida2026jev} (version \texttt{jev-1.14-20261014}), zero-shot with the same criteria; the untuned OneJev models~\citep{onejev2026}; and the official CLEF TAR 2019 runs~\citep{kanoulas2019clef}, of which runs that use the review's own labels during screening are reported separately."
- introduction.tex: "We fine-tune open decision models~\citep{onejev2026} of 0.8B, 4B and 9B parameters in this way for \emph{zero-shot} title and abstract screening: they never see a label of the review they screen, only its criteria and its records, so they can rank a review's records before anyone has read them."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "We fine-tune open decision models~\citep{onejev2026} of 0.8B, 4B and 9B parameters in this way for \emph{zero-shot} screening, without any label of the review they screen, and evaluate them on the 31 test reviews of CLEF TAR 2019~\citep{kanoulas2019clef}."
- related_work.tex: "We combine the two lines: we fine-tune open decision models~\citep{onejev2026} of three sizes, pretrain them on Cochrane inclusion lists and then train them on abstract-level decisions of reviews that share no review or paper with the test set."
- methods.tex: "Open decision models accept the same requests as the proprietary Jev~\citep{onejev2026}, so we send the same request to our models and to Jev."
- methods.tex: "We start from OneJev 1.0~\citep{onejev2026} because it provides open decision models of several sizes with one prompt format, released training code and a permissive license."
- evaluation.tex (2026-12-04, user: say we used their code instead of describing the randomisation): "We train with the released OneJev training code~\citep{onejev2026}; settings not given below are its defaults." (excerpts: train/sft.py docstring for the loss; render_example docstring for the default augmentation, option permutation and state serialization; our runs call train/sft.py with --augment at its default.)

## Excerpts (verbatim)

README.md:

> OneJev is a multimodal System One decision model based on [Qwen](https://huggingface.co/Qwen). It returns calibrated probabilities for
> typed questions about screenshots, photos, videos and text in a single forward pass. Available in 0.8B, 4B, 9B and 27B.

README.md, section "Fine-tune":

> The four models fine-tune Qwen3.5-0.8B, Qwen3.5-4B, Qwen3.5-9B and Qwen3.8-27B for one epoch with the vision tower
> frozen. The configs use a learning rate of `5e-6`, a 16,384-token limit, and cross-entropy plus Brier loss over answer
> probabilities.

train/sft.py, module docstring:

> The only supervised position in a sequence is the last one, where the engine reads the answer
> letter. The loss there is cross-entropy against the (possibly soft) target distribution over the
> K answer slots plus a Brier term on the same restricted softmax. No generation target anywhere.

train/common.py, render_example docstring:

> Render one row. `seed` drives the option permutation, the state serialization choice and (with an
> option pool and pad_prob > 0) option padding; with seed None the frozen production rendering is used
> (no permutation, no padding, indent 2).

README.md, section "Send a request" (lines 141-143):

> `answers.done.noul` is the probability of yes, `answers.next.probabilities` gives one probability per option and `answers.progress.score` is the expected level.

README.md, News (line 33):

> **2026-09-27** We released [OneJev](https://huggingface.co/collections/OmniJev/onejev) and the [OneJev dataset](https://huggingface.co/datasets/OmniJev/OneJev-Data).

README.md, section "License" (lines 190-192):

> ## License
>
> [Apache 2.0](LICENSE)

README.md, section "Send a request" (line 136):

> The API is compatible with TypeSafe System One. More examples: [video](examples/video.py),

README.md, section "Fine-tune" (lines 171-172):

> Configs: [0.8B](train/configs/onejev_08b_full.yaml) · [4B](train/configs/onejev_4b_full.yaml) ·
> [9B](train/configs/onejev_9b_full.yaml) · [27B](train/configs/onejev_27b_full.yaml).
