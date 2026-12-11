# jaumann2025lgar

Source: Jaumann et al., Findings of ACL 2025, ACL Anthology PDF (aclanthology.org/2025.findings-acl.412.pdf), full text: Abstract, Introduction, footnote 1, Tables 1, 2, 3 and 7, Sections 3, 5.1–5.4, 5.5.4, Conclusion, Limitations, Appendices A.2 and A.5. Retrieved 2026-11-25.

## Supports (our text)

- evaluation.tex: "These follow the CLEF TAR evaluation and LGAR~\citep{jaumann2025lgar}, the strongest published zero-shot system on this benchmark" (metrics: excerpts below; "strongest" still needs an excerpt or our comparison table)
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- evaluation.tex: "monoT5-3B~\citep{nogueira2020monot5} and the LGAR pipeline~\citep{jaumann2025lgar} from its released code"
- (planned) evaluation-landscape table in the paper
- introduction.tex: "Generative LLMs now screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,tran2024sensitivity,cao2025prompt}, and LLM-based pipelines lead the CLEF TAR benchmark~\citep{wang2024zeroshot,jaumann2025lgar}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: LGAR supports that it beats the zero-shot and fine-tuned rankers it compares on TAR2019 (MAP), but it does not compare with the official CLEF TAR 2019 runs, and label-using official runs (UvA doc-hh-ratio, abstract-level Intervention MAP 59.7 in results/clef2019_runs/summary.csv) score above LGAR (56.8; its 5.49% inclusion rate matches abstract-level qrels), so "lead the benchmark" holds only among methods without the review's labels.)
- introduction.tex: "They are \emph{costly}: most studies use large closed models, pipelines on open models need tens of billions of parameters and thousands of GPU hours~\citep{jaumann2025lgar}, and compact models still take hours per review~\citep{sciurti2026compact}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: 70B LLM (tens of billions) is supported, but the 7345 A40 + ~3664 A100 GPU hours are the total for all of LGAR's experiments (5 LLMs, scale/prompt ablations, 57 SLRs), not what the pipeline needs; LGAR also runs with Llama3.1-8B (TAR2019 MAP 42.3 vs 50.6).)
- related_work.tex: "On CLEF TAR, zero-shot LLMs have been used as screeners~\citep{wang2024zeroshot}, in a question-answering framework~\citep{akinseloyin2024qa}, and as relevance judges combined with a neural ranker~\citep{jaumann2025lgar}, the strongest published zero-shot system."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: supported for MAP on CLEF TAR 2019 (LGAR beats every zero-shot system it compares, and no other published zero-shot system in related_results_tar2019.csv is higher), but it is LGAR's own comparison, on TAR 2019 only, and not best on every metric (e.g. Intervention R@50%: QA re-run 96.9 vs LGAR 95.6); name the benchmark year and the metric.)
- evaluation.tex: "BM25 with the review title as query; the MedCPT cross-encoder and bi-encoder~\citep{jin2023medcpt}, zero-shot; monoT5-3B~\citep{nogueira2020monot5} and the LGAR pipeline~\citep{jaumann2025lgar} from its released code; the proprietary decision model Jev~\citep{almeida2026jev} (version \texttt{jev-1.14-20261014}), zero-shot with the same criteria; the untuned OneJev models~\citep{onejev2026}; and the official CLEF TAR 2019 runs~\citep{kanoulas2019clef}, of which runs that use the review's own labels during screening are reported separately."
- introduction.tex: "Generative LLMs now screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,cao2025prompt}, and LLM-based rankers are the strongest methods on CLEF TAR that use no labels of the review~\citep{jaumann2025lgar}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- introduction.tex: "They are \emph{costly}: most studies use large closed models, the strongest open-model pipeline uses a 70B LLM and its experiments took about 11{,}000 GPU hours~\citep{jaumann2025lgar}, and compact 8--9B models run locally took up to four hours for a review of 21{,}000 records~\citep{sciurti2026compact}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "On CLEF TAR, zero-shot LLMs have been used as screeners~\citep{wang2024zeroshot}, in a question-answering framework~\citep{akinseloyin2024qa}, and as relevance judges combined with a neural ranker~\citep{jaumann2025lgar}, the strongest published zero-shot system on CLEF TAR 2019 by MAP."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- evaluation.tex: "These follow the CLEF TAR evaluation and LGAR~\citep{jaumann2025lgar}, the strongest published zero-shot system on this benchmark by MAP, so numbers are comparable with theirs."
- introduction.tex: "Generative LLMs can screen records from the review's criteria alone, without labels from the review at hand~\citep{guo2024automated,cao2025prompt}, and LLM-based rankers are the strongest methods on CLEF TAR that use no labels of the review~\citep{jaumann2025lgar}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "But they are costly: the strongest open-model pipeline uses a 70B LLM and its experiments took about 11{,}000 GPU hours~\citep{jaumann2025lgar}, and compact 8--9B models run locally took up to four hours for a review of 21{,}000 records~\citep{sciurti2026compact}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "But they generate text for every record, often with models of tens of billions of parameters~\citep{jaumann2025lgar}, so they too are confined to the records of a Boolean query."
  - OBSOLETE 2026-11-30: reworded (probability sentence added before it). Current text below.
