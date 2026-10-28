# Mine Safety and Injury Risk Analytics

**Deliverable 2: Project Development Checkpoint**

**CME538 | Team 07 - MineBig | Revised October 28, 2026**

**Members:** Peter Haroon, Yash Borad, Eric Kim and Haeon Shin

## 1. Project Progress Summary

Since Deliverable 1, the team has prepared and integrated the MSHA data, completed exploratory analyses, and tested initial severity and annual-rate modelling approaches. The supplied map and forecasts are development prototypes. The results establish a foundation for further work; they do not constitute a finished predictive or warning system.

Following the team meeting, the team agreed to retain the existing notebook structure without combining notebooks 06 and 07. Notebook 08, Thunder Warning, will remain future work. The present submission reports completed preparation and initial experiments, alongside the validation, reproduction and communication work still needed.

The research questions concern injury trends, severity among reported injuries, exposure-adjusted differences and next-year operator injury rates. The next phase asks whether the initial predictive signal is stable and useful enough to support appropriately qualified conclusions. Evaluation design, false alarms, missed cases and historical feature availability remain substantive challenges.

| Component | Current progress | Evidence |
|---|---|---|
| Raw-source validation and enforcement preparation | Implemented | Peter's notebooks 00 and 03 |
| Injury EDA and exposure-adjusted rates | Implemented | Yash's notebooks 01 and 02 |
| Mine-year and incident-level modelling tables | Implemented, joins checked | Peter's notebook 04 |
| Annual-rate baselines and learned models | Initial implementation and retrospective comparison completed; evaluation protocol under review | Yash's notebook 06 |
| Interactive mapping and forecast layers | Implemented; exported HTML and PNG supplied | Yash's notebook 07 and map artifacts |
| Incident-level severity models | Initial validation comparisons and climate ablations available; final scoring disabled | Notebook 05, assigned to Eric |
| Thunder Warning (planned 08) | Future work; not implemented | Section 5 |
| Documentation and independent reproduction | Documents revised; clean rerun pending | Section 4, README and updated WBS |

Implementation changes include chunked processing of the large Violations file, explicit duplicate resolution, exposure-normalized enforcement features, a 20,000-hour model-cohort threshold, national-rate normalization and a credibility-blend baseline. These refine the original annual prediction plan; they do not change it from quarterly to annual prediction. A static/interactive map adds a prototype for communicating findings. These implementations establish feasibility, but their existence does not establish useful predictive performance or a finished engineering tool.

The work completed so far exposed the main remaining challenges: rare serious outcomes are difficult to identify, class-weighted scores need calibration, enforcement contributes little beyond injury history, and the annual-model evaluation needs a clearer separation between development and final assessment. The next phase will test these limitations and integrate the evidence, rather than simply add more models.

## 2. Dataset Acquisition and Preparation

### 2.1 Sources and coverage

The five source datasets were obtained from MSHA Open Government Data as text files/archives. They are pipe-delimited and read with Latin-1 encoding through the shared `src/msha.py` helper. The analysis also uses 2024 U.S. Census state/county boundaries for mapping. Exact raw download dates should be recorded with the team's source snapshot; notebook update dates are not acquisition dates.

| MSHA source | Raw rows in saved validation output | Use |
|---|---:|---|
| Accidents | 275,067 | Reported injuries, severity, work context and experience |
| Mines | 92,028 | Mine identifiers, current attributes and location |
| Quarterly Employment / MinesProdQuarterly | 2,761,531 | Operator hours and employee exposure |
| Inspections | 1,160,531 | Inspection timing, type and inspector effort |
| Violations | 3,103,397 | Violations, S&S, negligence and enforcement history |

The sources include partial 2026 records. Annual rate summaries use 2000-2025. The cleaned incident table retains 2000-partial 2026, so it must be filtered explicitly for any full-year comparison or future severity model. Census boundaries provide geography rather than safety outcomes. The five-source D1 plan is now implemented. Notebook 05 adds an exploratory NOAA NCEI nClimDiv source beyond that plan: computed 1961-1990 state-month temperature and precipitation averages, using the saved 20261006 release. This is regional historical climate, not observed weather on an accident date. It remains a bounded validation experiment; more detailed weather integration is optional.

### 2.2 Cleaning and quality controls

Notebook 00 compares raw line counts with parsed row counts, checks required headers and definition-file codes, profiles missing values and verifies primary/foreign keys. Identifiers remain strings to preserve leading zeros. Missing markers such as `?`, `NULL` and `NO VALUE FOUND` become missing values. Structural missingness is retained: an underground-only field, for example, is not applicable to every injury.

