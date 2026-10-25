# Mine Safety and Injury Risk Analytics

**A Data-Driven Analysis of Accident Severity, Operational Factors, and Safety Performance in U.S. Mines**

## Deliverable 2: Project Development Checkpoint

**CME538 | Team 07 - MineBig | October 25, 2026**  
**Members:** Peter Haroon, Yash Borad, Eric Kim, Haeon Shin

## 1.0 Project Progress Summary

Since Deliverable 1, the project has moved from planning to an implemented exploratory workflow using MSHA accident, mine and employment data. Two existing notebooks document incident cleaning and exposure-adjusted analysis. The current checkpoint adds an independently runnable audit of the supplied processed tables, consistent full-year figures, and a time-ordered comparison of simple next-year prediction baselines. The four research questions remain unchanged: injury trends, severity among reported injuries, exposure-adjusted differences between mining contexts, and prediction of the following year's mine injury rate.

| Component | Current status | Evidence |
|---|---|---|
| Injury preparation and severity flags | Implemented; processed output checked | Notebook 01; 228,723 injury rows |
| Employment aggregation and injury linkage | Implemented; processed output checked | Notebook 02; 382,330 mine-years |
| Trend, severity and exposure analysis | Implemented | D2 figures and summary tables |
| Snapshot reproducibility and validation | Executed successfully | 23 checks; audit and run logs |
| Next-year baseline comparison | Implemented; validation years scored | 11,532 validation pairs |
| Inspections and violations | Not yet integrated into the supplied workflow | Assigned next-stage task |
| Severity models and learned rate models | Not yet completed | Updated project plan |

## 2.0 Dataset Acquisition and Preparation

The D1 proposal already specifies annual prediction using year t to predict year t+1. No change from quarterly to annual prediction is required. The main implementation adjustments are a provisional minimum annual exposure of 20,000 hours for the mine-rate analysis, an explicit time split for baseline validation, and a consistent 2000-2025 reporting window for the D2 results. The processed injury file retains partial 2026 records, but the new D2 figures exclude them. Compared with the original five-source plan, three sources have been used; inspection and violation integration remains outstanding. Narrative analysis remains an optional extension.

The original notebooks and input tables are preserved. New work is isolated in `scripts/d2_checkpoint.py`, `notebooks/03_d2_checkpoint.ipynb`, and this deliverable folder. The new notebook number identifies a D2 audit, not completed enforcement integration.

### 2.1 Sources, scope and size

The existing notebooks identify MSHA Open Government Data as the source and describe downloading ZIP archives and extracting pipe-delimited text files into `data/raw/`. They use Latin-1 decoding, preserve identifiers as text, and standardize missing-value markers. The raw data and original `src/msha.py` were not included in the supplied checkpoint files, so the raw-ingestion stage was inspected through saved notebook code and outputs rather than rerun. All D2 numerical results below were recomputed from the supplied compressed CSV tables unless explicitly identified as original-notebook evidence.

| Dataset or artifact | Size and period | Role and verification |
|---|---|---|
| Accidents.txt | 275,067 rows; 57 fields | Raw dimensions recorded in notebook 01 |
| Mines.txt | Mine attributes; raw row count not recorded here | Adds commodity, current type and state |
| MinesProdQuarterly.txt | 2,761,531 rows in saved output | Operator hours and average employees; 2000-2026 |
| injuries_clean.csv.gz | 228,723 rows; 28 fields; 13,115 mines | Re-read and audited; 2000-2026 |
| mine_year_exposure.csv.gz | 382,330 rows; 16 fields; 35,716 mines | Re-read and audited; 2000-2025 |

The exposure table includes mines without reported injuries, explaining why it covers more mines than the injury table. The injury table contains 225,278 records for 2000-2025 and 3,445 partial-2026 records. The original employment notebook reports only Q1-Q2 for 2026. The exact raw download date is not recorded in the supplied files; the input hashes in `run-metadata.json` identify the processed snapshot used for D2.

### 2.2 Cleaning and feature definitions

