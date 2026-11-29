# chen2023frugalgpt

Source: Chen, Zaharia, Zou, arXiv 2305.05176 v1 (submitted 9 May 2023; the only version, no journal reference on the
abstract page), https://arxiv.org/abs/2305.05176 and the arXiv HTML full text (https://arxiv.org/html/2305.05176):
abstract, Sections 1–4. Retrieved 2026-11-26. Sections 5 onward and the PDF were not read. TMLR publication not
verified (OpenReview blocked the fetch); cite arXiv v1 until checked. The excerpts are short verbatim fragments
(the fetch tool capped quote length), not full passages; re-copy the full passages from the PDF before submission.

## Supports (our text)

- related_work.tex: "Models of several sizes also allow a cascade, which sends each input to a list of models in turn and stops once an answer is judged reliable~\citep{chen2023frugalgpt}; in screening, the smallest model filters the records for the larger ones."
  - Note (not a verdict): the second half of the sentence is our setting, not FrugalGPT's claim. FrugalGPT orders
    the list by a learned router; increasing cost appears in its case study (GPT-J, J1-L, GPT-4), not in the
    definition.

## Excerpts (verbatim)

Abstract:

> we outline and discuss three types of strategies that users can exploit to reduce the inference cost associated with using LLMs

> 1) prompt adaptation, 2) LLM approximation, and 3) LLM cascade.

> FrugalGPT can match the performance of the best individual LLM (e.g. GPT-4) with up to 98% cost reduction

Section 3, "Strategy 3: LLM cascade":

> LLM cascade sends a query to a list of LLM APIs sequentially.

> If one LLM API's response is reliable, then its response is returned, and no further LLMs in the list are needed.

> generates a reliability score given a query and an answer produced by an LLM API.

> It returns the generation if the score is higher than a threshold

> and queries the next service otherwise.

> Query cost is significantly reduced if the first few APIs are relatively inexpensive and produce reliable generations.

Section 2, "Problem statement: budget-aware LLM API usage":

> Formally, this can be formulated as maximizing the overall task performance

> while ensuring the average cost is bounded by a user-defined value

Section 3, "Strategy 3: LLM cascade":

> Learning the selected list L and the threshold vectors τ can be modeled as a constraint optimization problem:

> the first constraint ensures the average cost is bounded by the budget, and the objective measures the quality of the generation
