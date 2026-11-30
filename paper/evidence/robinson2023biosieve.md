# robinson2023biosieve

Source: Robinson et al. 2023, arXiv:2308.06610v1, abstract (arXiv API); GitHub GateNLP/Bio-SIEVE README.md and data/README.md (main branch). Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- related_work.tex: "Bio-SIEVE instruction-tunes 7B LLaMA and Guanaco models on decisions of Cochrane reviews~\citep{robinson2023biosieve}"
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- method.tex: "Bio-SIEVE instruction-tunes LLMs on include and exclude decisions of Cochrane reviews~\citep{robinson2023biosieve}"
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- related_work.tex: "Bio-SIEVE instruction-tunes 7B LLaMA and Guanaco models on decisions of Cochrane reviews~\citep{robinson2023biosieve}, and CARF adapts language models with expert feedback on their reasoning~\citep{agarwal2026carf}."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- method.tex: "Bio-SIEVE instruction-tunes LLMs on include and exclude decisions of Cochrane reviews~\citep{robinson2023biosieve}, and \citet{chan2025comprehensive} train a small language model on screening labels from more than 8{,}600 Cochrane reviews."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- related_work.tex: "Bio-SIEVE instruction-tunes 7B LLaMA and Guanaco models on decisions of Cochrane reviews~\citep{robinson2023biosieve}, \citet{chan2025comprehensive} train a small language model on their Cochrane-derived labels, and CARF adapts language models with expert feedback on their reasoning~\citep{agarwal2026carf}."
  - OBSOLETE 2026-11-30: paragraphs "LLMs for screening" and "Decision models" merged into "Neural screening models" (merged 2026-11-30); current text below.
- introduction.tex: "Bio-SIEVE and \citet{chan2025comprehensive} train screening models on such Cochrane-derived labels~\citep{robinson2023biosieve}; active learning instead uses a few labels of the review being screened~\citep{vandeschoot2021asreview}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- related_work.tex: "Few studies train screening models on other reviews: Bio-SIEVE instruction-tunes 7B models on Cochrane decisions~\citep{robinson2023biosieve}, \citet{chan2025comprehensive} train a small model on Cochrane reference lists, and CARF learns from expert feedback~\citep{agarwal2026carf}."


## Excerpts (verbatim)

Abstract:

> Specifically, we instruction tune LLaMA and Guanaco models to perform abstract screening for medical systematic reviews.

README.md, section "Dataset":

> Instruct Cochrane consists of 5 main splits as detailed in the table below:

README.md, section "Evaluation":

> Test evaluates the performance on the raw cochrane reviews. Subsets allow for comparison with logistic regression baselines as it allows for k-fold cross validation while training per review, simluating the existing active learning methods in literature. Safety-First better approximates the include/exclude process on just abstracts and titles. The test set is the final decision based on full-text screening, hence it is not always possible to derive their decision from the abstract and title alone.

data/README.md:

> For samples taken from [Cochrane Reviews](https://www.cochranelibrary.com/about/about-cochrane-reviews), a list of DOIs is provided. Each split of the Instruct Cochrane dataset can be built from the list provided in each of the doi files in this directory:

README.md, section "Models" (table rows):

> | Guanaco7B (single) | Continuation of tuning the Guanaco7B adapter weights using include/exclude only samples from the dataset | [Link](https://huggingface.co/GateNLP/Bio-SIEVE) |
> | LLaMA7B (single) | Instruction tuned LLaMA7B using include/exclude only samples from the dataset | TBD |

## Evaluation datasets and metrics (verbatim)

Source for this section: arXiv:2308.06610v1 PDF (arxiv.org/pdf/2308.06610), full text. Retrieved 2026-11-25.

Section 4, Instruct Cochrane Dataset:

> We gathered a total of 7,330 medical SRs from all possible topic areas available on the Cochrane Reviews3 website. Each review contained the objectives and selection criteria along with all considered studies and whether they were included or excluded from the review. Excluded studies were accompanied by a reason for exclusion. Out of these 7,330 reviews were derived a training split of 6,963 and an evaluation split of 367. Each study is treated as an individual data point.

Table 1 (header and Inc/Exc row) and caption:

> Task Train Test Subset S-1 st Irre.
> Inc/Exc 88,100 1,001 1,711 108 780
> Table 1: Number of samples in each split of the Instruct Cochrane dataset.

Section 4:

> Due to size of the test split and the fact that we are evaluating many models on many different test sets, we instead chose to use a truncated subset of the full test split that maximised the diversity of topics.

Section 4, Safety-First Test Set:

> Since samples could potentially have been excluded during full-text screening with information unavailable in the abstract, the test split labels may not reflect the appropriate decisions at an abstract screening stage. We curated a safety-first test set by manually annotating include/exclude decisions for a small subset of 108 samples from the test split, with each sample consisting of the objectives and selection criteria for the review and the abstract of the prospective study.

Section 4, Review Subsets and Irrelevancy Test Set:

> In order to compare to classifier techniques trained for a specific review, a subset of reviews with a sufficient number of abstracts is required to train and evaluate with k-fold cross validation. For this we took the 13 reviews from the evaluation set that have over 100 associated abstracts resulting in a total of 1711 individual samples.

> To ensure that the model is able to exclude wildly irrelevant submissions, we constructed a evaluation set of selection criteria paired with abstracts from a completely distinct topic. Starting from the 13 reviews in the Review Subset, we paired each review with 5 random abstracts from the other reviews.

Section 5.1 (models and checkpoint selection):

> We used QLoRA fine-tuning to train LLaMA7b and Guanaco7B on the Instruct Cochrane Train split.

> Each model was trained for 8 epochs and the best model on the safety-first set was selected for comparison.

Section 5.2 Evaluation Methodology:

> We evaluate inclusion and exclusion performance through accuracy for an overview of model understanding, and precision and recall for the inclusion class as a more direct evaluation of the model’s real world applicability to SR automation. We compare the different permutations of Bio-SIEVE to a series of zero-shot baselines and trained models using the standard approach on the review subset.

> To establish a baseline for our task, we query three generic, instruction tuned models: ChatGPT, Guanaco7B, and Guanaco13B.

Section 5.2, Exclusion Reasoning:

> We evaluate the multi-task model variants’ exclusion reasons via 5-star ranking. 81 exclusion tasks are taken from 3 reviews out of the 13 review subset.

Table 2 header and caption:

> Test Subset Safety-first Irre.Model Pre. Rec. Acc. Pre. Rec. Acc. Pre. Rec. Acc. Acc.
> Table 2: Results of inclusion/exclusion classification for a logistic regression baseline, the zero-shot (L)LMs and the Bio-SIEVE variants. Test, Subset and Safety-first metrics are precision, recall and accuracy. Single variants were only trained on the task of include/exclude classification. Multi models were also trained on PIO extraction and exclusion reasoning.* indicates results when trained/fine-tuned with 5-fold cross validation on the Review Subset.

Section 6:

> Logistic Regression models were trained for each individual review in the Subset whereas our trained models relied on only one single fine-tuned LLM for entire Subset. Additionally, the logistic regression models used 80% of samples per Subset review for training data (5 fold cross-validation). By contrast, our trained models had never seen any of the reviews or studies in the Subset Evaluation set during training.
