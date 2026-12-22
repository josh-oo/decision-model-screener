# Expert assessment (register, Section 6 of the paper)

**The paper uses `title_nofilter/`.** The other files are earlier rounds; they stay because the scripts that build the
final lists read them (pilot decisions, texts, comparison with earlier lists).

| Round | Folder | Script | Status |
|---|---|---|---|
| Pilot: HyDE query, trial-word filter (2026-12-14, FINDINGS 74) | `./` (`top30_*`, `summary.json`, `pilot30_*`, `judged_in_new_lists.csv`) | `scripts/register_picojev.py`, `scripts/register_to_assess.py` | superseded; `pilot30_decisions.csv` (the first expert's pilot decisions) is still used |
| Title query, trial-word filter (2026-12-16, FINDINGS 86) | `title/` | `scripts/register_title.py`, `scripts/register_title_to_assess.py` | superseded |
| Title query, no filter (2026-12-17, FINDINGS 88) | `title_nofilter/` | `scripts/register_nofilter_to_assess.py` | **paper** |

`title_nofilter/`:
- `top30_PicoJev-{0.8B,9B}.csv`, `lists_for_experts.csv`, `summary.json`: the two lists of 30 (53 records, 7 shared).
- `expert2_decisions.csv`: expert 2 (all 53 records; returned first, 2026-12-17).
- `expert1_decisions.csv`: expert 1 (the pilot expert: 40 records from his sheet, 13 from the pilot), next to expert 2's
  decisions; `agreement.json`: agreement on the abstract-level include. `scripts/register_expert1_decisions.py`.

Returned sheets and texts with abstracts are not committed: `runs/register_picojev/title_nofilter/expert{1,2}_assessment_filled.*`.
Sheets and email of the earlier rounds: `runs/_archive-2026-12-22-all.tar.zst` (under `register_picojev/`).