Eligible injuries have `DEGREE_INJURY_CD` 01-06. Notebook 01 excludes accident-only records, occupational illnesses, natural-cause injuries, nonemployee injuries, first-aid/other cases and missing severity codes: 46,344 records in total. The primary target `serious` identifies fatality or permanent disability (01-02); the secondary target `lost_time` identifies codes 01-04. The audit recalculates both flags from the original codes and confirms exact agreement. Serious outcomes account for 3,698 of all 228,723 retained records (1.62%); the full-year analysis contains 3,635 serious outcomes among 225,278 injuries (1.61%).

A nonmissing `CONTRACTOR_ID` defines the contractor flag under the existing pipeline. Contractors remain in descriptive severity comparisons, but are excluded from operator injury-rate numerators because matching contractor hours are unavailable. Office workers (subunit 99) are excluded from both injury and hours coverage for the rate analysis. The original injury-level severity summaries include office records; their scope is deliberately broader than the rate population.

Notebook 01 replaces experience values above 60 years with missing values rather than dropping injury records. This is a documented screening assumption, not proof those values are erroneous. Missing experience and equipment values remain missing in the processed table; no model imputation has yet been fitted. Equipment is missing in 117,193 retained records (51.24%), compared with approximately 55.2% in the original unfiltered accident file. Missing underground fields may mean not applicable, whereas missing equipment cannot automatically mean no equipment involvement.

The original pipeline sums hours across subunits and quarters. It sums employees within each mine-quarter, then averages those quarterly totals over reported quarters. Therefore `avg_employees` is an average over available quarters, not necessarily a complete four-quarter annual average. There are 64,116 mine-years with fewer than four reported quarters. Zero hours, missing reporting and inactivity must not be treated as interchangeable explanations.

### 2.3 Integration and quality checks

Injuries join to Mines by `MINE_ID` with many-to-one validation. Operator injuries are aggregated by mine and calendar year before a one-to-one join onto the exposure table. Starting from exposure retains 292,229 positive-hour mine-years with zero reported eligible operator injuries; these are informative zero counts, not proof of an absence of all safety hazards.

The new audit confirms unique injury identifiers, unique mine-year keys, valid dates, preserved seven-digit mine IDs, valid severity flags, nonnegative exposure, and exact agreement between recalculated and stored injury counts. For 197,623 eligible nonoffice operator injuries in 2000-2025, 197,617 link to positive exposure (99.996964%). Four have no exposure-table key and two link to zero-hour mine-years. The six exceptions are listed in `tables/unmatched_operator_injuries.csv`.

There are 28,740 zero-hour mine-years; their rates remain undefined. The D2 rate calculations use positive-exposure mine-years only. This removes two zero-hour injuries that were included in the original notebook's pooled totals; both occurred in 2004. No input data are overwritten. Seventeen mine-years have missing commodity labels, all with zero hours, so they do not affect the positive-exposure commodity comparisons. The exposure table retains 26,271 contractor injury counts out of 26,380 eligible period/subunit records; 109 do not join to an exposure-table key. Contractor counts in this table must not be presented as a complete contractor census.

## 3.0 Initial Analysis and Preliminary Results

### 3.1 Reported injuries and exposure-adjusted trends

Group injury rates are calculated as total eligible operator injuries divided by matching total operator hours, multiplied by 200,000. We do not average individual mine rates to obtain national or commodity rates. Counts and rates are shown separately because they answer different questions and have different units.

![Figure 1: Operator injury counts and rates, 2000-2025.](figures/d2_counts_and_rates.png)

**Figure 1.** Positive-exposure, nonoffice operator mine-years only. Source: `tables/annual_sector_rates.csv`; reproduced by the D2 script.

The overall rate declined from 5.95 in 2000 to 2.09 in 2025, approximately 65%. Operator injury counts declined from 14,261 to 4,162, approximately 71%, while hours declined from 479.7 million to 398.4 million, approximately 17%. Thus the count decline cannot be explained by reduced reported hours alone. Coal's rate declined from 7.52 to 3.09; metal/non-metal declined from 5.22 to 1.79. Coal's 2025 rate was approximately 1.73 times the metal/non-metal rate.

These are changes in reported injury rates, not causal estimates of safety interventions. Reporting practices, mine composition and operating conditions can also change. The series continues to decline after 2018, so D2 does not claim that improvement has completely stalled or that available safety improvements have been exhausted.

