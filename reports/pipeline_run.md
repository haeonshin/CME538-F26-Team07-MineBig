# Pipeline run record

- **Result:** SUCCESS
- **Started:** 2026-12-05T21:27:11 · **Finished:** 2026-12-05T21:56:06 · **Total:** 28.9 min
- **Engine:** nbclient
- **Steps requested:** 00, 01, 02, 03, 04, 08, 05, 06, 07, main

## Steps

| Step | Notebook | Status | Time (s) |
|---|---|---|---:|
| 00 | notebooks/00_data_investigation.ipynb | OK | 452 |
| 01 | notebooks/01_accidents_eda.ipynb | OK | 17 |
| 02 | notebooks/02_employment_and_rates.ipynb | OK | 24 |
| 03 | notebooks/03_inspections_and_violations.ipynb | OK | 83 |
| 04 | notebooks/04_mine_year_table_and_target.ipynb | OK | 37 |
| 08 | notebooks/08_warning_sign_standards.ipynb | OK | 129 |
| 05 | Notebook05_Submission/05_injury_severity_submission.ipynb | OK | 96 |
| 06 | notebooks/06_next_year_risk_model.ipynb | OK | 854 |
| 07 | notebooks/07_interactive_map.ipynb | OK | 13 |
| main | notebooks/main_project_story.ipynb | OK | 12 |

## Data-quality checks (all notebooks)

| Notebook | PASS | FAIL | INFO |
|---|---:|---:|---:|
| 00 | 65 | 0 | 22 |
| 01 | 3 | 0 | 7 |
| 02 | 1 | 0 | 9 |
| 03 | 18 | 0 | 29 |
| 04 | 23 | 0 | 26 |
| 08 | 6 | 0 | 21 |

## Raw data snapshot

Source: https://arlweb.msha.gov/OpenGovernmentData/OGIMSHA.asp

| File | Size (MB) | SHA-256 |
|---|---:|---|
| Accidents.txt | 228.7 | `3bb9c7e81b27049b…` |
| Mines.txt | 39.4 | `05aab92c75c8f9a1…` |
| MinesProdQuarterly.txt | 261.8 | `32977a22dea698b9…` |
| Inspections.txt | 348.1 | `52ff0815baf5c02c…` |
| Violations.txt | 1,442.2 | `30dc670894c32cfc…` |

## Environment

- python: 3.15.0
- platform: Windows-11-10.0.26300-SP0
- numpy: 2.5.4
- pandas: 3.0.6
- scipy: 1.18.1
- sklearn: 1.9.1
- matplotlib: 3.11.2
- seaborn: 0.13.2
- geopandas: 1.2.0
- folium: 0.20.0
- nbclient: 0.11.0
