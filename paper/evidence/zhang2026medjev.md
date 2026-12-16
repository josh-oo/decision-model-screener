# zhang2026medjev

Source: Zhang, Wu, Wu, Qu, Lian, Yin, Wen & Heng, "MedJev: A System One Vision-Language Decision Model for Fast and
Effective Medical Image Understanding", arXiv:2611.20992v1 (submitted 16 Nov 2026), arXiv abstract page (abstract
only; title, authors and date from the page's citation metadata). Preprint, not peer reviewed. Weights:
huggingface.co/Karl28/MedJev-4B (model card, first lines); code: github.com/zfkarl/MedJev (README, citation block).
Not downloaded or evaluated. Retrieved 2026-12-04.

Not to be confused with Ma's MedJev (paper/evidence/ma2026medjev.md: 0.8B clinical-variable extraction, software
release without a paper, the initialization used by TrialJev). Cited instead of Ma's release (user, 2026-12-04: cite
the one with a paper).

## Supports (our text)

- related_work.tex (Neural screening models, 2026-12-04): "Open decision models have recently been fine-tuned for
  medical tasks, but neither of them matches screening. MedJev maps medical images, questions and candidate answers
  to a decision for image classification and visual question answering~\citep{zhang2026medjev}: its input is an
  image, not a study record."
  "decision model": abstract ("a system one vision-language decision model"); "open": weights released (model card);
  "maps medical images, questions and candidate answers to a decision": abstract; "image classification and visual
  question answering": abstract ("four medical image classification and visual question answering benchmarks");
  "recently": arXiv v1, 16 Nov 2026.
- (2026-12-11) latex/sections/related_work.tex, lead-in reworded, the MedJev sentence itself unchanged: "Open decision models have recently been fine-tuned for two other medical tasks, neither of which is screening. MedJev maps medical images, questions and candidate answers to a decision for image classification and visual question answering~\citep{zhang2026medjev}."
- (2026-12-16; "Decision models" merged into "Zero-shot screening", MedJev and TrialJev in one sentence) latex/sections/related_work.tex: "Open decision models have recently been fine-tuned for medical image classification and visual question answering~\citep{zhang2026medjev} and for clinical trial eligibility~\citep{ibrahim2026trialjev}, but to our knowledge not for title and abstract screening." Shorter wording of the same claims; same excerpts as the entries above.

## Excerpts (verbatim)

Abstract:

> To this end, we introduce \textsc{MedJev}, a \emph{system one} vision-language decision model that maps medical
> images, questions, and candidate answers directly to decisions in a single multimodal forward pass, without any
> autoregressive generation process.

> Built on Qwen3.5-4B, \textsc{MedJev}-4B improves both accuracy and speed over the original model on each of four
> medical image classification and visual question answering benchmarks, with an absolute accuracy gain of
> \textbf{7.93\%} and a \textbf{6.04$\times$} end-to-end speedup.

Model card (huggingface.co/Karl28/MedJev-4B):

> Weights for **MedJev: A System One Vision-Language Decision Model for Fast and Effective Medical
> Image Understanding**.

arXiv page metadata: citation_date 2026/11/16; "Submitted on 16 Nov 2026"; version [v1].