### 3.2 Commodity and work context

Pooling five-year periods increases exposure within each comparison. Commodity labels come from the current Mines snapshot and may not describe historical conditions perfectly.

| Current commodity | Rate, 2000-2004 | Rate, 2021-2025 |
|---|---:|---:|
| Coal | 6.40 | 3.13 |
| Stone | 5.25 | 2.03 |
| Nonmetal | 4.14 | 1.97 |
| Metal | 4.29 | 1.95 |
| Sand and gravel | 3.81 | 1.60 |

Rates are operator injuries per 200,000 hours. Coal has the highest pooled rate among these commodity groups. This does not establish commodity as an independent cause: work location, mine size and other characteristics differ between groups. Exact values and denominators are provided in `tables/commodity_rates.csv`.

For underground metal operations in 2021-2025, the processed tables support 641 operator injuries, including 28 serious injuries, over 62,625,582 underground hours. This yields 2.05 injuries per 200,000 hours and 4.47 serious injuries per 10 million hours. Underground hours were reconstructed from `hours * ug_share`, while injuries were selected using subunit 01. This reproduces the underground-metal result without raw quarterly data. Comparisons involving every other subunit remain available in the original notebook, but cannot all be rerun from the annual exposure table alone. The small serious-event count warrants uncertainty analysis before strong group rankings or transfer to Canadian mines.

### 3.3 Severity among reported injuries

![Figure 2: Lost-time and serious-injury shares by accident classification.](figures/d2_severity.png)

**Figure 2.** Eligible injuries from 2000-2025, including operator and contractor employees. Only named classifications with at least 2,000 records are plotted. All categories, including missing classification, remain in the accompanying table.

Among the displayed common classifications, face/rib/pillar/highwall falls have a serious share of 4.24%, powered haulage 3.80%, and machinery 3.10%. Slips or falls account for 45,598 injuries and a 60.36% lost-time share, but only a 0.39% serious share. The different rankings support retaining both severity targets. These are not the highest shares across every classification: rarer groups excluded from the figure can have much higher proportions, and remain visible in `tables/severity_by_classification.csv`.

For 2000-2025, contractor injuries have a serious share of 2.34%, compared with 1.52% for operator employees. This describes severity conditional on a reported eligible injury. Without contractor-hours data, it does not show that contractors have a higher injury frequency. Experience associations likewise cannot be interpreted as the causal effect of experience; age and task assignment may confound them and have not been established as explanations by this checkpoint.

### 3.4 Small-exposure instability

![Figure 3: Mine-level injury rates versus hours in 2024.](figures/d2_small_mines.png)

**Figure 3.** Rates are highly variable at low exposure. The chart displays mine-years with at least 100 hours; values above 60 are drawn at 60 and identified in the chart title. Analysis tables retain uncapped values.

Of positive-hour mine-years, 73.33% have fewer than 20,000 hours, but they account for only 12.58% of total hours. A single injury at a mine reporting 2,000 hours produces a rate of 100 per 200,000 hours. This mathematical sensitivity motivates a provisional 20,000-hour threshold for next-year rate comparisons. It retains 94,288 mine-years covering 87.42% of hours. It also limits generalizability: small operations must be evaluated separately rather than assumed to behave like larger mines. The final analysis will compare 10,000-, 20,000- and 50,000-hour thresholds.

### 3.5 Next-year baselines: exploratory and chronological evidence

Exact joins between year t and t+1 produce 80,045 pairs with at least 20,000 hours in both years. The original pooled comparison is reproduced: correlation 0.423 and persistence-baseline MAE 3.238. This is an exploratory summary across the whole period, not an out-of-time test. The original comparator is an unweighted mean of selected mine-year rates, so it is not a national exposure-weighted rate.

D2 adds a chronological evaluation. Constants are estimated only from training target years. Forecasts use the previous year's observed rate or a fixed training-only constant; no learned regression model is claimed.

| Split | Target years | Mine-year pairs | Use |
|---|---|---:|---|
| Training | 2001-2017 | 56,423 | Estimate constant baselines |
| Validation | 2018-2021 | 11,532 | Compare baseline errors |
| Reserved test | 2022-2025 | 12,090 | Not scored by the new baseline evaluation |

