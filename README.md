![Course](https://img.shields.io/badge/Course-CME538-blue)

# Mine Safety and Injury Risk Analytics

MineBig combines U.S. MSHA injury, employment and enforcement data to describe mining safety patterns and estimate next-year operator injury rates.

**CME538 | Team 07 - MineBig | Updated October 27, 2026**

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
| State/county boundaries | U.S. Census Bureau; 2024, 1:20M | Geographic display and coordinate validation |

Sources and citation links appear under References. Raw MSHA files are obtained separately and placed in `data/raw/`; they are not committed. Annual analyses use 2000-2025, while the cleaned incident table retains partial 2026 and requires explicit filtering for full-year comparisons. Record the acquisition date and retain the snapshot: figures above are source-snapshot counts, not fixed counts for every future download. No new license for the source datasets is asserted here; consult their providers' use terms.

## Results

- The integrated operator injury rate declines from 5.95 per 200,000 hours in 2000 to 2.09 in 2025. Reported frequency and severity differ across commodities and work locations.
- The initial annual-model cohort contains 80,045 mine-years. After excluding feature years before 2002, notebook 06 uses 51,953 training, 8,621 validation and 12,090 test-period rows.
- Full-feature gradient boosting has the lowest reported hours-weighted Poisson deviance (2.018), compared with 6.997 for the previous-year baseline. The credibility blend has the lowest RMSE (3.240); the three-year baseline has the lowest MAE (2.168).
- Enforcement adds little beyond history/size/type: the boosting improvement is 0.30%, with a mine-cluster bootstrap interval including zero.
- Notebook 06 produces 2026 forecasts for 3,335 mines. The map displays observed historical rates separately from relative forecast-priority bands.

![Next-year model comparison](deliverables/deliverable-2/figures/06_model_comparison.png)

These are preliminary retrospective results. Feature years 2021-2024 correspond to outcomes in 2022-2025. Test-period results were consulted during development and to choose the forecast model; they should not be presented as a wholly untouched final holdout. See the D2 report for evaluation caveats and the complete metric table.

## Methodology

1. Validate five MSHA source files and standardize identifiers/missing values.
2. Define eligible injuries, serious/lost-time flags and operator/contractor status.
3. Aggregate matching operator injuries and hours, excluding office subunit 99.
4. Deduplicate enforcement records and join exact-year history to the exposure table.
5. Compare annual-rate baselines, a credibility blend, Poisson regression and gradient boosting using chronological splits.
6. Review calibration, ranking, enforcement contribution and geographic patterns.

The continuous annual-rate model is implemented. Incident-level severity modelling remains pending; its prepared input is `injuries_model.csv.gz`. Binary next-year flags in notebook 04 are secondary/exploratory targets and are not the target fitted by notebook 06.

## Repository Structure

| Location | Contents |
|---|---|
| `data/raw/` | Locally supplied MSHA files and definitions |
| `data/processed/` | Cleaned/model tables, quality logs and predictions |
| `data/external/` | Census boundary archives cached by notebook 07 |
| `notebooks/` | Analysis notebooks 00, 01, 02, 03, 04, 06 and 07 |
| `src/msha.py` | Shared loading, cleaning, validation and plotting helpers |
| `figures/` | Notebook-generated PNG figures and interactive HTML map |
| `deliverables/deliverable-1/` | Proposal materials |
| `deliverables/deliverable-2/` | Progress report, PDF, contribution record, WBS and selected figure copies |

## Quick Start

- Read the [D2 progress report](deliverables/deliverable-2/progress-report.md) or [PDF report](deliverables/deliverable-2/CME538_Deliverable2_Updated.pdf).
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

Open each notebook under `notebooks/`, select **Python (MineBig)** and use **Restart Kernel and Run All Cells**. The notebooks use `sys.path.append("..")`, so their working directory must be `notebooks/`. Follow this order; there is no notebook 05 in the supplied implementation, and it is not required for notebooks 06 or 07.

| Step | Notebook in `notebooks/` | Purpose and main outputs |
|---|---|---|
| 1 | `00_data_investigation.ipynb` | Validate all five raw sources; write `data_quality_log_00.csv`, `missing_profile_00.csv`, `key_duplicates_00.csv` and `00_*.png`. |
| 2 | `01_accidents_eda.ipynb` | Clean eligible injuries, create severity/contractor flags; write `injuries_clean.csv.gz` and injury EDA figures. |
| 3 | `02_employment_and_rates.ipynb` | Aggregate operator exposure and injury rates; write `mine_year_exposure.csv.gz` and `rates_*.png`. |
| 4 | `03_inspections_and_violations.ipynb` | Deduplicate and aggregate enforcement; write `inspections_mine_year.csv.gz`, `violations_mine_year.csv.gz`, `violation_duplicates_audit.csv`, `data_quality_log_03.csv` and `03_*.png`. |
| 5 | `04_mine_year_table_and_target.ipynb` | Join exposure/enforcement/history and targets; write `mine_year_table.csv.gz`, `injuries_model.csv.gz`, `merge_attrition_04.csv`, `data_quality_log.csv` and `04_*.png`. |
| 6 | `06_next_year_risk_model.ipynb` | Fit and compare annual-rate baselines/models; write `predictions_test.csv`, `predictions_2026.csv` and `06_*.png`. |
| 7 | `07_interactive_map.ipynb` | Create `mine_injury_map.html` and `map_state_rates_2021_2025.png`; cache Census boundaries under `data/external/`. |

CSV outputs go to `data/processed/`; notebook-generated figures and map HTML go to the root `figures/` folder. The D2 report keeps copies of its selected figures under `deliverables/deliverable-2/figures/`.

For a shorter model-only run, start at notebook 06 if the current `mine_year_table.csv.gz` is already available. Notebook 07 still needs `mine_year_exposure.csv.gz` and raw `Mines.txt`; it omits the forecast layer if `predictions_2026.csv` is missing. To view the existing map without rerunning, download `figures/mine_injury_map.html` and open it in a browser with internet access. The GitHub HTML source view is not the interactive map.

### Verification and troubleshooting

For the supplied snapshot, notebook 04 records 382,330 mine-year rows (77 columns), 228,723 injury-model rows (39 columns), and 80,045 mine-years in the initial model set. Its combined log records 106 PASS and 77 INFO entries, with no FAIL entries in the saved output. Notebook 06 uses 51,953 training, 8,621 validation and 12,090 test rows after excluding feature years before 2002; its forecast output contains 3,335 mines.

Inspect the new data-quality log, confirm the expected output files exist, and open the map to check its layer controls and forecasts. If these totals change, investigate the source snapshot and filtering rather than changing checks to force agreement. For `No module named src`, check the repository structure and notebook working directory. Missing `DQLog` or plotting helpers indicate an outdated `src/msha.py`. Missing geospatial packages require installation into the same kernel environment.

The documentation revision was checked against the supplied notebook code, saved outputs and figures. A fresh end-to-end execution has not been performed during this revision because the current shared helper and five raw source files were not supplied. The repository integrator should complete that clean run before submission and record the environment and outcome.

## Limitations

The rate numerator excludes contractors because matching contractor hours are unavailable. Current mine attributes and later reporting revisions do not guarantee information availability at historical cutoffs. The 20,000-hour requirement in both t and t+1 selects continuing operations and limits small-mine generalization. Serious injuries are rare, rates change over time, and per-mine forecasts have uncertainty. Enforcement associations are not causal safety effects. The map uses current locations; the serious-injury heat layer is a count display, not a rate. Test-period reuse limits claims of independent generalization.

## Future Work

Complete Eric's incident-level severity work, review historical feature availability and evaluation design, assess exposure-threshold sensitivity, and perform a documented clean rerun. Haeon will consolidate the demonstration and final report after these reviews. See the WBS for proposed internal milestones.

## Contributors

| Name | Documented role |
|---|---|
| Peter Haroon | Data preparation, validation and integration; notebooks 00/03/04 |
| Yash Borad | EDA, rate modelling, maps and repository integration; notebooks 01/02/06/07 |
| Haeon Shin (Angela) | README, D2 report, contribution record, work plan and documentation handoff |
| Eric Kim | Assigned remaining severity modelling and evaluation; completed artifact not yet supplied |

## References

- MSHA, Open Government Data: https://www.msha.gov/data-and-reports . Dataset names and cleaning rules are documented in notebooks 00-04 and their corresponding definition files.
- U.S. Census Bureau, Cartographic Boundary Files: https://www.census.gov/geographies/mapping-files/time-series/geo/carto-boundary-file.html . Notebook 07 uses the 2024 1:20M state/county archives.
- CME538 course-provided README template and Deliverable 2 requirements.

## Acknowledgements

We acknowledge MSHA and the U.S. Census Bureau for the source data and geographic boundaries, and the CME538 teaching team for project guidance.