- introduction.tex: "They also generate text for every record, often with models of tens of billions of parameters~\citep{jaumann2025lgar}, so they too are confined to the records of a Boolean query."
- related_work.tex: "On CLEF TAR, the strongest zero-shot system by MAP uses LLMs as relevance judges combined with a neural ranker~\citep{jaumann2025lgar}; other systems prompt LLMs directly~\citep{wang2024zeroshot,akinseloyin2024qa}."
- appendix.tex (app:reranker, 2026-12-01): "We do not use monoT5-3B~\citep{nogueira2020monot5}, LGAR's re-ranker, for this comparison: its input is truncated at 512 tokens, as in LGAR's implementation~\citep{jaumann2025lgar}, and on 11 of the 17 validation reviews the selection criteria alone are longer (median 586 tokens), so the record would be cut off."
  - Supported by the code excerpt "monoT5 client" below (truncation=True, max_length=512); the token counts are our own (appendix.tex comment).
- evaluation.tex (2026-12-01): "As LGAR~\citep{jaumann2025lgar} does on this benchmark, we compute three metrics per review and macro-average them over reviews" and "the true negative rate (TNR@95\%), a normalised version of WSS" (Section 5.2 excerpts: CLEF TAR 2019 metrics, min-max normalised WSS = TNR at recall r, macro-averaging; Table 2 columns MAP, TNR@95%, WSS@95%).
- evaluation.tex (2026-12-08, replaces "As LGAR~\citep{jaumann2025lgar} does on this benchmark, ..."): "We compute three metrics per review and macro-average them over reviews: MAP and work saved over sampling (WSS@95\%)~\citep{cohen2006reducing}, both official measures of CLEF TAR 2019, and TNR@95\%, which LGAR~\citep{jaumann2025lgar} adds on this benchmark." "Adds": Section 5.2, "we additionally provide the min-max normalized version of WSS proposed by Kusa et al. (2023)".
- evaluation.tex (2026-12-01, replaces "the strongest published zero-shot system"): "the LGAR pipeline~\citep{jaumann2025lgar}, which reports the highest MAP among the zero-shot systems it compares with on this benchmark" (see the RESOLVED verdicts above: LGAR beats every zero-shot system it compares on TAR2019 by MAP).
- related_work.tex (2026-12-01, same rewording): "On CLEF TAR, LGAR, which reports the highest MAP among the zero-shot systems it compares with, uses LLMs as relevance judges combined with a neural ranker~\citep{jaumann2025lgar}".
- results.tex (Speed and cost, 2026-12-03): "LGAR (\$0.64 per 1{,}000), whose 70B LLM generates a graded judgement for every record, and LGAR additionally runs monoT5-3B on a GPU to break ties." Supported by the Abstract ("LLM-based graded relevance scorer and a dense re-ranker"), Introduction ("A dense ranker (Nogueira et al., 2020) then re-ranks the sets of abstracts with the same score") and Table 2 caption ("All LLM-based models use Llama3.3-70B"); the cost is ours (FINDINGS 28, 42).
- discussion.tex (2026-12-03): "LGAR generates text with a 70B model for every record" (same support).
- (2026-12-04, duplicate citations removed, user) evaluation.tex: citation kept at the first mention ("As LGAR~\citep{jaumann2025lgar} does on this benchmark"); removed as a duplicate from "the LGAR pipeline, which reports the highest MAP among the zero-shot systems it compares with" in Baselines.
- results.tex (2026-12-08, no \cite: LGAR cited earlier): "Our models see a review only through its selection criteria, while LGAR also uses the review title." Supported by the code excerpts "LGAR inputs" below (system message with title and research questions; re-ranker query = title + research questions in that configuration) and the Table 2 row "LGAR (T+R, monoT5)"; criteria in the user message: FINDINGS "Where the LGAR criteria and research questions come from".
- (2026-12-11) latex/sections/intro.tex: "On the 31 test reviews of CLEF TAR 2019, PicoJev-0.8B screens on par with the zero-shot LLM pipeline LGAR~\citep{jaumann2025lgar} and the proprietary decision model Jev~\citep{almeida2026jev} at about 1/250 and 1/25 of their cost" (citation names the system; the comparison is our own result, Results "Speed and cost").
- (2026-12-11) latex/sections/related_work.tex, "Zero-shot screening" (word order only): "On CLEF TAR, LGAR uses LLMs as relevance judges combined with a neural ranker and reports the highest MAP among the zero-shot systems it compares with~\citep{jaumann2025lgar}."
- (2026-12-11) latex/sections/related_work.tex, "Trained screening models" (no second citation within the section): "LGAR reports 7 to 10 points more MAP than its replication of such a ranker."
  (excerpts: Section 5.5.4, "Our zero-shot LGAR model outperforms the fine-tuned model by 7-10pp. in terms of MAP (see Table 4)."; "We use the train split of 100 additional SLRs to replicate the fine-tuning of BERT-based models for comparing different model types."; Table 7 rows "Wang et al. (2023c) (ft)" and "BioBERT_ft (T)".)
