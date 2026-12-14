# delgado2025transforming

Source: Delgado-Chaves et al., PNAS 2025;122(2):e2411962122 (doi 10.1073/pnas.2411962122), version of record, full text from Europe PMC (PMC11745399, fullTextXML): abstract, Results, Discussion, Methods, Table 1 and 5 captions, Fig. 1 caption. Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- introduction.tex: "They are \emph{sensitive} to how prompts and criteria are worded~\citep{delgado2025transforming}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: the paper shows that LLM performance depends on how the inclusion criteria are defined/formulated, but it uses one fixed prompt template and does not test prompt wording; the "prompts" half needs another source (e.g. Cao et al. 2025 zero-shot vs optimized prompts; Tran et al. 2024 "GPT performance sensitive to prompt development").)
- related_work.tex: "Besides depending on how the criteria are worded, some models fail to classify every record~\citep{delgado2025transforming}."
- introduction.tex: "They are \emph{sensitive} to how criteria~\citep{delgado2025transforming} and prompts~\citep{cao2025prompt,tran2024sensitivity} are worded."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- discussion.tex: "It cannot fail to answer, as some generative models do~\citep{delgado2025transforming}, and evaluation guidelines then ask to count such records as includes~\citep{madeyski2026llm4screenlit}."
  - OBSOLETE 2026-12-14: moved to methods.tex (Decision model) with the Discussion rewrite; current text below.
- methods.tex (2026-12-14, moved from the Discussion): "It therefore cannot fail to answer, as some generative models do~\citep{delgado2025transforming}; evaluation guidelines ask to count such records as includes~\citep{madeyski2026llm4screenlit}." Same excerpts.
  - OBSOLETE 2026-12-14: sentence dropped the same day (user: "the fail to answer thing is not really interesting"); the work is no longer cited in the main text (only in the commented-out landscape table).


## Excerpts (verbatim)

Significance:

> Their performance in selecting scientific records based on titles and abstracts depends on the interplay between the inclusion and exclusion criteria and the LLM. Therefore, refining the formulation of the inclusion and exclusion criteria with the support of the LLM prior to title and abstract screening has the potential to improve the LLM’s performance in selecting relevant records.

Abstract:

> Due to technical variations and the inability of the LLMs to classify all records, the LLM’s considered sample sizes were smaller.

Abstract:

> Additional analysis revealed that the definitions of the inclusion criteria and conceptual designs significantly influenced the LLM performances. In conclusion, LLMs can reduce one reviewer´s workload between 33% and 93% during title and abstract screening. However, the exact formulation of the inclusion and exclusion criteria should be refined beforehand for ideal support of the LLMs.

Discussion, Interpretation of the Results:

> In our additional analyses, we found that the remaining performance of all models could be improved by modifying the inclusion criteria.

Methods, Study Selection Approach with the LLMs:

> For the inclusion/exclusion process, we developed a structured screening pipeline using ChatPromptTemplate that standardizes the evaluation of articles against the predefined screening criteria.

Results:

> The matrices account for variations in the number of processed articles, as some models were unable to classify certain records, leading to slight differences in the total number of evaluated articles across models.

## Evaluation datasets and metrics (verbatim)

Abstract:

> We evaluated the overlap between title- and abstract-based selected articles of 18 different LLMs and human-selected articles for three SR. In the three SRs, 185/4,662, 122/1,741, and 45/66 articles have been selected and considered for full-text screening by two independent reviewers. Due to technical variations and the inability of the LLMs to classify all records, the LLM’s considered sample sizes were smaller.

Results:

> An overview of the included and excluded articles by humans for the three reviews on a physiotherapeutic, a neurologic, and a digital health topic, respectively, is provided in Table 1.

Table 1, caption:

> Overview of data preprocessing together with ground truth (human officers)

Table 5, caption:

> Summary of LLMs and embedding models used upon analysis

Table 5, note:

> Models include proprietary GPT variants from OpenAI and open-source options like Gemma, Llama, and Mistral. “Parameters” shows model size in billions, where known. “Q4_0” indicates 4-bit quantization (26), “F16” is 16-bit floating-point (27). OpenAI models use “text-embedding-3-large” for embeddings, while open-source models use “nomic-embed-text.”

Results:

> The models were assessed using precision, recall, specificity F1 score, Matthews correlation coefficient (MCC), and PABAK.

Fig. 1, caption:

> Comparison of model performance across multiple metrics, including precision, recall, specificity, F1 score, MCC, and PABAK, for different review sets (I Physio, II Neuro, III Digital Health). Models are ranked based on mean MCC, highlighting their relative performance in terms of robustness and reliability. MCC and PABAK are used to compare model performance, considering the effects of class imbalance and chance agreement. The color-coded bars represent the LLMs’ performance within the three SRs we evaluated.

Discussion:

> The reduction in workload for one reviewer from reading all identified articles to only those which could not be classified and those with conflicting recommendations on inclusion and exclusion between the first reviewer and the LLM was on average 92% (368 instead of 4,662), 88% (202 instead of 1741), and 40% (40 instead of 66).

Methods: Review III:

> The title and abstract screening steps were performed by one researcher, and 45 articles passed this initial step. Ultimately, after full text screening, 6 articles were included in the review.

Methods: Article Data Preprocessing:

> For all three reviews, we received the articles in tabular data from the authors of the original reviews, where each row represents an article or record. For each row, we obtained multiple columns, including “title” and “abstract”, as required by the first screening of the PRISMA SR process. Additionally, we obtained the column screening 1, which indicates whether studies were included or not after title and abstract screening according to human reviewers. Although not directly relevant for our implementation, we also obtained a column screening 2, which indicates whether studies were included or not after full text screening according to human reviewers.

Methods: Article Data Preprocessing:

> Rows where the Abstract column was empty were also removed, ensuring that only entries with valid abstracts were retained for analysis. We excluded duplicate records and those not available in English.

Methods: Inclusion/Exclusion Preprocessing:

> Even though our LLM decided for each individual criterion if it was met or not, a record was finally only included when all specific criteria were true.

Methods: Study Selection Approach with the LLMs:

> The LLMs tested in our work are presented in Table 5. Open-source models were locally deployed using Ollama (24).

Methods: Study Selection Approach with the LLMs:

> For OpenAI models (gpt-3.5-turbo-0125, gpt-4o-mini-2024-07-18, gpt-4o-2024-05-13), we used LangChain’s ChatOpenAI wrapper with temperature set to 0.0, top_P = 0.95, and a fixed random seed of 28 for reproducibility.

Methods: Comparison between Selected Studies:

> For a deeper quantitative assessment of the model’s performance, we calculate a range of standard statistical metrics using the scikit-learn Python package (28). We generate a confusion matrix to provide a detailed comparison of true positives, false positives, true negatives, and false negatives between the LLM’s predictions and the judgments of human reviewers. Additionally, we compute precision to measure the accuracy of the LLM’s positive predictions and recall to assess its ability to capture all relevant instances. The F1 score is calculated to provide a balance between precision and recall, which is particularly useful in scenarios where the class distribution might be uneven (29). Furthermore, we compute the MCC to offer a balanced measure of the binary classifications’ quality, suitable even when class sizes are disparate, as is often the case in SRs.

Methods: Comparison between Selected Studies:

> To assess the agreement between two raters on a classification task, we calculated both Cohen’s kappa and the prevalence-adjusted bias-adjusted kappa (PABAK).

Methods: Additional Analyses:

> Instead of requiring all criteria to be true for inclusion, we trained RF classifiers using the LLM-predicted criteria as features to predict the final screening decision (30).

Methods: Additional Analyses:

> To maintain consistency in evaluation, we computed the same comprehensive set of metrics as used in the all-criteria-true approach: precision, recall, specificity, F1-score, MCC, Cohen’s kappa, and PABAK.