| Baseline | Validation MAE | Validation RMSE |
|---|---:|---:|
| Previous-year rate | 2.420 | 4.313 |
| Training mine-rate mean | 3.356 | 3.940 |
| Training mine-rate median | 2.523 | 3.649 |
| Training pooled rate | 3.419 | 3.989 |

Errors are in injuries per 200,000 hours. MAE averages absolute errors; RMSE penalizes large errors more heavily. The previous-year baseline has the lowest MAE among these four methods, but the training median has the lowest RMSE. Persistence therefore has useful average-error performance while still producing large misses. Improvement by a learned model remains to be demonstrated, not assumed.

![Figure 4: Time-ordered validation MAE for four baselines.](figures/d2_temporal_baselines.png)

**Figure 4.** All methods use the same validation pairs. See `tables/temporal_baselines.csv` and `tables/temporal_splits.csv` for exact scores and split counts.

Eligibility uses observed hours in both years, so this is a retrospective evaluation restricted to mines that remain above the threshold; next-year hours are not predictors, but the population cannot be fully identified at the original forecast cutoff. The final work will distinguish this restriction from deployable forecasting eligibility. Test-period records have already appeared in descriptive EDA and the original pooled baseline, so the reserved period is not wholly unseen data; it is reserved from additional model selection and scoring. Within the year boundary, actual reporting delays and later revisions also remain to be assessed.

## 4.0 Documentation and Reproducibility

The updated root README describes the research questions, available artifacts, dependencies, execution steps, expected outputs and current limitations. `data-dictionary.md` defines all 44 columns across the two processed tables. The original notebooks retain their code, outputs and author metadata. The new notebook provides an accessible entry point to the independently runnable D2 script.

From the repository root, run:

```bash
python -m pip install -r requirements-d2.txt
python scripts/d2_checkpoint.py
```

The tested path needs only the two processed CSV files plus pandas, NumPy and Matplotlib. It does not need credentials, raw downloads, `src/msha.py`, or scikit-learn. It regenerates five figures, ten CSV tables, an audit summary, a 23-check validation log and a run-metadata file. A failed integrity check raises an error. Input SHA-256 hashes and actual package versions are recorded in `run-metadata.json`.

The raw-source path remains notebooks 01 then 02 using the original repository's helper and the three raw MSHA files. That path was not rerun because those inputs were not supplied. A live download may differ from the saved snapshot, so agreement with historical counts should not be assumed. The all-subunit location figure is retained as an original artifact, with this reproduction boundary explicitly documented. A second team member's independent rerun remains an assigned review task; it is not reported as completed.

## 5.0 Updated Project Plan

The original scope remains feasible if the core analyses take priority over optional narrative clustering, additional model families or an application interface. The table below is an updated internal work plan. Later course milestones are carried forward from D1 and should be checked against the course schedule.

| Internal target | Remaining task and completion criterion | Owner | Reviewer |
|---|---|---|---|
| Oct 26-28 | Validate raw helper, snapshot provenance, missing-hour handling and linkage exceptions; record decisions | Peter | Yash |
| Oct 26-29 | Independently rerun the documented workflow and update documentation for the next stage | Haeon | Yash |
| Oct 29-Nov 1 | Aggregate inspections/violations by mine-year using valid cutoff dates; document coverage | Peter | Yash |
| Oct 29-Nov 3 | Fit logistic-regression severity baseline; training-only imputation; report PR metrics and confusion matrix | Eric | Peter |
| Nov 1-4 | Fit interpretable annual-rate model; compare with fixed baselines and test exposure-threshold sensitivity | Yash | Eric |
| Nov 4-6 | Assemble a reproducible progress demonstration and explain preliminary findings and limitations | Haeon and Yash | All members |
| Nov 7-Week 12 | Freeze modelling choices, evaluate reserved periods, compare enforcement features and error subgroups | Eric and Yash | Peter |
| Week 12-Dec 6 | Complete final report, presentation and clean-environment reproduction | All members; Haeon coordinates documentation | Cross-review |

