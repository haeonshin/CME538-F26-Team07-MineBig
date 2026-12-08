# MineBig Risk Stories: how to update the page

The page has three interactive sections. Two of them come from notebook 06.

| Section | Data file | Comes from |
|---|---|---|
| 1. Every 2025 injury is a person | `injuries.json` | raw Accidents.txt (not notebook 06); no need to rebuild |
| 2. Follow the mines, 2024 → 2025 | `mines.json` | the **dress rehearsal** in notebook 06: `dress_rehearsal_predictions_06.csv`, `dress_rehearsal_intervals_06.csv`, `band_backtest_06.csv` |
| 3. 2026 risk map | `map.json` | `predictions_2026.csv` and `forecast_intervals_2026.csv` (notebook 06), plus raw Mines.txt for mine names |

Section 2 shows the dress rehearsal: the final model fitted exactly as for 2026, but only on years whose outcome
was known by the end of 2024, then used to rank mines with their 2024 data. It had never seen 2025, so this is the
closest thing we have to watching the 2026 forecast play out. The "How sure are we?" box under it shows the
rehearsal D² with its 95% range, the gain over the credibility blend, the High-band result over the test years
2021–2024, and the share of High-band mines with no injury.

Section 3 shows each mine's 2026 rate with its 90% range (from 25 refits on resampled mines) and how often the
refits kept the mine in the same band.

## Files

- `index.html`: the page code. It loads the three JSON files. **Every number in the headings and story text is
  filled in from the JSON files when the page loads**, so you never have to edit sentences by hand after a rerun.
- `prep_from_nb06.py`: rebuilds `mines.json` and `map.json` from notebook 06 outputs and prints the headline numbers
  so you can check them against notebook 06.
- `build_offline.py`: embeds the three JSON files into `index.html` and writes the single-file copy that opens with a double-click
  to `deliverables/final-report/supporting-files/interactive/MineBig_Risk_Stories.html`.
- `injuries.json`: section 1 data. Keep as is.

## Steps after changing notebook 06

1. Run the pipeline from notebook 06 onwards (in the project folder):
   `python run_pipeline.py --from 06`
2. In this folder (`cd risk_stories`): `python prep_from_nb06.py` (it reads the project in the folder above)
3. `python build_offline.py`, then open `../deliverables/final-report/supporting-files/interactive/MineBig_Risk_Stories.html` and click through all three sections.

## Columns the page needs from notebook 06

- `dress_rehearsal_predictions_06.csv`: `CAL_YR, MINE_ID, STATE, PRIMARY_CANVASS, band, predicted, rate_next, injuries_next, hours_next`
- `dress_rehearsal_intervals_06.csv`: rows `D2` and `gain_vs_blend_pct`, columns `estimate, low, high`
- `band_backtest_06.csv`: `method, band, times_overall, share_of_injuries_next`
- `predictions_2026.csv`: `MINE_ID, STATE, PRIMARY_CANVASS, CURRENT_MINE_TYPE, priority_band, predicted_rate_2026, hours, injuries`
- `forecast_intervals_2026.csv`: `MINE_ID, rate_low_90, rate_high_90, same_band_share, expected_injuries_2026, prob_zero_injuries`

If a column is missing, `prep_from_nb06.py` stops and names it. Bands must keep the values `High`, `Elevated`
and `Typical`.

## Viewing `index.html` directly

Browsers block `fetch` from a double-clicked file, so either use the offline file or run
`python -m http.server` in this folder and open http://localhost:8000.

## Also check the report

If the numbers change, the final report quotes them too: the dress rehearsal (3,047 mines, High band 2.5× the
average, 33% of injuries from 13% of hours, D² 33.1% with 95% range 24.1–40.6%), the test years 2021–2024 (High
band 2.5×, 33% of injuries) and the 2026 band counts (334 High, 667 Elevated, 2,334 Typical; Pennsylvania, West
Virginia and Kentucky hold 30% of the High band).