- (2026-12-11) latex/sections/evaluation.tex, Baselines (no second \cite: LGAR cited earlier): "We run LGAR from its released code as its authors propose: Llama-3.3-70B grades each record given the review title, the research questions and the criteria that the authors extracted from the review, and monoT5-3B re-ranks the records with the same grade. Our run reproduces the MAP they report on the 20 intervention reviews (56.8)." Supported by: Section 3.1 fragments below (criteria and research questions extracted by the authors); code excerpts "LGAR inputs" (title and research questions in the prompt); Introduction ("A dense ranker (Nogueira et al., 2020) then re-ranks the sets of abstracts with the same score."); model: "We focus on Llama3.3-70B-Instruct"; Table row "LGAR (T+R, monoT5) 56.8". Our run: FINDINGS entries 28 and 42 (MAP 56.8 on the 20 intervention reviews).

## Excerpts (verbatim)

Abstract:

> Moreover, we propose LGAR, a zero-shot LLM-Guided Abstract Ranker composed of an LLM-based graded relevance scorer and a dense re-ranker. Our extensive experiments show that LGAR outperforms existing QA-based methods by 5-10 pp. in mean average precision. Our code and data is publicly available.

Footnote 1 (code link):

> 1https://github.com/XITASO/lgar/

Introduction, contributions:

> (3) Our extensive experimental evaluation highlights the superior performance of LGAR compared to existing zero-shot and fine-tuned methods.

Introduction:

> We propose LGAR, a novel zero-shot LLM-Guided Abstract Ranker, which directly leverages LLMs to provide graded relevance judgments. A dense ranker (Nogueira et al., 2020) then re-ranks the sets of abstracts with the same score.

Table 2 (TAR2019 rows; columns MAP TNR@95% R@1% R@5% R@10% R@20% R@50% WSS@95% WSS@100%):

> TAR2019 random reranking 6.7 9.9 1.1 5.5 10.6 20.2 52.0 6.6 7.0
> BM25 (T+R) 21.1 44.8 12.6 34.2 46.2 60.5 82.5 40.9 30.4
> monoT5_3B (T) 30.1 63.2 17.7 44.6 59.3 73.4 94.0 58.2 50.7
> Akinseloyin et al. (theirs) 42.8 68.6 23.9 53.8 70.8 83.8 96.0 63.7 55.2
> Akinseloyin et al. (ours) † 45.1 70.8 26.8 57.5 72.9 83.4 96.6 66.1 53.0
> LGAR (T, monoT5) † 48.4 76.4 26.0 60.9 75.7 86.8 96.2 69.9 61.1
> LGAR (T+R, monoT5) 50.6 76.5 29.3 63.6 76.7 88.3 95.8 71.2 60.9

Section 5.4 (Main Results and Findings):

> Overall, LGAR achieves the strongest performance over all models, outperforming the QA-based model of Akinseloyin et al. (2024) by a large margin.

Section 5.5.4 (comparison to fine-tuned ranker):

> Our zero-shot LGAR model outperforms the fine-tuned model by 7-10pp. in terms of MAP (see Table 4).

