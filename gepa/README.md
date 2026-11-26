# Selection criteria found with GEPA (FINDINGS entry 32)

Review: interventions in schizophrenia and other psychotic disorders, records from search updates u6 / u7
(data in `external/dspy/`, not committed). Script: [scripts/gepa_criteria.py](../scripts/gepa_criteria.py),
run script: [runs/gepa-criteria.sh](../runs/gepa-criteria.sh).

| File | What |
|---|---|
| [seed_criteria.txt](seed_criteria.txt) | Seed for the optimizer, written from the reviewers' I/E screening questions (all, incl. commented-out ones) |
| [criteria/psychosis_seed.txt](criteria/psychosis_seed.txt) | Frozen copy of that seed (hash 47e2df3f8d2b63f0) |
| [criteria/psychosis_gepa-pilot_0.8b-kd_sonnet-5.5.txt](criteria/psychosis_gepa-pilot_0.8b-kd_sonnet-5.5.txt) | **Best criteria of the pilot** (hash 7407cc87ebaf5e50): 10 proposals, reflection LM `anthropic/claude-sonnet-5.5`, scorer 0.8B KD slot model; chosen on u6 val, scored once on u7 |

Hash = first 16 hex characters of the SHA-256 of the stripped text (`chash` in the script).
