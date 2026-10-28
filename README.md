![Course](https://img.shields.io/badge/Course-CME538-blue)

# Mine Safety and Injury Risk Analytics

MineBig combines U.S. MSHA injury, employment and enforcement data to describe mining safety patterns and estimate next-year operator injury rates.

**CME538 | Team 07 - MineBig | D2 development checkpoint | Updated October 28, 2026**

**Project status:** D2 records data preparation, exploratory findings and initial modelling/map prototypes. The team retains the existing notebooks: 05 severity models, 06 next-year injury-rate model and 07 interactive map. No combination or renumbering is planned for this submission. **08 - Thunder Warning** remains future work only.

## Overview

Mining injury counts depend on both hazards and the amount of work performed. We link reported injuries to operator hours, distinguish injury frequency from severity, and examine whether historical injuries and enforcement information help estimate a mine's next-year injury rate. The aim is to support engineering interpretation and prioritization, while making the limits of retrospective observational data explicit.

## Research Question

1. How have reported injuries and exposure-adjusted rates changed over time?
2. How does serious or lost-time injury severity vary among reported injuries?
3. How do operator injury rates differ by commodity, work location and geographic context?
4. Can injury and enforcement history estimate the following year's mine-level operator injury rate?

## Dataset(s)

| Dataset | Source and scope | Purpose |
|---|---|---|
| Accidents | MSHA; 275,067 source rows, 2000-partial 2026 | Injury circumstances, severity and experience |
| Mines | MSHA; 92,028 current mine records | Attributes, keys and location |
| Quarterly Employment | MSHA; 2,761,531 rows, including partial 2026 | Operator hours and employee exposure |
| Inspections | MSHA; 1,160,531 raw rows | Inspection effort and timing |
| Violations | MSHA; 3,103,397 raw rows | S&S, negligence and enforcement history |
| Regional climate experiment | NOAA NCEI nClimDiv; computed 1961-1990 state-month averages, saved release 20261006 | Exploratory severity-feature comparison; not accident-day weather |
| State/county boundaries | U.S. Census Bureau; 2024, 1:20M | Geographic display and coordinate validation |

Sources and citation links appear under References. Raw MSHA files are obtained separately and placed in `data/raw/`; they are not committed. Annual analyses use 2000-2025, while the cleaned incident table retains partial 2026 and requires explicit filtering for full-year comparisons. Record the acquisition date and retain the snapshot: figures above are source-snapshot counts, not fixed counts for every future download. No new license for the source datasets is asserted here; consult their providers' use terms.

## Results - preliminary checkpoint findings

- The integrated operator injury rate declines from 5.95 per 200,000 hours in 2000 to 2.09 in 2025. Reported frequency and severity differ across commodities and work locations.
- The initial annual-model cohort contains 80,045 mine-years. After excluding feature years before 2002, notebook 06 uses 51,953 training, 8,621 validation and 12,090 test-period rows.
- Full-feature gradient boosting has the lowest reported hours-weighted Poisson deviance (2.018), compared with 6.997 for the previous-year baseline. The credibility blend has the lowest RMSE (3.240); the three-year baseline has the lowest MAE (2.168).
- Enforcement adds little beyond history/size/type: the boosting improvement is 0.30%, with a mine-cluster bootstrap interval including zero.
- Notebook 05 now supplies initial severity-model validation and climate ablations. Core logistic-regression AP is 0.0243 for serious injury and 0.6457 for lost-time injury; the serious threshold catches only 20/369 cases with 367 false alarms. Final severity scoring is disabled.
- Notebook 06 produces 2026 forecasts for 3,335 mines. The map displays observed historical rates separately from relative forecast-priority bands.

![Next-year model comparison](deliverables/deliverable-2/figures/06_model_comparison.png)

These are preliminary retrospective results. Feature years 2021-2024 correspond to outcomes in 2022-2025. Test-period results were consulted during development and to choose the forecast model; they should not be presented as a wholly untouched final holdout. See the D2 report for evaluation caveats and the complete metric table.

## Methodology

1. Validate five MSHA source files and standardize identifiers/missing values.
2. Define eligible injuries, serious/lost-time flags and operator/contractor status.
3. Aggregate matching operator injuries and hours, excluding office subunit 99.
4. Deduplicate enforcement records and join exact-year history to the exposure table.
5. Compare annual-rate baselines, a credibility blend, Poisson regression and gradient boosting using chronological splits.
6. Compare incident-level severity models and regional-climate ablations on validation data.
7. Review calibration, ranking, incremental feature value and geographic patterns before the final evaluation.

Initial continuous annual-rate and incident-level severity pipelines are implemented. Notebook 05 defaults to `injuries_clean.csv.gz`; `injuries_model.csv.gz` provides optional previous-year context that remains to be evaluated in this workstream. Binary next-year flags in notebook 04 are secondary/exploratory targets and are not the target fitted by notebook 06.

## Repository Structure

| Location | Contents |
|---|---|
| `data/raw/` | Locally supplied MSHA files and definitions |
| `data/processed/` | Cleaned/model tables, quality logs and predictions |
| `data/external/` | Census boundary archives cached by notebook 07 |
| `notebooks/` | Current notebooks 00-07; notebook 08 Thunder Warning is future work |
| `reports/notebook05/` | Severity validation outputs, diagnostic plots and climate-ablation results |
| `src/msha.py` | Shared loading, cleaning, validation and plotting helpers |
| `figures/` | Notebook-generated PNG figures and interactive HTML map |
| `deliverables/deliverable-1/` | Proposal materials |
| `deliverables/deliverable-2/` | Progress report, contribution record, WBS and selected figure copies |

## Quick Start

- Read the [D2 progress report](deliverables/deliverable-2/progress-report.md).
- Inspect [notebook 05](notebooks/05_injury_severity_model.ipynb) for initial severity validation; keep final test scoring disabled during development.
- Inspect [notebook 06](notebooks/06_next_year_risk_model.ipynb) for saved model comparisons.
- Download [the interactive map](figures/mine_injury_map.html) and open it locally with internet access. Use the layer controls to distinguish historical rates and 2026 forecast bands.
- Review [individual contributions](deliverables/deliverable-2/individual-contributions.md) and the [updated WBS](deliverables/deliverable-2/updated-wbs.md).

## How to run

### Prerequisites and installation

Use a local Python 3.11 environment with JupyterLab and the complete repository, including the current `src/msha.py`. The raw Violations file is approximately 1.4 GB; use the notebooks' chunked loading and allow sufficient memory and disk space. The map needs internet access for the first Census boundary download and for external JavaScript/CSS and map tiles when viewed.

From the repository root:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Or on macOS/Linux:

```bash
source .venv/bin/activate
```

Then install the project requirements and the dependencies used by the latest notebooks:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install "pandas>=2.2,<3" "scikit-learn>=1.4,<2"
python -m pip install scipy geopandas folium jupyterlab
python -m ipykernel install --user --name minebig --display-name "Python (MineBig)"
```

These are compatibility requirements for the supplied code, not a lockfile from a verified clean run. In particular, notebook 06 uses `include_groups=False` and categorical features inferred from pandas dtypes. After the team verifies a clean run, record the exact package versions used.

### Data setup

Obtain the five MSHA source datasets from MSHA Open Government Data and place the following files directly in `data/raw/` (not inside an extra extracted folder):

- `Accidents.txt`
- `Mines.txt`
- `MinesProdQuarterly.txt`
- `Inspections.txt`
- `Violations.txt`, or `Violations.zip` for automatic extraction by the current helper

Also retain their matching `Accidents_Definition_File.txt`, `Mines_Definition_File.txt`, `MinesProdQuarterly_Definition_File.txt`, `Inspections_Definition_File.txt` and `Violations_Definition_File.txt` for notebook 00's schema/code checks. Missing definition files cause those comparisons to be skipped, so include them for a complete validation run. Raw files are not committed to GitHub. A newer MSHA download may produce different totals; record its download date and retain the snapshot used for the report.

### Notebook execution order and expected outputs

Start JupyterLab from the repository root:

```bash
python -m jupyterlab
```

Open each notebook under `notebooks/`, select **Python (MineBig)** and use **Restart Kernel and Run All Cells**. The notebooks use `sys.path.append("..")`, so their working directory must be `notebooks/`. Follow this order; notebook 05 is a separate severity branch, while notebook 06 is the annual-rate branch. Notebook 05 defaults to the cleaned table from 01; its optional context requires 04. The numbered order below provides a convenient full-project walkthrough.

| Step | Notebook in `notebooks/` | Purpose and main outputs |
|---|---|---|
| 1 | `00_data_investigation.ipynb` | Validate all five raw sources; write `data_quality_log_00.csv`, `missing_profile_00.csv`, `key_duplicates_00.csv` and `00_*.png`. |
| 2 | `01_accidents_eda.ipynb` | Clean eligible injuries, create severity/contractor flags; write `injuries_clean.csv.gz` and injury EDA figures. |
| 3 | `02_employment_and_rates.ipynb` | Aggregate operator exposure and injury rates; write `mine_year_exposure.csv.gz` and `rates_*.png`. |
| 4 | `03_inspections_and_violations.ipynb` | Deduplicate and aggregate enforcement; write `inspections_mine_year.csv.gz`, `violations_mine_year.csv.gz`, `violation_duplicates_audit.csv`, `data_quality_log_03.csv` and `03_*.png`. |
| 5 | `04_mine_year_table_and_target.ipynb` | Join exposure/enforcement/history and targets; write `mine_year_table.csv.gz`, `injuries_model.csv.gz`, `merge_attrition_04.csv`, `data_quality_log.csv` and `04_*.png`. |
| 6 | `05_injury_severity_model.ipynb` | Compare serious/lost-time models and climate ablations; write validation tables, plots and metadata under `reports/notebook05/core/`. Final scoring is disabled by default. |
| 7 | `06_next_year_risk_model.ipynb` | Fit and compare annual-rate baselines/models; write `predictions_test.csv`, `predictions_2026.csv` and `06_*.png`. |
| 8 | `07_interactive_map.ipynb` | Create `mine_injury_map.html` and `map_state_rates_2021_2025.png`; cache Census boundaries under `data/external/`. |

Notebooks 00-04 and 06 write CSV outputs to `data/processed/`; their figures and notebook 07's map HTML go to the root `figures/` folder. Notebook 05 writes validation CSVs, diagnostic PNGs and run metadata to `reports/notebook05/core/`, and climate comparisons to its `climate_ablation/` subfolder. The D2 report keeps copies of its selected figures under `deliverables/deliverable-2/figures/`.

For a shorter model-only run, start at notebook 06 if the current `mine_year_table.csv.gz` is already available. Notebook 07 still needs `mine_year_exposure.csv.gz` and raw `Mines.txt`; it omits the forecast layer if `predictions_2026.csv` is missing. To view the existing map without rerunning, download `figures/mine_injury_map.html` and open it in a browser with internet access. The GitHub HTML source view is not the interactive map.

### Severity-model settings and climate inputs

Keep `USE_NOTEBOOK04_CONTEXT=False`, `RUN_FINAL_TEST=False` and `REFRESH_CLIMATE=False` to reproduce the supplied development settings. Notebook 05 excludes partial 2026, trains on incident years 2000-2017 and validates on 2018-2021. Its 2022-2025 test is not scored by default. The full Run All executes Section 6B, which requires internet on its first run to fetch NOAA temperature and precipitation files; no API key or extra package is needed. It caches raw files under `data/raw/noaa_climate/` and a computed lookup plus metadata under `data/processed/`. Keep `state_month_climate_1961_1990.csv` and `state_month_climate_1961_1990_metadata.json` together. A fresh download can use a newer release than the saved 20261006 experiment.

For the core-only severity workflow, run Sections 1-6, skip Section 6B, and continue with Sections 7-8 with final scoring disabled. Optional context changes the experiment and writes to `reports/notebook05/with_context/`; review it before final scoring. The current final-test code scores the selected core/context model, not the climate-ablation winner automatically. Enable final scoring only after the team freezes features, models and threshold rules.

### Verification and troubleshooting

For the supplied snapshot, notebook 04 records 382,330 mine-year rows (77 columns), 228,723 injury-model rows (39 columns), and 80,045 mine-years in the initial model set. Its combined log records 106 PASS and 77 INFO entries, with no FAIL entries in the saved output. Notebook 06 uses 51,953 training, 8,621 validation and 12,090 test rows after excluding feature years before 2002; its forecast output contains 3,335 mines.

Inspect the new data-quality log, confirm the expected output files exist, and open the map to check its layer controls and forecasts. If these totals change, investigate the source snapshot and filtering rather than changing checks to force agreement. For `No module named src`, check the repository structure and notebook working directory. Missing `DQLog` or plotting helpers indicate an outdated `src/msha.py`. Missing geospatial packages require installation into the same kernel environment.

The documentation revision was checked against the supplied notebook code, saved outputs and figures. A fresh end-to-end execution has not been performed during this revision because the current shared helper and five raw source files were not supplied. The repository integrator should complete that clean run before submission and record the environment and outcome.

## Limitations

The rate numerator excludes contractors because matching contractor hours are unavailable. Current mine attributes and later reporting revisions do not guarantee information availability at historical cutoffs. The 20,000-hour requirement in both t and t+1 selects continuing operations and limits small-mine generalization. Serious injuries are rare and the initial severity model has low precision/recall. Severity is conditional on a reported injury, not accident occurrence in the workforce. Regional historical climate is a coarse proxy and largely overlaps state information in the validation experiment. Rates change over time, and per-mine forecasts have uncertainty. Enforcement associations are not causal safety effects. The map uses current locations; the serious-injury heat layer is a count display, not a rate. Test-period reuse limits claims of independent generalization.

## Future Work

### Notebook structure retained by team agreement

The team will submit the existing notebooks without combining or renumbering them. Notebook 05 remains Injury Severity Models, notebook 06 remains the Next-Year Injury-Rate Model, and notebook 07 remains the Interactive Map. The supplied initial results are retained as development evidence. The earlier consolidation proposal is not part of the submission plan.

| Notebook | D2 status | Next step |
|---|---|---|
| 05 - Injury Severity Models | Initial validation and climate ablations supplied; final scoring disabled | Review context, calibration and threshold choices before reserved scoring |
| 06 - Next-Year Injury-Rate Model | Initial annual-rate comparisons and forecasts supplied | Review temporal evaluation, historical feature availability and stability |
| 07 - Interactive Map | Separate map implementation and exported artifacts supplied | Verify layers, coverage and reproduction with notebook 06 outputs |
| 08 - Thunder Warning | Future work only; not implemented or evaluated at D2 | Define the thunder-warning objective and assess suitable weather data and feasibility |

### Future work: Notebook 08 - Thunder Warning

Notebook 08 is a proposed extension for thunder warning. Its precise warning target, geographic coverage, lead time, data source and evaluation approach remain to be defined. No notebook implementation, warning thresholds, warning accuracy or operational capability is claimed in this submission. It is not required to reproduce D2.

A possible first step is to assess whether suitable time- and location-specific thunderstorm or lightning observations and corresponding weather inputs are available. The team would then define a retrospective prototype and evaluate warning lead time, false alarms and missed events using an appropriate temporal split. These are proposed planning steps, not agreed technical specifications or completed results. The regional monthly climate averages explored in notebook 05 do not provide event-level thunder observations and do not demonstrate thunder-warning capability.

Ownership and milestones for notebook 08 remain to be agreed. The extension should proceed only after the existing workflows have been reviewed and reproduced; if adequate data or time are unavailable, retain it as future work with a documented feasibility assessment.

Current priorities are severity-model review (Eric), data timing/provenance checks (Peter), annual-model evaluation and map verification (Yash), and evidence synthesis, execution instructions and final presentation (Haeon). The team will complete a clean rerun and cross-review.

## Contributors

| Name | Documented role |
|---|---|
| Peter Haroon | Data preparation, validation and integration; notebooks 00/03/04 |
| Yash Borad | EDA, rate modelling, maps and repository integration; notebooks 01/02/06/07 |
| Haeon Shin (Angela) | README, D2 report, contribution record, work plan and submission preparation |
| Eric Kim | Severity workstream: supplied notebook 05 with core-model validation, calibration/threshold diagnostics and climate ablations; draft review and final evaluation remain |

## References

- MSHA, Open Government Data: https://www.msha.gov/data-and-reports . Dataset names and cleaning rules are documented in notebooks 00-04 and their corresponding definition files.
- U.S. Census Bureau, Cartographic Boundary Files: https://www.census.gov/geographies/mapping-files/time-series/geo/carto-boundary-file.html . Notebook 07 uses the 2024 1:20M state/county archives.
- NOAA NCEI nClimDiv monthly data: https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/ . Notebook 05 records the source release, hashes and derived climate averages.
- CME538 course-provided README template and Deliverable 2 requirements.

Notebook 05 discloses ChatGPT assistance and is marked as a draft for Eric to review, run and explain. Saved outputs demonstrate initial experiments, not completed independent team review.

## Acknowledgements

We acknowledge MSHA and the U.S. Census Bureau for the source data and geographic boundaries, and the CME538 teaching team for project guidance.
