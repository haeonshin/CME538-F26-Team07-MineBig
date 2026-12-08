# MineBig pipeline

One command rebuilds every result of the project from the five raw MSHA files:

```bash
python -m pip install -r requirements.txt     # one install for everything
python run_pipeline.py                        # every notebook, in order (about 20-30 minutes)
```

The runner checks and fingerprints the raw files, executes each notebook in place ("Restart Kernel and Run All", so its
outputs are saved inside the `.ipynb`), stops at the first failure, checks that every step wrote its output files,
combines all data-quality logs into `data/processed/data_quality_log_all.csv`, and writes a run record to
`reports/pipeline_run.md`.

Useful options:

```bash
python run_pipeline.py --list            # show the steps
python run_pipeline.py --from 06         # start at step 06 (earlier outputs must already exist)
python run_pipeline.py --only 06 main    # just these steps
python run_pipeline.py --skip 07         # leave out the map (it needs geopandas and folium)
```

## Data setup

Download the five files from MSHA Open Government Data (<https://arlweb.msha.gov/OpenGovernmentData/OGIMSHA.asp>) and put
them, with their definition files, directly in `data/raw/`:

| Data file | Definition file |
|---|---|
| `Accidents.txt` | `Accidents_Definition_File.txt` |
| `Mines.txt` | `Mines_Definition_File.txt` |
| `MinesProdQuarterly.txt` | `MinesProdQuarterly_Definition_File.txt` |
| `Inspections.txt` | `Inspections_Definition_File.txt` |
| `Violations.txt` (or `Violations.zip`, extracted automatically) | `Violations_Definition_File.txt` |

`reports/raw_data_manifest.csv` records the size and SHA-256 fingerprint of each raw file used, so anyone can check that
they have the same snapshot. A newer MSHA download will give slightly different totals; the data-quality checks show where.

## The steps

| Step | Notebook | What it does | Main outputs (`data/processed/` unless stated) | Time |
|---|---|---|---|---:|
| 00 | `notebooks/00_data_investigation` | Validates all five raw files against MSHA's definition files: row counts, keys, placeholders, duplicates | `data_quality_log_00.csv`, `missing_profile_00.csv` | ~6 min |
| 01 | `notebooks/01_accidents_eda` | Eligible injuries, severity targets, contractor flag, injury EDA | `injuries_clean.csv.gz` | <1 min |
| 02 | `notebooks/02_employment_and_rates` | Operator hours per mine-year, injury rates per 200,000 hours | `mine_year_exposure.csv.gz` | <1 min |
| 03 | `notebooks/03_inspections_and_violations` | Inspections and violations per mine-year (deduplicated, vacated removed) | `inspections_mine_year.csv.gz`, `violations_mine_year.csv.gz` | ~1 min |
| 04 | `notebooks/04_mine_year_table_and_target` | One mine-year table with history features and next-year targets; reconciles every total with 02 and 03 | `mine_year_table.csv.gz`, `injuries_model.csv.gz` | <1 min |
| 08 | `notebooks/08_warning_sign_standards` | Do specific cited standards foreshadow injuries? Standards and hazard families | `warning_sign_standards.csv`, `hazard_family_features.csv.gz` | ~2 min |
| 05 | `Notebook05_Submission/05_injury_severity_submission` | Severity models (serious, lost time): rolling tuning, one final test, robustness and leakage checks | `Notebook05_Submission/reports/notebook05/core/` | ~1 min |
| 06 | `notebooks/06_next_year_risk_model` | Next-year injury-rate model: tuning, feature engineering, validation choice, one final test, robustness checks (Part B), 2026 forecast | `predictions_2026.csv`, `forecast_intervals_2026.csv`, `*_06.csv`, `models/next_year_gbm.joblib` | ~12 min |
| 07 | `notebooks/07_interactive_map` | Interactive map (state, county, mine and 2026-forecast layers) and the spatial check map | `figures/mine_injury_map.html`, `figures/map_*.png` | <1 min |
| main | `notebooks/main_project_story` | **The project story, start to finish.** Reads the files above; refits nothing | `figures/main_*.png` | <1 min |

**Why this order.** 08 runs before 06 because 06 tests 08's hazard-family features. Notebook 05 is a self-contained
package: it keeps its own copy of the processed injury and exposure files, checks their SHA-256 fingerprints before
running (`Notebook05_Submission/manifest.json`), and runs from its own folder. Its snapshot matches the files steps 01
and 02 produce for the October 8, 2026 MSHA download.

## Shared code

| File | Used by | Contents |
|---|---|---|
| `src/msha.py` | every notebook | loader and cleaning rules, injury codes, office-worker exclusion, analysis years, data-quality logger, figure style |
| `src/config.py` | 06, 07 | time split, thresholds, tuning grid, acceptance criteria, map settings |
| `src/forecast.py` | 06, main | next-year model: features, models, scoring, checks, 2026 forecast |
| `src/robustness.py` | 06 | notebook 06 Part B: other data splits, dress rehearsal, leakage audit, forecast uncertainty |
| `src/maps.py` | 07 | map layers and static maps |
| `src/notebook_runner.py` | `run_pipeline.py` | fallback notebook executor if Jupyter's nbclient is not installed |

`src/forecast.py` also has a `run()` function that recomputes notebook 06's tables without the notebook
(`python -c "from src import forecast; forecast.run()"`); the pipeline runs the notebook itself, so the notebook you
read is exactly what ran.

## Evaluation rules (all models)

- Splits are by **year**, never at random. Each model has training, validation and test periods.
- **Every choice** (features, model, settings, threshold) is made on the **validation** years.
- The **test** years are scored **once**, after the choice is frozen, and are never used to choose anything.
- Overfitting is checked by comparing training, validation and test scores.
- Uncertainty is shown with intervals from resampling mines (not rows), because a mine appears in several years.

## After the run: the Risk Stories page

The Risk Stories page (`deliverables/final-report/supporting-files/interactive/MineBig_Risk_Stories.html`) is built from notebook 06's outputs by the code in `risk_stories/` (its README has
the details). After any change to notebook 06:

```
python run_pipeline.py --from 06
cd risk_stories
python prep_from_nb06.py
python build_offline.py      # writes ../deliverables/final-report/supporting-files/interactive/MineBig_Risk_Stories.html
```

The page fills in its numbers from the data, so no text needs editing.