![Missing values across the five MSHA sources](figures/00_missing_values.png)

**Figure 1.** Peter's notebook 00 separates blank fields from placeholder-coded missingness. The distinction prevents placeholder text from being treated as a meaningful category.

Notebook 01 retains eligible injury codes 01-06, defines serious outcomes as fatality/permanent disability (01-02), and lost-time outcomes as codes 01-04. Its saved table has 228,723 rows and 28 columns, including 3,698 serious injuries and 113,489 lost-time injuries across the retained period, including partial 2026. Contractor injuries remain available for severity description but are excluded from operator rate numerators because corresponding contractor hours are unavailable. Notebook 02 also excludes office subunit 99 from rate calculations and aggregates injuries and matching operator hours by mine-year.

Notebook 03 resolves one repeated inspection event and 51 repeated violation numbers after checking that relevant substantive fields agree. The violation audit retains the alternative docket information. Inspections are assigned to closure year; violations to issue year. Pre-2000 and partial-2026 enforcement records are excluded; vacated violations are not counted as active violations. Inspector hours subtract supervisor/trainee hours from the corresponding totals. Exact category-value guards protect S&S and negligence flags from silent schema changes.

### 2.3 Integration and modelling tables

Notebook 04 validates join cardinality and row counts, records unmatched enforcement coverage, and reconciles injury/exposure totals against earlier notebooks. History joins use exact calendar years t-1 and t-2, rather than assuming the preceding row is the preceding year. Unmatched enforcement counts are filled with zero under the assumption that the source files contain complete reporting coverage; undefined ratios remain missing.

| Processed table | Saved dimensions | Purpose |
|---|---|---|
| `mine_year_exposure.csv.gz` | 382,330 x 16 | Operator exposure and injury rates, 2000-2025 |
| `inspections_mine_year.csv.gz` | 347,592 x 8 | Annual inspection features |
| `violations_mine_year.csv.gz` | 252,056 x 16 | Annual violation features |
| `mine_year_table.csv.gz` | 382,330 x 77 | Exposure, enforcement, history and next-year targets |
| `injuries_model.csv.gz` | 228,723 x 39 | Incident-level severity inputs with previous-year context |

The combined quality log in notebook 04 contains 183 entries: 106 PASS and 77 INFO. These are the supplied saved results, not a new independent rerun. The injury-model preparation additionally sets 8,599 invalid accident times and 7,439 invalid shift times to missing, flags 7,615 inconsistent experience records, and attaches previous-year context to 98.7% of 2001-2025 injuries.

![Mine-year attrition and retained source coverage](figures/04_merge_attrition.png)

**Figure 2.** Peter's notebook 04 tracks the modelling cohort from 369,066 exposure mine-years in 2000-2024 to 80,045 with at least 20,000 hours in both t and t+1. This retains 21.7% of mine-years, 83.8% of hours, 86.4% of operator injuries, 45.7% of inspections and 67.7% of violations.

Requiring sufficient exposure in t+1 excludes mines that close or shrink; model conclusions therefore apply to a selected continuing-mine population. Outcome columns ending in `_next` or beginning with `y_` are separated from predictors. Delayed special-assessment fields are excluded from notebook 06. The binary next-year targets are exploratory/secondary targets; the implemented notebook 06 predicts the continuous `rate_next`.

## 3. Initial Analysis and Preliminary Results

### 3.1 Trends, severity and engineering context

Rates are calculated as total eligible operator injuries divided by matching total operator hours, multiplied by 200,000; group rates are not averages of individual mine rates. The integrated table reproduces the overall rate decline from 5.95 in 2000 to 2.09 in 2025. Reported rates fell as well as counts, so the count decline is not explained by reduced exposure alone. These observational trends do not establish the effects of particular safety interventions.

![Injury rates, outcome prevalence and enforcement intensity over time](figures/04_temporal_trends.png)

**Figure 3.** Peter's notebook 04 reconciles exposure-adjusted trends, describes the next-year binary outcomes and compares S&S intensity. Panel B is exploratory target analysis, not the fitted model's prediction metric.

Yash's notebook 02 shows higher pooled operator rates in coal than in other commodity groups. In 2021-2025, underground metal operations have approximately 2.0 injuries per 200,000 hours but 4.5 serious injuries per 10 million hours, illustrating that injury frequency and severity can rank work contexts differently. The descriptive severity analysis also identifies ground falls, powered haulage and machinery as important severe-injury contexts. Those comparisons describe reported injuries, not causal effects or a completed severity classifier.

