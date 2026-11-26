# dinzinger2026systemone

Source: Dinzinger et al. 2026, arXiv:2610.32318, abstract (arXiv API). Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "and on general retrieval benchmarks, reranker fine-tuning beats decision fine-tuning for backbones up to 9B~\citep{dinzinger2026systemone}."
- related_work.tex: "The evidence on the readout is mixed: an early survey finds that the typed readout has not yet shown an independent accuracy advantage over label-probability readouts, and that Jev's clearest gains are in latency and cost~\citep{tang2026typed}, and on general retrieval benchmarks, reranker fine-tuning beats decision fine-tuning for backbones up to 9B~\citep{dinzinger2026systemone}."


## Excerpts (verbatim)

Abstract:

> In our work, we draw the conclusion that decision fine-tuning never makes the better reranker. From 0.6B to 9B, reranker fine-tuning wins on every backbone by 5 to 29 points nDCG@10, also on zero-shot collections, and at 27B the two tie. Up to 9B, decision fine-tuning adds nothing over simply asking the untuned model. Moreover, we find that the calibration advantage of decision models depends on the question. Asked whether a passage answers the query, they are better calibrated than the published reranker fine-tunes from 4B on. Asked a slightly different question from prior work, they lose this advantage. Lastly, calibration does not make up for a worse ranking: up to 9B, a reranker fine-tune keeps the better passages at a fixed threshold.
