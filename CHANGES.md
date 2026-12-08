# Changes for the final submission (Dec 5, 2026)

This version merges the team's work into one project that runs with one command, and answers the TA feedback on the
next-year model. Every number below comes from the clean end-to-end run recorded in `reports/pipeline_run.md`.

## 1. One pipeline, one story

| Feedback / problem | What changed |
|---|---|
| "Unify your pipeline"; modular notebooks hard to follow (D2, D3) | `run_pipeline.py` runs every notebook in order (00-04, 08, 05, 06, 07, main) with one command, stops at the first failure, checks each step's outputs and writes a run record. `PIPELINE.md` explains it on one page. |
| One notebook should tell the story (D3) | `notebooks/main_project_story.ipynb` tells the whole project from the saved outputs and is the last pipeline step. |
| Full pipeline never run end to end (D2) | Clean run from the raw MSHA files: `reports/pipeline_run.md`. |
| Raw snapshot not recorded (D2) | `reports/raw_data_manifest.csv`: size and SHA-256 fingerprint of each raw file. |
| Separate data-quality logs | Every notebook logs with the same `DQLog`; the runner combines them into `data/processed/data_quality_log_all.csv` and fails on any FAIL. |
| Settings re-typed in each notebook; repetition across 01, 02, 04 | Shared settings and style in `src/msha.py`; repeated tables and charts removed (Peter's unified-pipeline work, Nov 28). |
| Three different versions of notebook 05 | One: Eric's self-contained package `Notebook05_Submission/`, run from its own folder with its own hash-checked data snapshot. |
| Dashboard | Not part of the project. Dashboard files, its pipeline stage, the JSON model export and all dashboard wording removed. |

## 2. Notebook 06 (next-year model): TA feedback, Dec 2026

| Feedback | What changed | Result |
|---|---|---|
| Show hyperparameter tuning | 36-point grid (learning rate × tree size × minimum leaf size), Poisson-regression penalty, blend *K*, all chosen on validation; winner re-checked year by year; L2 penalty and number of trees checked | Every setting within 0.9% of the best: the result does not hinge on tuning |
| More feature engineering | Five new ideas, each kept only if its validation gain has a 95% interval above zero | 10-year injury ratio kept (−2.0% validation deviance); trend, severity mix, state context rejected |
| Prove the model predicts: random split, held-out year, every data point, spatial split, leakage | Five splits scored on the same rows; each state predicted by a model that never saw it; dress rehearsal predicting 2025 with every mine plotted; random holdout inside 2024; 95% intervals; seven-check leakage audit | Splits agree (D² 32.1-33.2%); 26 of 26 held-out states above their own average; 2025 D² 33.1%, level 1.00; 7 of 7 leakage checks pass |
| How confident are we in 2026? | 25 refits on resampled mines, 10 seeds, one state left out at a time, injury ranges checked on 2025 | Ranking solid (96% of bands stable); a mine's rate ±19%; injury ranges honest (97% coverage) |

The final model is now reliably better than the credibility blend on the test years (it was statistically tied before),
and 274 of the 334 High-band mines for 2026 are the same as in the November version.

## 3. Notebook 07 (map)

New Section 11 maps notebook 06's spatial check: forecast accuracy in each state the model never saw.

## 4. Risk Stories page (Peter's interactive data story)

| Change | Why |
|---|---|
| Section 2 now shows the dress rehearsal (model fitted on 2002-2023, mines ranked with 2024 data, 2025 outcomes) instead of 2023 → 2024 from the old test predictions | It is the exact 2026 procedure on a year the model never saw, the same year as section 1; the old script also needed a `priority_band` column that `predictions_test.csv` no longer has |
| New "How sure are we?" box: rehearsal D² 33.1% (95% range 24.1-40.6%), 3.1% better than the blend (1.2-5.2%), High band 2.5× over the test years, 31% of High mines with no injury | Answers "how confident are we" on the page itself |
| Map list shows each mine's 2026 rate with its 90% range and how often refits keep it in its band | Uncertainty is visible per mine |
| Every heading and story number is filled in from the data files | No sentences to edit by hand after a rerun |
| Notebook 06 saves `dress_rehearsal_predictions_06.csv` (one row per mine) | Input for section 2 |
| The page's code and data now live in `risk_stories/` inside the repository; `prep_from_nb06.py` finds the project automatically and `build_offline.py` writes the page to `deliverables/final-report/supporting-files/interactive/MineBig_Risk_Stories.html` | Anyone with the repository can rebuild the page; no folder outside the repository and no copying step |

## 5. Notebook 05 (severity), Eric's package

| Change | Why |
|---|---|
| Tuning table and an automatic check that the rolling-check winners are the frozen final models | Makes the hyperparameter tuning visible |
| Leftover "setup 9A" reference removed | Stale from an earlier version |
| `reproduce_frozen_evaluation.py` tolerance widened and the largest difference printed | Exact agreement needs the pinned package versions; other versions differ by about 1e-4 |

Final test (2022-2025, scored once): lost time AP 0.735 (no skill 0.497); serious AP 0.064 (no skill 0.017).