Peter's enforcement analysis distinguishes inspection effort from violations and from the severity of cited conditions. Feature exploration shows strong relationships among mine size, injury history and raw enforcement counts, motivating per-hour features and an explicit comparison of models with and without enforcement. A univariate association does not establish incremental predictive value after injury history is included.

### 3.2 Next-year rate modelling

Notebook 06 predicts operator injuries per 200,000 hours in t+1. It compares pooled-average, previous-year and three-year baselines, a credibility blend toward similar mines, Poisson regression and Poisson-loss gradient boosting. Regression and boosting are each fitted with history/size/type alone and with enforcement features added. This combination provides interpretable and flexible comparators for a noisy, nonnegative outcome.

| Split | Feature years t | Outcome years t+1 | Mine-years |
|---|---|---|---:|
| Training | 2002-2017 | 2003-2018 | 51,953 |
| Validation | 2018-2020 | 2019-2021 | 8,621 |
| Test-period evaluation | 2021-2024 | 2022-2025 | 12,090 |

The 80,045-row cohort becomes 72,664 rows after removing t=2000-2001. Model settings are selected on validation years and refitted on 2002-2020 before the reported test-period comparison. Rates are normalized by the year-t national rate of mines with at least 20,000 hours, then converted back to injury-rate units. The credibility parameter selected on validation is 200,000 hours; the chosen boosting setting is the medium configuration. Future exposure is used for evaluation weights and retrospective cohort selection, not as a prediction feature.

| Method | Hours-weighted Poisson deviance | RMSE | MAE |
|---|---:|---:|---:|
| Pooled average | 3.410 | 3.769 | 3.171 |
| Previous-year rate | 6.997 | 4.223 | 2.318 |
| Three-year rate | 4.042 | 3.552 | **2.168** |
| Credibility blend | 2.035 | **3.240** | 2.277 |
| Poisson regression: history | 2.102 | 3.247 | 2.235 |
| Gradient boosting: history | 2.024 | 3.243 | 2.190 |
| Poisson regression: history + enforcement | 2.090 | 3.249 | 2.241 |
| Gradient boosting: history + enforcement | **2.018** | 3.242 | 2.187 |

RMSE and MAE are unweighted and expressed in injuries per 200,000 hours. Deviance is hours-weighted on the rate scale; zero predictions are clipped to 0.001 when scored. Values are transcribed from notebook 06's saved output, rounded to three decimals.

![Comparison of annual-rate prediction methods](figures/06_model_comparison.png)

**Figure 4.** Yash's notebook 06 compares the same methods and test-period rows. Full-feature boosting is best on deviance; the blend has the lowest RMSE, and the three-year baseline has the lowest MAE. No method is best on every metric.

Adding enforcement reduces deviance by 0.5571% for Poisson regression and 0.2973% for boosting. A 300-replicate mine-cluster bootstrap gives gain intervals of [0.0039, 0.0186] and [-0.0017, 0.0135], respectively. The boosting interval includes zero, so a reliable added benefit is not established. This does not imply inspections have no safety effect.

![Calibration and ranking of annual-rate predictions](figures/06_calibration_ranking.png)

**Figure 5.** Yash's calibration/ranking comparison. The full-feature model's predicted level is 0.963 of the actual pooled rate, and its highest predicted-rate tenth has a pooled actual rate of 5.44 (lift 2.38). Simple recent-rate baselines have higher top-decile lift, so improved calibration should not be described as uniformly better ranking.

The current code selects the forecast model using test-period deviance, and its narrative notes that test performance was inspected during normalization development. Therefore these results are preliminary retrospective evidence, not a fully untouched final holdout. Before the final demonstration, freeze the modelling choices and document a revised evaluation protocol, such as nested rolling-origin assessment; do not call previously inspected years unseen.

### 3.3 Forecasts and mapping

The selected full-feature boosting model is refitted on all 2002-2024 model rows and produces 2026 forecasts for 3,335 mines with at least 20,000 hours in 2025. It assigns 334 High, 667 Elevated and 2,334 Typical bands by predicted-rate quantiles. The rounded High and Elevated cutoffs are 3.18 and 2.02 injuries per 200,000 hours. These bands are relative priorities, not safety certifications or observed 2026 outcomes.

![State-level operator injury rates](figures/map_state_rates_2021_2025.png)

**Figure 6.** Yash's static map summarizes 2021-2025 operator rates for the contiguous United States. The exported interactive map also contains historical state, county, mine, serious-injury-count and forecast layers. The heat map depicts serious-injury counts, not exposure-adjusted risk.

