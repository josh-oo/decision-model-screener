# tang2026typed

Source: Tang & Zheng, arXiv:2609.32160v1 (26 Sep 2026), abstract (arXiv API) and full text PDF: Sections 2.1 and 5 (Findings 1 and 3). Retrieved 2026-11-25.

## Supports (our text)

- introduction.tex: "Decision models offer a different trade-off: instead of generating text, they return a probability over caller-defined answer options from one forward pass~\citep{almeida2026jev,tang2026typed}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- related_work.tex: "\paragraph{Decision models.} Typed decision models return a probability over caller-defined options without generating text~\citep{almeida2026jev,tang2026typed};"
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "The evidence on the readout is mixed: an early survey finds no independent accuracy advantage over label-probability readouts, only gains in latency and cost~\citep{tang2026typed}, and on general retrieval benchmarks, reranker fine-tuning beats decision fine-tuning for backbones up to 9B~\citep{dinzinger2026systemone}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: the survey says the typed readout "has not shown" an independent accuracy advantage in this early literature (absence of evidence, mostly because 21 of 27 papers lack a label-probability baseline) and that Jev's "clearest" gains are in latency and cost; it does not say the gains are "only" in latency and cost, and these are gains of the hosted Jev, not of the readout.)
- introduction.tex: "Decision models offer a different trade-off: instead of generating text, they return a probability over caller-defined answer options from a single call~\citep{almeida2026jev}, in one forward pass~\citep{tang2026typed}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "The evidence on the readout is mixed: an early survey finds that the typed readout has not yet shown an independent accuracy advantage over label-probability readouts, and that Jev's clearest gains are in latency and cost~\citep{tang2026typed}, and on general retrieval benchmarks, reranker fine-tuning beats decision fine-tuning for backbones up to 9B~\citep{dinzinger2026systemone}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- related_work.tex: "Decision models instead return a probability over caller-defined options from a single forward pass~\citep{almeida2026jev,tang2026typed}."
- related_work.tex: "We do not claim a better readout, which has not shown an accuracy advantage over label probabilities~\citep{tang2026typed,dinzinger2026systemone}; our case rests on cost and adaptation to the domain."
- discussion.tex: "Whether a reranker trained on the same data would screen better we did not test; we chose decision models because they return a probability that can be thresholded and because their serving with a shared question prefix is cheap, not because of a better readout~\citep{tang2026typed}."
- methods.tex: "First, they share one interface: a request holds a state and questions with options declared by the caller, and the answer is a probability for each option~\citep{tang2026typed}."
  - OBSOLETE 2026-12-04: paragraph commented out by the user; current text below.
- methods.tex: "As is common for decision models~\citep{tang2026typed}, a OneJev request holds a \emph{state} and a \emph{question} with answer options declared by the caller; the model renders them into a fixed prompt and reads the answer from the logits of the option letters at the last token, without generating text." (excerpt Section 2.1: "A typed decision model takes a state s ... and a set of questions ... Each question carries an instruction and a finite option set declared by the caller at request time")
- (2026-12-11) the sentence "We chose decision models because they return a probability that can be thresholded and because their serving with a shared question prefix is cheap, not because they are known to rank better~\citep{tang2026typed}" moved unchanged from latex/sections/discussion.tex to latex/sections/methods.tex (Decision model).
- (2026-12-16) related_work.tex, "Decision models" (user: the definition is repeated in Introduction, Related Work and Method; pruned here): "Like the likelihood scoring of \citet{wang2024zeroshot}, decision models score given answer options without generating text~\citep{almeida2026jev,tang2026typed}." Same support as the earlier "without generating text" wording above; "single forward pass" is no longer claimed in Related Work.
- (2026-12-16, later; user: "Decision models" merged into "Zero-shot screening") related_work.tex: "Decision models likewise score given answer options directly~\citep{almeida2026jev,tang2026typed}." ("likewise" refers to the preceding sentence on Wang et al. 2024, "without generating text"). Same support as above.
- (2026-12-16, user's rewrite) related_work.tex: "Decision models likewise score given answer options directly~\citep{tang2026typed}." Now cited alone here; same support ("return probability distributions over caller-defined options without generating text").

## Excerpts (verbatim)

Abstract:

> Typed decision models (TDMs) return probability distributions over caller-defined options without generating text.

Abstract:

> We review 28 papers posted between 19 and 24 September and relate their findings to earlier work on label-probability classification, constrained decoding, reranking, calibration, and model cascades. In this early literature, the typed readout itself has not shown an independent accuracy advantage over comparable label-probability readouts. Jev's clearest gains are in latency and cost, while accuracy gaps remain on harder tasks.

Abstract:

> Because the evidence covers only the first nine days after the release of one hosted model, the review should be read as an early evidence map rather than a settled assessment of the model class.

Section 2.1, What we mean by a typed decision model (p. 2):

> A typed decision model takes a state s, which may be free text or a serialized data structure, and a set of questions Q = q1, ..., qK. Each question carries an instruction and a finite option set declared by the caller at request time, optionally with a rubric that defines what each option means. For every question, the model returns a probability distribution over the declared options and may also expose a scalar confidence. It returns no free-form text.

Section 2.1 (p. 2):

> Second, the interface is designed to answer multiple isolated questions about the same state in one forward execution, with each question evaluated without seeing the answers to the others [12, 66].

Section 5, What the Evidence Shows, Finding 1 (p. 8):

> Finding 1: the typed readout has not yet shown an independent accuracy advantage.

Section 5, What the Evidence Shows, end of Finding 1 (p. 8):

> These results do not establish that all readouts are equivalent, but they show why accuracy gains cannot be attributed to the typed interface without a matched label-probability baseline.

Section 5, What the Evidence Shows, Finding 3 (p. 11):

> Finding 3: latency and cost gains are substantial but context-dependent.
