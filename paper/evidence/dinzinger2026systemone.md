# dinzinger2026systemone

Source: Dinzinger et al. 2026, arXiv:2610.32318, abstract (arXiv API). Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "and on general retrieval benchmarks, reranker fine-tuning beats decision fine-tuning for backbones up to 9B~\citep{dinzinger2026systemone}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "The evidence on the readout is mixed: an early survey finds that the typed readout has not yet shown an independent accuracy advantage over label-probability readouts, and that Jev's clearest gains are in latency and cost~\citep{tang2026typed}, and on general retrieval benchmarks, reranker fine-tuning beats decision fine-tuning for backbones up to 9B~\citep{dinzinger2026systemone}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "We do not claim a better readout, which has not shown an accuracy advantage over label probabilities~\citep{tang2026typed,dinzinger2026systemone}; our case rests on cost and adaptation to the domain."
- discussion.tex: "On general retrieval benchmarks, decision fine-tuning adds nothing over the untuned model up to 9B and loses to reranker fine-tuning on the same backbones~\citep{dinzinger2026systemone}; on screening, our fine-tuning adds 11 to 34 MAP points."
  - OBSOLETE 2026-12-14: Discussion rewritten (user); current text below.
- discussion.tex (2026-12-14): "A reranker trained on our data comes within 2 to 4 MAP points of PicoJev, and on general retrieval benchmarks decision fine-tuning adds nothing over the untuned model up to 9B~\citep{dinzinger2026systemone}." Same excerpts; the clause on reranker fine-tuning on the same backbones is no longer claimed.
  - OBSOLETE 2026-12-14 (evening): the user cut the clause with this citation on Overleaf (paper commit 8847ab6). No sentence in latex/sections/*.tex cites this key any more (checked by grep, 2026-12-14); the bib entry is unused.

- appendix.tex: "On screening, then, a decision model trained with our recipe ranks at least as well as a reranker trained the same way, unlike on general retrieval benchmarks~\citep{dinzinger2026systemone}; the gap is small and shrinks with size." (contrast with "reranker fine-tuning wins on every backbone", abstract)

## Excerpts (verbatim)

Abstract:

> In our work, we draw the conclusion that decision fine-tuning never makes the better reranker. From 0.6B to 9B, reranker fine-tuning wins on every backbone by 5 to 29 points nDCG@10, also on zero-shot collections, and at 27B the two tie. Up to 9B, decision fine-tuning adds nothing over simply asking the untuned model. Moreover, we find that the calibration advantage of decision models depends on the question. Asked whether a passage answers the query, they are better calibrated than the published reranker fine-tunes from 4B on. Asked a slightly different question from prior work, they lose this advantage. Lastly, calibration does not make up for a worse ranking: up to 9B, a reranker fine-tune keeps the better passages at a fixed threshold.