The map uses recorded state/county codes for aggregation and checks coordinates for mine points. Current location attributes and exposure thresholds limit interpretation. The supplied notebook 07 contains code and narrative but no saved cell outputs; the separately supplied HTML and PNG provide evidence of exported map artifacts. Its execution should be included in the clean rerun.

### 3.4 Initial severity modelling and lessons learned

The supplied notebook 05 is assigned to Eric and marked as a draft for review. It provides an implemented severity workflow with saved validation outputs, rather than an unfinished model specification. It compares a constant baseline, ordinary and class-weighted logistic regression, a decision tree and a random forest for serious and lost-time outcomes among reported eligible injuries. This population includes contractor and office injuries and differs from notebook 06's operator rate population. Scores do not estimate accident occurrence among all workers.

The core run uses `injuries_clean.csv.gz`, not notebook 04's additional context. It retains 225,278 injuries in 2000-2025: 183,861 training records (2000-2017), 21,139 validation records (2018-2021) and 20,278 reserved test records (2022-2025). Imputation, scaling and category encoding are fitted on training rows only. Core inputs cover year, experience, contractor status, sector, work area and occupation; outcome-revealing fields are excluded. The optional previous-year mine context has not been evaluated in this supplied run.

| Core validation outcome | Serious injury | Lost-time injury |
|---|---:|---:|
| Constant-baseline average precision (AP) | 0.0175 | 0.4869 |
| Selected logistic-regression AP | 0.0243 | 0.6457 |
| Selected threshold | 0.0362 | 0.2623 |
| Precision at selected threshold | 5.17% | 50.08% |
| Recall at selected threshold | 5.42% | 96.07% |
| True positives / actual positives | 20 / 369 | 9,888 / 10,292 |
| False positives | 367 | 9,858 |

The learned models show some ranking signal, particularly for lost-time injuries, but the serious-injury model misses most serious cases and produces many false alarms. Class weighting alone does not solve this problem and its scores are not automatically calibrated probabilities. The same validation set selects the model/threshold and reports its performance, so these are development results. The default `RUN_FINAL_TEST=False` was retained in the saved run; final test metrics were not computed. Earlier EDA has seen these years, so they are reserved from this notebook's tuning, not wholly unseen to the team.

Section 6B evaluates state-month climate and controlled input ablations with logistic regression. Climate raises lost-time AP from 0.64589 (core + month) to 0.65572, but after adding state the gain is only 0.00015. The serious-injury gain beyond month is approximately 0.00009, with a mine-cluster bootstrap interval crossing zero. These results suggest limited additional information beyond geography, not a demonstrated causal weather effect. The climate experiment does not automatically replace the selected core model or its final-test path.

**Remaining severity work.** Eric will test whether verified previous-year mine context improves validation performance, review threshold trade-offs and calibration, and check sensitivity to experience screening and training period. Peter will verify the context fields and their historical availability. The team will freeze the chosen experiment before enabling final scoring. Haeon will prepare a side-by-side interpretation of the two targets, explaining why higher AP does not by itself make a useful warning system. Detailed site-weather data and additional complex models are optional extensions, not prerequisites for completing the core project.

## 4. Project Documentation and Reproducibility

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

## 5. Updated Project Plan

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

### Remaining work on the current project

| Workstream | Remaining work | Owner / support |
|---|---|---|
| Data and provenance | Verify source snapshot, historical feature availability and exposure sensitivity | Peter / Yash |
| Severity (05) | Review previous-year context, calibration and threshold trade-offs; freeze choices before final scoring | Eric / Peter |
| Annual prediction (06) | Review test-period reuse, document evaluation protocol and assess stability | Yash / Eric and Peter |
| Map (07) | Verify historical and forecast layers, coverage, labels and output dependencies | Yash / Peter |
| Documentation and reproduction | Follow execution instructions, record environment, check links and synthesize limitations | Haeon / Yash and Peter |
| Final presentation | Explain preliminary findings and remaining limitations clearly | Haeon / all |

The sequence is to review inputs and evaluation choices, complete focused checks, reproduce the current pipeline and integrate the final narrative. Confirm official deadlines with the course schedule. Thunder Warning is a separate future extension, not a completed component or a dependency of the current project. Existing prototypes establish feasibility but do not replace evaluation and independent reproduction.

### Proposed timeline toward the final demonstration

These relative milestones are internal planning targets, not course deadlines. Adjust them to the official demonstration date.

