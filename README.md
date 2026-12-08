![Course](https://img.shields.io/badge/Course-CME538-blue)

# From Accident Records to Risk Forecasts: A Data-Driven Analysis of Accident Severity, Operational Factors, and Safety Performance for Predicting Injury Risk in U.S. Mines


MineBig combines U.S. MSHA injury, employment and enforcement data to describe mining safety patterns and estimate next-year operator injury rates.

**CME538 | Team 07 - MineBig | Final Project (Git tags `D3` and `Final`) | Updated December 8, 2026**

**Project status:** complete. **Start with [`notebooks/main_project_story.ipynb`](notebooks/main_project_story.ipynb)**, which tells the whole project in one notebook from the saved outputs; the stage notebooks are the detailed appendix. One command, `python run_pipeline.py`, runs every notebook in order from the raw MSHA files (about 20-30 minutes); a clean end-to-end run is recorded under [Reproducibility check](#reproducibility-check). The final report and presentation are in [`deliverables/final-report/`](deliverables/final-report/).

## Final Submission

- [Final Project Report (PDF)](deliverables/final-report/final-report.pdf)
- [Final Presentation (PDF)](deliverables/final-report/Presentation.pdf)
- [Supporting Files](deliverables/final-report/supporting-files/)
- [Interactive Risk Stories](deliverables/final-report/supporting-files/interactive/MineBig_Risk_Stories.html)

The official submission version is identified by the Git tag `D3` (the same commit is also tagged `Final`).

## Overview

Mining injury counts depend on both hazards and the amount of work performed. We link reported injuries to operator hours, distinguish injury frequency from severity, and examine whether historical injuries and enforcement information help estimate a mine's next-year injury rate. The aim is to support engineering interpretation and prioritization, while making the limits of retrospective observational data explicit.

## Research Question

1. How have injury rates changed since 2000, and in which combinations of commodity and work location are they most frequent and most severe?
2. Can each mine's injury rate in the following year be predicted more accurately than from its own history, and converted into an inspection priority list?
3. Can the severity of an injury (serious or lost-time) be anticipated from the information available when it is reported?
4. Are citations for specific standards warning signs of future injury once mine size and injury history are taken into account?

## Dataset(s)

| Dataset | Source and scope | Purpose |
|---|---|---|
| Accidents | MSHA: 275,067 source rows, 2000-partial 2026 | Injury circumstances, severity and experience |
| Mines | MSHA: 92,028 current mine records | Attributes, keys and location |
| Quarterly Employment | MSHA: 2,761,531 rows, including partial 2026 | Operator hours and employee exposure |
| Inspections | MSHA, 1,160,531 raw rows | Inspection effort and timing |
| Violations | MSHA, 3,103,397 raw rows | S&S, negligence and enforcement history |
| Regional climate experiment | NOAA NCEI nClimDiv: computed 1961-1990 state-month averages, saved release 20261006 | Exploratory severity-feature comparison, not accident-day weather |
| State/county boundaries | U.S. Census Bureau, 2024, 1:20M | Geographic display and coordinate validation |

**Where to download the MSHA files:** the MSHA Open Government Data page, <https://arlweb.msha.gov/OpenGovernmentData/OGIMSHA.asp>. Download the zip files for the *Accident Injuries*, *Mines*, *Quarterly Employment/Production (Operator)*, *Inspections* and *Violations* data sets; each zip contains the data `.txt` file and its definition file. **Snapshot used for the reported results: October 8, 2026.** MSHA updates these files weekly, so a newer download gives slightly different totals; compare row counts with the table above.

Raw MSHA files are placed in `data/raw/` and are not committed. Annual analyses use 2000-2025, while the cleaned incident table retains partial 2026 and requires explicit filtering for full-year comparisons. Sources and citation links appear under References. No new license for the source datasets is asserted here, consult their providers' use terms.

## Results

| Question | Main finding | Type of finding |
|---|---|---|
| RQ1 | The integrated operator injury rate fell from 5.95 per 200,000 hours in 2000 to 2.09 in 2025, but 1.3-2.0% of reported injuries are serious every year, with no downward trend. | Descriptive |
| RQ2 | On the reserved test years 2022-2025 (scored once), a random forest ranks lost-time injuries well (average precision 0.735, 95% interval 0.68-0.79, vs 0.497 for no skill; 88% of the top 10% were lost-time) and a logistic regression ranks serious injuries only weakly (0.064, interval 0.05-0.09, vs 0.017; 9% precision at a 1.8% review budget). Settings were chosen by a rolling check on 2012-2017. | Predictive (moderate / weak) |
| RQ3 | Underground mines have about twice the rate of surface mines (3.50 vs 1.75, 2021-2025); coal is the highest commodity (3.13); IL, KY, WV and PA have the highest state rates. | Association |
| RQ4 | Gradient boosting (injury history incl. a 10-year injury ratio + enforcement history), **tuned and chosen on the validation years**, has 72% lower test deviance than "same as last year" (1.977 vs 6.997; 95% interval of the gain 71-73%) and is reliably better than the credibility blend (2.035). It passes all nine acceptance criteria and is first in every walk-forward year 2017-2024. | Predictive |
| RQ4 | Can it be trusted? Five data splits scored on the same rows agree (D² 32.1-33.2%), each held-out state is predicted better than its own average (26 of 26), a dress rehearsal predicting 2025 gives D² 33.1% with the right total, and 7 of 7 leakage checks pass (notebook 06 Part B). | Predictive / method |
| RQ4 | Enforcement history adds only 0.3% (gradient boosting, not reliably above zero) to 0.5% (Poisson regression); no individual cited standard or hazard family is a specific warning sign once total violations are known (notebook 08). | Predictive, not causal / association |

The final model forecasts 2026 injury rates for 3,335 mines and flags the top 10% as *High*. Applied to 2021-2024, the same rule gave High mines 2.5 times the overall injury rate the next year (33% of injuries with 13% of hours); a dress rehearsal that predicted 2025 with the exact 2026 recipe gave the same result. Each mine's forecast rate is uncertain by about ±19%, and a typical High mine still has about a 1 in 3 chance of no injuries, so the bands are a screening list, not a verdict on any one mine.

![Next-year model: chosen on validation, scored once on test](figures/main_rq4_selection.png)

**Evaluation design (notebook 06).** Feature years 2002-2016 train the models (49,042 mine-years), 2017-2020 are used for every choice including the final model (11,532), and 2021-2024 (outcomes 2022-2025) are scored once after the choice is fixed (12,090). An earlier version chose the forecast model by test-period results; since the D2 feedback the choice is made on validation years only. The acceptance criteria were written after earlier test results had been seen, so they are a documented check, not a blind pre-registration.

## Methodology

1. Validate five MSHA source files and standardize identifiers/missing values; fingerprint the raw snapshot.
2. Define eligible injuries, serious/lost-time flags and operator/contractor status.
3. Aggregate matching operator injuries and hours, excluding office subunit 99.
4. Deduplicate enforcement records and join exact-year history to the exposure table.
5. Compare annual-rate baselines, a credibility blend, Poisson regression and gradient boosting using chronological splits; tune settings (36-point grid), engineer and select features, and choose the final model on validation years; score the test years once.
6. Check uncertainty (mine-resampling intervals), stability by mine group and year, the data assumptions, over/underfitting and acceptance criteria.
7. Test whether the forecast can be trusted: random, mine-grouped and state-held-out splits on the same rows, a 2025 dress rehearsal with a random holdout, a leakage audit, and per-mine uncertainty (refits, seeds, honest injury ranges).
8. Model incident-level severity (serious, lost time) with a rolling tuning check, one final test on 2022-2025, robustness and leakage checks (notebook 05).
9. Test standard-specific and hazard-family warning signs with adjusted logistic regressions (notebook 08).

Binary next-year flags in notebook 04 are secondary/exploratory targets and are not the target fitted by notebook 06.

## Repository Structure

| Location | Contents |
|---|---|
| `notebooks/main_project_story.ipynb` | **Start here:** the whole project story, from the pipeline's outputs |
| `notebooks/` | Stage notebooks 00-04 and 06-08 (detailed appendix) |
| `Notebook05_Submission/` | Notebook 05 (injury severity) as a self-contained package: notebook, its hash-checked data snapshot, results, figures, archive of earlier experiments |
| `src/msha.py` | Shared loading, cleaning, validation, data-quality logging and plotting helpers |
| `src/config.py` | Shared settings: time split, thresholds, tuning grid, acceptance criteria |
| `src/forecast.py`, `src/robustness.py`, `src/maps.py` | Code for notebooks 06 (Parts A and B) and 07 |
| `run_pipeline.py`, `PIPELINE.md` | One command to run every notebook, and its documentation |
| `CHANGES.md` | What changed for the final submission (TA feedback, tuning, robustness checks) |
| `reports/` | Run record (`pipeline_run.md`) and raw-data fingerprints (`raw_data_manifest.csv`) |
| `data/raw/` | Locally supplied MSHA files and definitions (not committed) |
| `data/processed/` | Cleaned/model tables, quality logs, model checks (`*_06.csv`) and predictions |
| `data/external/` | Census boundary archives downloaded and cached by notebook 07 (not committed) |
| `models/` | Final next-year model (`next_year_gbm.joblib`) |
| `figures/` | Notebook-generated PNG figures and interactive HTML map |
| `risk_stories/` | Code and data for the Risk Stories page: `prep_from_nb06.py` rebuilds its data from notebook 06, `build_offline.py` writes the page to `deliverables/final-report/supporting-files/interactive/MineBig_Risk_Stories.html` (see its README) |
| `deliverables/deliverable-1/` | Proposal materials |
| `deliverables/deliverable-2/` | Progress report, contribution record, WBS and selected figure copies |
| `deliverables/deliverable-3/` | Deliverable 3 presentation materials |
| `deliverables/final-report/` | Final project report, presentation, and supporting materials, including the interactive Risk Stories page (`supporting-files/interactive/MineBig_Risk_Stories.html`: every 2025 injury, the 2024 → 2025 dress rehearsal with "How sure are we?", and the 2026 risk map with 90% ranges) |

## Quick Start

- Open [the main notebook](notebooks/main_project_story.ipynb) for the full story and every key result.
- Inspect [notebook 06](notebooks/06_next_year_risk_model.ipynb) for the final model: tuning, feature engineering, selection on validation years, the single test, stability, over/underfitting, the 2026 bands, and Part B (can the forecast be trusted?).
- Inspect [notebook 05](Notebook05_Submission/05_injury_severity_submission.ipynb) for the severity models and [notebook 08](notebooks/08_warning_sign_standards.ipynb) for the warning-sign analysis.
- Download [the Risk Stories page](deliverables/final-report/supporting-files/interactive/MineBig_Risk_Stories.html) and double-click it for the interactive data story (works offline).
- Download [the interactive map](figures/mine_injury_map.html) and open it locally with internet access. Use the layer controls to distinguish historical rates and 2026 forecast bands.
- Review [individual contributions](deliverables/deliverable-2/individual-contributions.md) and the [updated WBS](deliverables/deliverable-2/updated-wbs.md).

## How to run

### Prerequisites and installation

Use a local Python environment (clean end-to-end runs recorded with Python 3.13 on Linux and Python 3.15 on Windows 11, pandas 3.0, NumPy 2.5 and scikit-learn 1.9; team machines use Python 3.11 with pandas 2.2). The raw Violations file is approximately 1.4 GB, so allow sufficient memory and disk space. The map needs internet access for the first Census boundary download and for external JavaScript/CSS and map tiles when viewed.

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

Then install everything with one command:

```bash
python -m pip install -r requirements.txt
```

`requirements.txt` lists every package the notebooks and pipeline import. In VS Code or JupyterLab, select the `.venv` environment as the kernel.

### Data setup

Download the five MSHA source datasets (link under [Dataset(s)](#datasets)) and place the following files directly in `data/raw/` (not inside an extra extracted folder):

- `Accidents.txt`
- `Mines.txt`
- `MinesProdQuarterly.txt`
- `Inspections.txt`
- `Violations.txt`, or `Violations.zip` for automatic extraction by the current helper

Also retain their matching `Accidents_Definition_File.txt`, `Mines_Definition_File.txt`, `MinesProdQuarterly_Definition_File.txt`, `Inspections_Definition_File.txt` and `Violations_Definition_File.txt` for notebook 00's schema/code checks. Missing definition files cause those comparisons to be skipped, so include them for a complete validation run. A newer MSHA download may produce different totals, record its download date and retain the snapshot used for the report.

### Run the whole project with one command

From the repository root:

```bash
python run_pipeline.py              # every notebook, in order (about 20-30 minutes)
python run_pipeline.py --list       # show the steps
python run_pipeline.py --from 06    # start at step 06 (earlier outputs must already exist)
python run_pipeline.py --only main  # just the main notebook (needs the other notebooks' outputs)
```

The runner checks and fingerprints the raw files, runs each notebook as if you pressed **Restart Kernel and Run All**
(outputs are saved in the notebook), stops at the first failure, checks that each notebook wrote its files, combines the
data-quality logs into `data/processed/data_quality_log_all.csv`, and writes `reports/pipeline_run.md`. Details:
[`PIPELINE.md`](PIPELINE.md).

| Order | Notebook | Purpose and main outputs |
|---|---|---|
| 00 | `00_data_investigation.ipynb` | Validate all five raw sources, write `data_quality_log_00.csv`, `missing_profile_00.csv`, `key_duplicates_00.csv` and `00_*.png`. |
| 01 | `01_accidents_eda.ipynb` | Clean eligible injuries, create severity/contractor flags, write `injuries_clean.csv.gz` and injury EDA figures. |
| 02 | `02_employment_and_rates.ipynb` | Aggregate operator exposure and injury rates, write `mine_year_exposure.csv.gz` and `rates_*.png`. |
| 03 | `03_inspections_and_violations.ipynb` | Deduplicate and aggregate enforcement, write `inspections_mine_year.csv.gz`, `violations_mine_year.csv.gz` and `03_*.png`. |
| 04 | `04_mine_year_table_and_target.ipynb` | Join exposure, enforcement, history and targets, write `mine_year_table.csv.gz`, `injuries_model.csv.gz`, `merge_attrition_04.csv` and `04_*.png`. |
| 08 | `08_warning_sign_standards.ipynb` | Standard-specific and hazard-family warning-sign tests, write `warning_sign_standards.csv`, `hazard_family_results.csv`, `hazard_family_features.csv.gz` and `08_*.png`. Runs before 06, which tests its features. |
| 05 | `Notebook05_Submission/05_injury_severity_submission.ipynb` | Severity models: rolling tuning check, final test 2022-2025 (from the frozen predictions), robustness and leakage checks; writes under `Notebook05_Submission/reports/` and `figures/`. Runs from its own folder with its own hash-checked data snapshot. |
| 06 | `06_next_year_risk_model.ipynb` | Tune, engineer features, choose the final model on validation years, test it once, run the stability, assumption and acceptance checks and Part B; write `predictions_test.csv`, `predictions_2026.csv`, `forecast_intervals_2026.csv`, `*_06.csv`, `models/next_year_gbm.joblib` and `06_*.png`. |
| 07 | `07_interactive_map.ipynb` | Create `mine_injury_map.html`, `map_state_rates_2021_2025.png` and `map_spatial_check_06.png`; cache Census boundaries under `data/external/`. |
| main | `main_project_story.ipynb` | The project story and `figures/main_*.png`. |

Notebooks can also be run one at a time in this order with **Restart Kernel and Run All Cells**. Those in `notebooks/`
use `sys.path.append("..")`, so their working directory must be `notebooks/`; notebook 05 must be opened from
`Notebook05_Submission/`. To view the existing map without rerunning, download `figures/mine_injury_map.html` and open
it in a browser with internet access.

### Severity package (notebook 05)

`Notebook05_Submission/` keeps its own copies of `injuries_clean.csv.gz` and `mine_year_exposure.csv.gz` (identical in
content to steps 01-02 for the October 8, 2026 snapshot) and cached enforcement counts, and checks their SHA-256
fingerprints in `manifest.json` before running. `RUN_ROBUSTNESS = True` reruns the 30 fixed diagnostic fits (about a
minute). The final-test metrics are recomputed from the saved frozen predictions; `python reproduce_frozen_evaluation.py`
(run from that folder) refits the frozen models and confirms the same predictions. The earlier research notebook,
including the climate experiments, is in `Notebook05_Submission/archive/`.

### Verification and troubleshooting

For the supplied snapshot, notebook 04 records 382,330 mine-year rows (77 columns), 228,723 injury-model rows (39 columns), and 80,045 mine-years in the initial model set. The combined data-quality log (`data_quality_log_all.csv`) has no FAIL entries. Notebook 06 uses 49,042 training, 11,532 validation and 12,090 test rows after excluding feature years before 2002; its forecast output contains 3,335 mines, `acceptance_06.csv` shows 9 of 9 criteria passed and `leakage_audit_06.csv` 7 of 7 checks.

Inspect `reports/pipeline_run.md` and the data-quality log, and open the map to check its layer controls and forecasts. If these totals change, investigate the source snapshot and filtering rather than changing checks to force agreement. For `No module named src`, check the repository structure and notebook working directory. Missing `DQLog` or plotting helpers indicate an outdated `src/msha.py`. Missing packages mean the notebook kernel is not the `.venv` environment.

### Reproducibility check

Clean end-to-end runs (`pip install -r requirements.txt`, raw files from the MSHA page, `python run_pipeline.py`). `reports/pipeline_run.md` holds the record of the latest run. Both runs below gave the same 2026 forecast, the same bands and the same confidence table (largest difference in any prediction about 1e-15):

| Date | Machine / OS | Python | Result | Run time |
|---|---|---|---|---|
| Dec 5, 2026 (Dec 6 UTC) | Linux, 2 CPUs, 7 GB RAM, fresh environment | 3.13 (pandas 3.0, scikit-learn 1.9) | SUCCESS: all 10 steps, 0 failed data-quality checks | 21 min |
| Dec 5, 2026 | Windows 11 laptop, project `.venv` | 3.15 (pandas 3.0, scikit-learn 1.9) | SUCCESS: all 10 steps, 0 failed data-quality checks (`reports/pipeline_run.md`) | 29 min |

## Limitations

The rate numerator excludes contractors because matching contractor hours are unavailable. Current mine attributes and later reporting revisions do not guarantee information availability at historical cutoffs (tested in notebook 06: removing commodity and mine type changes validation deviance by 0.17%). The 20,000-hour requirement in both t and t+1 selects continuing operations and limits small-mine generalization; the 2026 forecast applies to mines that keep operating, and mines that shrink are over-predicted. The next-year model is much stronger for coal, underground and large mines than for small surface mines. Serious injuries are rare, so the serious-injury model has low precision and recall (9 in 10 flags are false alarms). Severity is conditional on a reported injury, not accident occurrence in the workforce. Regional historical climate is a coarse proxy and largely overlaps state information in the validation experiment. Rates change over time, and per-mine forecasts have uncertainty. Enforcement associations are not causal safety effects. The map uses current locations, the serious-injury heat layer is a count display, not a rate.

## Contributors

| Name | Documented role |
|---|---|
| Peter Haroon | Data preparation, validation and integration: notebooks 00/03/04; warning-sign analysis: notebook 08; unified notebook runner and data-quality logging; Risk Stories interactive page (`risk_stories/`) |
| Yash Borad | EDA, rate modelling, maps and repository integration: notebooks 01/02/06/07 (incl. tuning and robustness checks), pipeline and main notebook |
| Haeon Shin | README, D2 report, contribution record, Github management, work plan and submission preparation |
| Eric Kim | Severity workstream: notebook 05 package with rolling tuning, the final 2022-2025 test, robustness, missing-equipment and leakage checks, and climate ablations (archive) |

## References

References are numbered as in the [final report](deliverables/final-report/final-report.pdf).

1. U.S. Bureau of Labor Statistics, "Number and rate of fatal work injuries, by selected private industries," Census of Fatal Occupational Injuries charts, 2024 data. [Online]. Available: https://www.bls.gov/charts/census-of-fatal-occupational-injuries/number-and-rate-of-fatal-work-injuries-by-industry.htm
2. Federal Mine Safety and Health Act of 1977, Pub. L. 95-164, § 103(a), codified at 30 U.S.C. § 813(a).
3. U.S. Department of Labor, Mine Safety and Health Administration, "Mine inspections." [Online]. Available: https://www.msha.gov/compliance-enforcement/mine-inspections
4. "Notification, investigation, reports and records of accidents, injuries, illnesses, employment in mines," Code of Federal Regulations, Title 30, Part 50.
5. J. Hinze, S. Thurman, and A. Wehle, "Leading indicators of construction safety performance," *Safety Science*, vol. 51, no. 1, pp. 23–28, 2013.
6. T. J. Kniesner and J. D. Leeth, "Data mining data: MSHA enforcement efforts, underground coal mine safety, and new health policy implications," *Journal of Risk and Uncertainty*, vol. 29, no. 2, pp. 83–111, 2004.
7. P. L. Yorio, D. R. Willmer, and J. M. Haight, "Interpreting MSHA citations through the lens of occupational health and safety management systems: Investigating their impact on mine injuries and illnesses 2003–2010," *Risk Analysis*, vol. 34, no. 8, pp. 1538–1553, 2014.
8. "Pattern of violations," Code of Federal Regulations, Title 30, Part 104.
9. A. Yedla, F. D. Kakhki, and A. Jannesari, "Predictive modeling for occupational safety outcomes and days away from work analysis in mining operations," *International Journal of Environmental Research and Public Health*, vol. 17, no. 19, Art. no. 7054, 2020.
10. J. M. Gernand, "Evaluating the effectiveness of mine safety enforcement actions in forecasting the lost-days rate at specific worksites," *ASCE-ASME Journal of Risk and Uncertainty in Engineering Systems, Part B: Mechanical Engineering*, vol. 2, no. 4, Art. no. 041002, 2016, doi: 10.1115/1.4032929.
11. Eastern Research Group, "Evaluation of accuracy and completeness of nonfatal injury and illness reporting in the mining industry: Final report (revised)," U.S. Department of Labor, Chief Evaluation Office, Washington, DC, USA, 2013.
12. K. S. Almberg, L. S. Friedman, D. Swedler, and R. A. Cohen, "Mine Safety and Health Administration's Part 50 program does not fully capture chronic disease and injury in the Illinois mining industry," *American Journal of Industrial Medicine*, vol. 61, no. 5, pp. 436–443, 2018.
13. U.S. Department of Labor, Mine Safety and Health Administration, "MSHA Open Government Data: Accident injuries, mines, quarterly employment/production, inspections, and violations data sets." [Online]. Available: https://arlweb.msha.gov/opengovernmentdata/ogimsha.asp
14. H. Bühlmann, "Experience rating and credibility," *ASTIN Bulletin*, vol. 4, no. 3, pp. 199–207, 1967.
15. P. McCullagh and J. A. Nelder, *Generalized Linear Models*, 2nd ed. London, U.K.: Chapman & Hall, 1989.
16. J. H. Friedman, "Greedy function approximation: A gradient boosting machine," *Annals of Statistics*, vol. 29, no. 5, pp. 1189–1232, 2001.
17. G. Ke et al., "LightGBM: A highly efficient gradient boosting decision tree," in *Advances in Neural Information Processing Systems 30*, 2017, pp. 3146–3154.
18. F. Pedregosa et al., "Scikit-learn: Machine learning in Python," *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011.
19. B. Efron and R. J. Tibshirani, *An Introduction to the Bootstrap*. New York, NY, USA: Chapman & Hall, 1993.
20. L. Breiman, "Random forests," *Machine Learning*, vol. 45, no. 1, pp. 5–32, 2001.
21. T. Saito and M. Rehmsmeier, "The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets," *PLoS ONE*, vol. 10, no. 3, Art. no. e0118432, 2015.
22. G. W. Brier, "Verification of forecasts expressed in terms of probability," *Monthly Weather Review*, vol. 78, no. 1, pp. 1–3, 1950.
23. Y. Benjamini and Y. Hochberg, "Controlling the false discovery rate: A practical and powerful approach to multiple testing," *Journal of the Royal Statistical Society: Series B*, vol. 57, no. 1, pp. 289–300, 1995.
24. Group 7 (MineBig), "CME538-F26-Team07-MineBig," GitHub repository, 2026. [Online]. Available: https://github.com/haeonshin/CME538-F26-Team07-MineBig
25. C. R. Harris et al., "Array programming with NumPy," *Nature*, vol. 585, no. 7825, pp. 357–362, 2020.
26. W. McKinney, "Data structures for statistical computing in Python," in *Proc. 9th Python in Science Conf.*, 2010, pp. 56–61.
27. P. Virtanen et al., "SciPy 1.0: Fundamental algorithms for scientific computing in Python," *Nature Methods*, vol. 17, no. 3, pp. 261–272, 2020.
28. J. D. Hunter, "Matplotlib: A 2D graphics environment," *Computing in Science & Engineering*, vol. 9, no. 3, pp. 90–95, 2007.
29. M. L. Waskom, "seaborn: Statistical data visualization," *Journal of Open Source Software*, vol. 6, no. 60, Art. no. 3021, 2021.
30. Anthropic, "Claude," AI assistant, 2026. [Online]. Available: https://www.anthropic.com/claude
31. U.S. Census Bureau, "Cartographic Boundary Files: States and Counties, 1:20,000,000," 2024. [Online]. Available: https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html
32. K. Jordahl et al., "GeoPandas: Python tools for geographic data," Zenodo, 2020, doi: 10.5281/zenodo.3946761.
33. Folium contributors, "Folium: Python data, leaflet.js maps," 2024. [Online]. Available: https://python-visualization.github.io/folium/

**Additional data source (not cited in the report):** NOAA NCEI, nClimDiv monthly climate data, https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/ . Used only in the climate experiments archived with notebook 05.

## Acknowledgements

We acknowledge MSHA and the U.S. Census Bureau for the source data and geographic boundaries, and the CME538 teaching team for project guidance.