Table 7 (Intervention rows, same columns as Table 2):

> Interv. random reranking 6.8 10.2 1.0 5.5 10.5 20.0 52.6 6.6 7.6
> BM25 (T+R) 24.9 44.6 13.6 35.9 48.1 62.3 85.2 41.0 31.7
> Wang et al. (2023c) (0s) 16.0 - 5.4 21.0 32.8 50.4 - 36.2 33.3
> monoT5 (T) 36.0 63.7 21.7 47.5 62.6 76.8 94.0 59.0 53.8
> Akinseloyin et al. (2024) 45.0 - - 52.6 69.7 80.8 96.2 59.2 51.9
> Akinseloyin et al. (theirs) 47.1 67.1 25.3 57.4 71.1 82.8 96.3 62.7 54.2
> Akinseloyin et al. (ours)† 50.4 68.4 30.2 60.6 73.2 83.8 96.9 65.2 49.8
> LGAR (T+R, random rerank) 57.0 61.9 29.1 65.8 78.0 87.6 94.2 60.4 45.4
> LGAR (T, monoT5)† 55.0 75.0 27.8 62.2 76.9 88.9 96.0 68.6 63.2
> LGAR (T+R, monoT5) 56.8 75.0 28.5 65.2 78.6 88.4 95.6 70.7 61.9
> + CoT 54.3 74.2 25.6 63.0 76.6 89.0 95.4 69.1 62.2
> + CoT (n=3) 54.5 73.8 27.0 64.8 77.6 89.2 94.9 68.5 63.2
> Wang et al. (2023c) (ft) 45.6 - 21.6 58.0 73.7 84.2 - 64.6 57.9
> BioBERT_ft (T) 45.9 70.8 24.5 55.5 73.3 84.2 97.0 66.8 53.6

Conclusion:

> LGAR is based entirely on zero-shot open-weights models, yet outperforms models specifically tuned for this task.

Table 3 (TAR2019 rows; columns MAP TNR@95% R@20%):

> TAR2019 Llama3.1-8B 42.3 69.6 86.1
> Llama3.3-70B 50.6 76.5 88.3
> Mistral-123B 48.4 70.8 86.4
> Qwen2.5-32B 47.6 73.4 84.6
> Qwen2.5-72B 50.2 73.0 89.0

Appendix A.5 (Hardware and Experiment Statistics):

> We ran our experiments on Nvidia A40 (40 GB) and Nvidia A100 (80 GB) GPUs, using up to 8 GPUs in parallel. The total amount of GPU hours was 7345h on A40 and about 3664h on A100.

monoT5 client:

Code (released implementation, `implementation/src/client/monoT5_client.py`, commit 49e94170dd0ff9388d0dfefecf8eec4692e8f05d, lines 26-27; our copy in `external/lgar`, read 2026-12-01):

> ```
>             input_text = f"Query: {query} Document: {doc} Relevant:"
>             inputs = self.tokenizer.encode(input_text, return_tensors="pt", truncation=True, max_length=512)
> ```

## Evaluation datasets and metrics (verbatim)

Table 1 (rows) and caption:

> Dataset # SLRs # Papers Domain Avg. inclusion rate (%)
> SYNERGY 26 169288 medicine (21), psychology (6), computer science (2), 4.31
> chemistry (2), biology (3), mathematics (1)
> CLEF TAR2019
> – DTA 8 30521 medicine (diagnostic technology assessment) 7.05
> – Intervention 20 41996 medicine (clinical intervention trials) 5.49
> – Qualitative 2 6536 medicine (qualitative studies) 1.32
> – Prognosis 1 3367 medicine (prognosis) 5.70
> Table 1: Overview of labeled benchmark datasets for automating systematic literature reviews. Counts for the domains in SYNERGY do not add up to 26 because several SLRs fall under multiple scientific disciplines.

Section 3 (Dataset Extensions):

> We extend the SYNERGY dataset (De Bruin et al., 2023) and the test set of the CLEF Technological Assisted Review 2019 (TAR2019) dataset (Task 2) (Kanoulas et al., 2019). 3 Both datasets are in English and provide the title of each SLR and a set of papers labeled with binary relevance judgments.

Section 5.1 (Settings):

> We focus on Llama3.3-70B-Instruct (Dubey et al., 2024), which is one of the best performing open-weights models for its size at the time of writing. To assess the extent of performance disparities among diverse model families and varying model sizes, we conduct comparative analyses with the following models: Llama3.1-8B-Instruct, Qwen2.5-32B-Instruct,5 Qwen2.5-72B-Instruct,6 and Mistral-Large-Instruct-2411 (123B).7