The dependency order is data audit, enforcement aggregation, feature construction, model development, evaluation, and final reporting. Severity modelling can start from the existing injury table while enforcement integration proceeds. Next-year modelling initially uses the existing mine-year features; enforcement features are added only after their timing and joins pass review. If time is insufficient, narrative analysis and complex models are reduced first. Any change to a core research question will be discussed with the mentor.

For severity modelling, Eric will distinguish retrospective incident-description predictors from features available before an incident. `DEGREE_INJURY_CD`, `serious` and `lost_time` must not be used as predictors of each other. Injury outcomes, narratives and accident descriptions cannot automatically be treated as preventive inputs. Chronological validation, class weighting and threshold selection will use training/validation data only; serious-class precision, recall, F1 and precision-recall performance will be emphasized rather than accuracy alone.

## 6.0 Team Contribution and Collaboration

Peter prepared and shared the data used for the current checkpoint. Yash created the Jupyter notebooks documenting data processing, exploratory analysis and exposure-adjusted injury rates, and uploaded the required project files to GitHub. Haeon's contribution in preparing this D2 package is the progress report, README, data dictionary, reproducibility documentation, updated WBS, contribution record and consolidation of the audit outputs. Eric is assigned the remaining severity modelling and evaluation work. These responsibilities are recorded separately in `individual-contributions.md`.

The original notebook headers identify Yash as author, consistent with the team-confirmed notebook authorship. Those headers remain unchanged. Peter's data preparation and sharing supported Yash's notebook implementation. Shared processed tables provide the interface between data preparation, analysis and documentation. The D1 communication plan uses WhatsApp and a weekly Monday meeting; the updated workflow retains those channels, task owners and named reviewers. No unverified meeting attendance or completed peer review is asserted.

## 7.0 Risks, Current Challenges and Mitigation

| Current challenge | Consequence | Next action |
|---|---|---|
| Raw-source provenance and helper not supplied for this rerun | Snapshot checks cannot prove every raw cleaning step | Peter verifies helper and archives input dates/hashes; rerun raw workflow |
| Four missing exposure keys and two zero-hour injury records | Unaligned denominators can bias rates | Keep exception log; investigate; exclude from D2 positive-exposure rates |
| Missing hours in original raw employment output | Ordinary sum can conceal missing subunit exposure | Audit affected raw rows; use explicit missing-exposure flags before modelling |
| Incomplete quarter coverage and changing current attributes | Annual features may not reflect complete historical conditions | Flag quarter coverage; assess historical validity; compare restricted subsets |
| Rare serious injuries and missing equipment | Accuracy can be misleading; complete-case deletion can bias results | Training-only imputation, missingness indicators and imbalance-aware metrics |
| Small-exposure rates and next-year eligibility restriction | Unstable targets and limited coverage | Threshold sensitivity; separate small mines; define realistic forecast population |
| Timing leakage and enforcement selection effects | Inflated predictive performance or unjustified causal claims | Audit event dates and predictor availability; compare with/without enforcement; avoid causal interpretation |
| Reporting differences and later revisions | Apparent safety differences may reflect reporting | Use careful language and recent-year sensitivity analyses |
| Two modelling tasks and limited time | Core validation may be delayed | Prioritize interpretable baselines, documented evaluation and cross-review |

The checkpoint establishes a working descriptive pipeline and measured baseline performance. The remaining work is to validate source-level details, integrate enforcement history, develop the two modelling components and test whether they add useful information beyond the documented baselines.

## Supporting Evidence and References

- [MSHA Data and Reports](https://www.msha.gov/data-and-reports): source portal identified in the proposal and original notebooks. This checkpoint uses the saved processed snapshot.
- [Original injury notebook](../../notebooks/01_accidents_eda.ipynb) and [employment/rates notebook](../../notebooks/02_employment_and_rates.ipynb): original implementation and recorded raw-source outputs.
- [D2 verification script](../../scripts/d2_checkpoint.py) and [checkpoint notebook](../../notebooks/03_d2_checkpoint.ipynb): reproduce the reported D2 tables and figures from processed inputs.
- [Audit summary](audit-summary.json), [validation checks](validation-checks.json), and [run metadata](run-metadata.json): numerical verification, package versions and input hashes.
- [Individual contributions](individual-contributions.md), [updated WBS](updated-wbs.md), and [data dictionary](data-dictionary.md): supporting project documentation.
