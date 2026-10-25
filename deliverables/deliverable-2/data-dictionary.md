# Data Dictionary - D2

These tables describe the supplied processed snapshot, not a newly downloaded raw extract. Missing counts are reproduced in `tables/missing_values.csv`. Outcome columns are retained for labels and descriptive checks; their presence does not make them valid predictors.

## injuries_clean.csv.gz

228,723 rows and 28 columns.

| Field | Meaning and use | Missing rows |
|---|---|---:|
| `DOCUMENT_NO` | Unique report identifier; preserve as text. Identifier, not a model predictor. | 0 |
| `MINE_ID` | Seven-digit mine identifier, preserved as text; join/group key. | 0 |
| `ACCIDENT_DT` | Reported accident date, saved as YYYY-MM-DD; used for time splits. | 0 |
| `CAL_YR` | Calendar year of the incident or aggregated employment period. | 0 |
| `CAL_QTR` | Calendar quarter of the incident (1-4). | 0 |
| `COAL_METAL_IND` | C = coal; M = metal/non-metal. | 0 |
| `PRIMARY_CANVASS` | Current commodity group from Mines; not a guaranteed historical attribute. | 0 |
| `CURRENT_MINE_TYPE` | Current mine type from Mines; historical validity must be checked. | 0 |
| `STATE` | State from the current Mines snapshot. | 0 |
| `SUBUNIT_CD` | Work-location code; 01 underground, 99 office. Preserve leading zeros. | 0 |
| `SUBUNIT` | Readable work-location label. | 0 |
| `UG_LOCATION` | Underground location descriptor; missing can mean not applicable or unknown. | 152,611 |
| `UG_MINING_METHOD` | Underground method descriptor; missing can mean not applicable or unknown. | 160,678 |
| `MINING_EQUIP` | Reported equipment category; missing does not establish no equipment involvement. | 117,193 |
| `CLASSIFICATION` | Reported accident classification; descriptive/retrospective field, not automatically a preventive predictor. | 1,411 |
| `ACCIDENT_TYPE` | Reported event type; not automatically known before the accident. | 1,427 |
| `OCCUPATION` | Reported worker occupation; assess availability and category sparsity. | 879 |
| `ACTIVITY` | Reported activity at the incident; assess pre-incident availability. | 1,462 |
| `TOT_EXPER` | Total mining experience in years; values >60 set missing in notebook 01. | 11,580 |
| `MINE_EXPER` | Experience at the mine in years; values >60 set missing. | 8,876 |
| `JOB_EXPER` | Job experience in years; values >60 set missing. | 8,015 |
| `SHIFT_BEGIN_TIME` | Reported shift start in HHMM-style code; read as text if using leading zeros. Validate sentinels before modelling. | 427 |
| `ACCIDENT_TIME` | Reported accident time in HHMM-style code; validate values and treat as post-event unless justified. | 0 |
| `CONTRACTOR_ID` | Contractor identifier; absence defines operator employee under the current pipeline. | 201,553 |
| `is_contractor` | 1 if contractor ID is present, otherwise 0. | 0 |
| `DEGREE_INJURY_CD` | Outcome code 01-06; source for target flags. Never a predictor of severity. | 0 |
| `serious` | Incident: binary flag for codes 01-02. Mine-year: count of eligible nonoffice operator serious injuries. | 0 |
| `lost_time` | Incident: binary flag for codes 01-04. Mine-year: count of eligible nonoffice operator lost-time injuries. | 0 |

## mine_year_exposure.csv.gz

382,330 rows and 16 columns.

| Field | Meaning and use | Missing rows |
|---|---|---:|
| `MINE_ID` | Seven-digit mine identifier, preserved as text; join/group key. | 0 |
| `CAL_YR` | Calendar year of the incident or aggregated employment period. | 0 |
| `sector` | Readable sector derived from COAL_METAL_IND. | 0 |
| `COAL_METAL_IND` | C = coal; M = metal/non-metal. | 0 |
| `PRIMARY_CANVASS` | Current commodity group from Mines; not a guaranteed historical attribute. | 17 |
| `CURRENT_MINE_TYPE` | Current mine type from Mines; historical validity must be checked. | 0 |
| `STATE` | State from the current Mines snapshot. | 0 |
| `quarters_reported` | Number of observed mine-quarters (1-4), not proof all subunit data are complete. | 0 |
| `hours` | Sum of nonoffice operator hours over the mine-year; zero hours imply undefined rate. | 0 |
| `avg_employees` | Mean of summed subunit employee counts over reported quarters; not sum across quarters. | 0 |
| `ug_share` | Underground operator hours / total nonoffice operator hours; undefined at zero total hours. | 28,740 |
| `injuries` | Count of eligible nonoffice operator injury records linked to the mine-year. | 0 |
| `lost_time` | Incident: binary flag for codes 01-04. Mine-year: count of eligible nonoffice operator lost-time injuries. | 0 |
| `serious` | Incident: binary flag for codes 01-02. Mine-year: count of eligible nonoffice operator serious injuries. | 0 |
| `contractor_injuries` | Separately linked contractor injury count; excludes 109 records lacking exposure keys in this snapshot. Never combine with operator hours. | 0 |
| `rate` | Operator injuries * 200000 / hours for positive hours; otherwise missing. Year t may predict year t+1; same-period outcome cannot predict itself. | 28,740 |

## Derived D2 fields

- `rate_next`, `hours_next`, `injuries_next`: exact next-calendar-year values joined by mine ID.
- `target_year`: input calendar year + 1; defines the chronological split.
- `serious_per_10M`: operator serious count * 10,000,000 / matching operator hours.
- `serious_pct`, `lost_time_pct`: target count / eligible injury count * 100 within the stated population.
- Exposure band: <2,000; 2,000-<20,000; 20,000-<200,000; 200,000-<2,000,000; >=2,000,000 annual hours.

All constant prediction baselines are computed from training outcomes only. No fitted model or categorical imputation is included at D2.