> We report test results on the entire SYNERGY dataset (which does not provide any training data), and on the test portion of the TAR2019 dataset.8 To develop LGAR, we performed prompt-engineering using Llama3.3-70B-Instruct in interactive experiments using SLRs taken from an additional dataset in the medical domain (Guo et al., 2023) (see Appendix A.1 in particular for the exploration of different scale sizes) and one unpublished SLR.

Footnote 8:

> In alignment with the general evaluation protocol used in the CLEF TAR 2019 Shared Task, we only use the test split of the CLEF TAR dataset comprising 31 SLRs for evaluating our zero-shot approach. We use the train split of 100 additional SLRs to replicate the fine-tuning of BERT-based models for comparing different model types.

Section 5.2 (Evaluation Metrics; equations not reproduced):

> We adopt the evaluation metrics of the CLEF TAR 2019 challenge (Kanoulas et al., 2019): mean average precision (MAP), recall at k% of top-ranked abstracts (R@k%, k= 1, 5, 10, 20, 50), and work saved over sampling (WSS) at different recall levels (WSS @r%, r = 95, 100), defined as follows by Cohen et al. (2006):

> Therefore, we additionally provide the min-max normalized version of WSS proposed by Kusa et al. (2023), which mitigates these issues and reports the True Negative Rate at recall level r:

> To obtain a more realistic estimate of performance for an unseen SLR, we instead follow Akinseloyin et al. (2024) by first computing recall scores per SLR, and then macro-averaging over the obtained scores.

Table 2 header (the column group label "WSS" spans the last two columns) and caption:

> WSS
> Dataset Model MAP TNR@95% R@1% R@5% R@10% R@20% R@50% @95% @100%
> Table 2: Zero-shot models; recall values are macro-averages over SLRs. All LLM-based models use Llama3.3-70B.

Section 5.5.4 (fine-tuned comparison model):

> We fine-tune BioBERT (large) (Lee et al., 2020) using the framework of Gao et al. (2021) and the training splits for the Intervention and DTA subset of TAR2019 (there is no training data for the rest of TAR2019 and for SYNERGY).

Figure 6 caption:

> Figure 6: Boxplots of MAP scores of LGAR (T+R, monoT5) and Akinseloyin et al. (2024) (ours) on both datasets.

Appendix A.2:

> Here, we report separately the results of all four splits with different medical topics of the TAR2019 dataset. In the main evaluation, the averaged results of all SLRs of TAR2019 are reported in order to keep the table clear.

Limitations (label level):

> Hence, strictly speaking, both datasets that we use in this study provide relevance labels that correspond to the full text screening stage.

Section 3.1, "Extension with Inclusion/Exclusion Criteria and Research Questions" (read 2026-12-11 from arxiv.org/html/2505.24757, arXiv v2, not from the ACL PDF; fragments of two sentences, each fragment verbatim, the words between two fragments of a sentence were not returned; check against the ACL PDF before submission):

> we manually retrieve the inclusion and exclusion criteria and research questions

> from the full texts of all 57 SLRs of both datasets.

> We only extract the criteria, separating them from surrounding descriptive text, and reformulate them as key points.

Section 3.2, "Validation" (same source):

> The extraction of criteria and research questions for all SLRs was performed by the first author of this paper.

LGAR inputs:

Code (released implementation, commit 49e94170dd0ff9388d0dfefecf8eec4692e8f05d, our copy in `external/lgar`, read 2026-12-08), `implementation/src/prompts/system_message_templates.py`, lines 1-3:

> ```
> system_message_rq = """
> You are a researcher conducting a systematic literature review (SLR) with the title '{title}'. The review aims to answer the following research questions: '{research_questions}'\nYour task is to decide how relevant the provided paper is to the review, given a list of criteria. A paper is relevant if all inclusion criteria but none of the exclusion criteria are met.
> """
> ```

`implementation/src/utils/data_utils.py`, lines 26-33:

> ```
>     query = slr_infos_df["title"]
>     if config.llm_client_config.system_message_type == "system_message_rq":
>         print("Using title and research questions as query.")
>         research_questions = slr_infos_df["research_questions"].replace("\n", "")
>         research_questions = research_questions.replace("- ", "")
>         query = slr_infos_df["title"] + " " + research_questions
>     else:
>         print("Using only title as query.")
> ```
