# almeida2026jev

Source: Almeida, "Introducing System One Models & Jev", TypeSafe AI Blog, 15 September 2026, https://typesafe.ai/blog/introducing-system-one-models-and-jev (page text as served on the retrieval date; the FAQ answers are collapsed and not quoted): opening section, table "Frontiers, Old and New", sections "Side-by-side demonstration" and "What's next". Retrieved 2026-11-25.

## Supports (our text)

- introduction.tex: "Decision models offer a different trade-off: instead of generating text, they return a probability over caller-defined answer options from one forward pass~\citep{almeida2026jev,tang2026typed}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: the blog says Jev's outputs are "defined in advance", come with probabilities and are generated "in a single query" / "in parallel instead of autoregressively", but it never says "one forward pass" (Jev's architecture is not disclosed); that part rests on tang2026typed ("one forward execution").)
- related_work.tex: "\paragraph{Decision models.} Typed decision models return a probability over caller-defined options without generating text~\citep{almeida2026jev,tang2026typed};"
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- evaluation.tex: "BM25 with the review title as query; the MedCPT cross-encoder and bi-encoder~\citep{jin2023medcpt}, zero-shot; monoT5-3B~\citep{nogueira2020monot5} and the LGAR pipeline~\citep{jaumann2025lgar} from its released code; the proprietary decision model Jev~\citep{almeida2026jev} (version \texttt{jev-1.14-20261014}), zero-shot with the same criteria; the untuned OneJev models~\citep{onejev2026}; and the official CLEF TAR 2019 runs~\citep{kanoulas2019clef}, of which runs that use the review's own labels during screening are reported separately."
  - Note: the version string jev-1.14-20261014 comes from our own API responses, not from the blog; the blog is cited only for what Jev is.
- introduction.tex: "Decision models offer a different trade-off: instead of generating text, they return a probability over caller-defined answer options from a single call~\citep{almeida2026jev}, in one forward pass~\citep{tang2026typed}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "Decision models instead return a probability over caller-defined options from a single forward pass~\citep{almeida2026jev,tang2026typed}."
- related_work.tex (2026-12-03): "Decision models (System One models in TypeSafe's terminology~\citep{almeida2026jev}) instead return a probability over caller-defined options from a single forward pass~\citep{almeida2026jev,tang2026typed}." The term: blog title "Introducing System One Models & Jev" (Source line) and the excerpt "Jev achieves similar levels of intelligence on System One tasks" below.
- (2026-12-11) latex/sections/intro.tex: "On the 31 test reviews of CLEF TAR 2019, PicoJev-0.8B screens on par with the zero-shot LLM pipeline LGAR~\citep{jaumann2025lgar} and the proprietary decision model Jev~\citep{almeida2026jev} at about 1/250 and 1/25 of their cost" (citation names the system; the comparison is our own result, Results "Speed and cost").
- (2026-12-16) related_work.tex, "Decision models" (user: the definition is repeated in Introduction, Related Work and Method; pruned here): "Like the likelihood scoring of \citet{wang2024zeroshot}, decision models score given answer options without generating text~\citep{almeida2026jev,tang2026typed}." Same support as the earlier "without generating text" wording above; "single forward pass" is no longer claimed in Related Work.
- (2026-12-16, later; user: "Decision models" merged into "Zero-shot screening") related_work.tex: "Decision models likewise score given answer options directly~\citep{almeida2026jev,tang2026typed}." ("likewise" refers to the preceding sentence on Wang et al. 2024, "without generating text"). Same support as above.
- (2026-12-16, user's rewrite) related_work.tex: "Jev~\citep{almeida2026jev} has already been evaluated for screening~\citep{matsui2026jev,jo2026labelfree}." Cited for the model only; "proprietary and still expensive for larger volumes" was cut by the user.

## Excerpts (verbatim)

Blog post, opening section:

> Our first public model is Jev, available today in early access. Jev achieves similar levels of intelligence on System One tasks compared to existing LLMs, while being two orders of magnitude faster and more efficient. While Jev gives up string generation, it’s optimized for structured outputs and can’t hallucinate.

Blog post, opening section:

> Think of Jev as a frontier-intelligence function call: unstructured state in, typed probabilistic decisions out.

Blog post, table "Frontiers, Old and New", row Outputs, column System One + Jev:

> Type-safe structured values. Possible outputs and structure are defined in advance. The model never makes type errors. All answers are accompanied with calibrated probabilities and confidence scores.

Blog post, table "Frontiers, Old and New", row Sampling, column System One + Jev:

> Parallel. Generates all outputs in a single query. Incredibly efficient and hardware-aware.

Blog post, table "Frontiers, Old and New", row Cost, column System One + Jev:

> Input tokens: $0.042 / MTok ($42 per billion tokens). Output tokens: FREE (too cheap to meter).

Blog post, section "Side-by-side demonstration":

> Our side-by-side demo shows a key difference between our models and LLMs: Jev outputs all probabilities in parallel instead of autoregressively generating by token.

Blog post, section "What's next":

> Today, we are opening early access and bringing developers off the waitlist as quickly as we can.