| Window after D2 | Milestone | Evidence |
|---|---|---|
| Days 1-3 | Source/feature timing and evaluation review | Agreed inputs and evaluation protocol |
| Days 4-7 | Focused context, calibration and stability checks | Comparison tables and documented limitations |
| Days 8-10 | Clean rerun and map/instruction review | Environment record, output checks and working links |
| Before final demonstration | Freeze the analysis, finalize narrative and rehearse | Final figures, report and presentation |

Notebook 08 Thunder Warning remains future work; any feasibility exploration is secondary to completing the current project and has no committed implementation deadline.

## 6. Team Contribution and Collaboration

Peter completed source preparation, validation and integrated tables (00/03/04). Yash created the accident/rate notebooks (01/02), annual model (06), mapping prototype (07), and integrated shared files in GitHub. The supplied notebook 05 for Eric's workstream contains initial serious/lost-time model comparisons, threshold diagnostics, calibration checks and climate ablations with saved validation results; it remains marked as a draft for review and final scoring is disabled. It discloses ChatGPT assistance, so this report does not imply independent authorship or completed team review beyond the evidence supplied.

Haeon revised the checkpoint report and README, aligned their execution instructions, updated contributions and dependencies, and connected the results to the remaining engineering questions. Her next tasks are to maintain the evidence and limitations comparison, check the integrated document links and reproduction instructions, and prepare the demonstration and final-report narrative. Notebook 08 ownership remains to be agreed. These future responsibilities are separate from the documentation already prepared.

The team shares prepared tables rather than duplicating cleaning rules. Haeon will upload the revised D2 documentation and submit the repository link; Yash continues to support implementation and integration. Continue the D1 communication plan of WhatsApp updates and weekly Monday check-ins, recording reviews and completion evidence in the WBS. Detailed completed and remaining contributions appear in `individual-contributions.md`.

## 7. Risks and Current Challenges

| Challenge | Evidence or consequence | Next response |
|---|---|---|
| Weak serious-injury identification | Selected core validation model catches 20/369 cases with 367 false alarms | Eric: test verified context, screening sensitivity and threshold trade-offs; report failure honestly if gains remain small |
| Probability calibration and validation reuse | Weighted scores can be poorly calibrated; model/threshold choices share validation rows | Eric: assess calibration and freeze experiment before reserved scoring |
| Limited added feature value | Enforcement adds little; climate benefit largely overlaps state information | Eric/Yash: use controlled comparisons and uncertainty; retain simpler models where appropriate |
| Future-exposure selection and retrospective attributes | Results may not generalize to small/closing mines or historically available inputs | Peter/Yash: review temporal availability, cohort attrition and threshold sensitivity |
| Annual-model test-period reuse | Current comparison is not a wholly untouched holdout | Yash/Eric: document development use and revise final evaluation protocol |
| Source/dependency drift and integration | Current full pipeline has not been independently rerun for this revision | Peter/Yash: retain source snapshots and environment; Haeon reviews instructions and output links |
| Thunder-warning feasibility | Notebook 08 is future work; event-level weather data and scope have not been established | Assess data suitability and scope before implementation; do not infer warning capability from monthly climate averages |
| Interpretation and time constraints | Prototype forecasts can look definitive; optional extensions can displace validation | Haeon/Yash: label development status and units; prioritize validation, synthesis and demonstration |

## Supporting Evidence and References

- Team notebooks 00, 01, 02, 03, 04, 05, 06 and 07, supplied with the October 27 revision. Peter authored 00/03/04; Yash authored 01/02/06/07. Notebook 05 is assigned to Eric and discloses ChatGPT-assisted preparation for review. Figure copies retain the supplied image contents.
- MSHA Open Government Data: Accidents, Mines, Quarterly Employment, Inspections, Violations and their definition files. Source portal: https://www.msha.gov/data-and-reports (as identified by the supplied notebooks).
- U.S. Census Bureau, 2024 cartographic boundary files: `cb_2024_us_state_20m` and `cb_2024_us_county_20m`, downloaded by notebook 07 from https://www2.census.gov/geo/tiger/GENZ2024/shp/ .
- NOAA NCEI nClimDiv statewide monthly data, as used in notebook 05: https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/ . The saved experiment uses release 20261006 to compute 1961-1990 regional averages.
- Course-provided D2 requirements and README template; accompanying `individual-contributions.md` and `updated-wbs.md`.

This revision reports the supplied notebook evidence. Earlier standalone D2 audit/baseline artifacts are not included in this replacement folder. They used a different validation setup and are not required by the current documented workflow or model comparison. The underlying project notebooks, source code and data remain elsewhere in the repository.
