"""Rebuild mines.json and map.json (sections 2 and 3 of MineBig Risk Stories) from the outputs of notebook 06.

    python prep_from_nb06.py            (run inside risk_stories/; the project is the folder above)

Reads (all written by notebook 06, so run the pipeline first):
    data/processed/dress_rehearsal_predictions_06.csv   section 2: 2024 data -> 2025 outcome, one row per mine
    data/processed/dress_rehearsal_intervals_06.csv     section 2: D2 and gain over the blend, with 95% intervals
    data/processed/band_backtest_06.csv                 section 2: High band over the test years 2021-2024
    data/processed/predictions_2026.csv                 section 3: 2026 forecast (2025 injuries)
    data/processed/forecast_intervals_2026.csv          section 3: 90% ranges and how often a mine keeps its band
plus the raw data/raw/Mines.txt for mine names (read through src/msha.py, as in the notebooks).

The headline numbers in index.html are filled in from these files when the page loads, so nothing in the page text
has to be edited by hand after a rerun. The script prints them so you can check them against notebook 06."""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent),
                help="folder of the project repository (default: the folder above risk_stories/)")
a = ap.parse_args()
REPO = Path(a.repo).resolve()
OUT = Path(__file__).resolve().parent
PROC = REPO / "data" / "processed"
sys.path.insert(0, str(REPO / "src"))
import msha  # noqa: E402

COMMODITY = {"Coal": "Coal", "Metal": "Metal", "Nonmetal": "Non-metal", "Stone": "Stone",
             "SandAndGravel": "Sand & gravel"}
BANDS = ["High", "Elevated", "Typical"]


def need(name, columns):
    path = PROC / name
    if not path.exists():
        sys.exit(f"Missing {path}. Run notebook 06 (python run_pipeline.py --from 06) first.")
    d = pd.read_csv(path, dtype={"MINE_ID": str})
    missing = [c for c in columns if c not in d.columns]
    if missing:
        sys.exit(f"{name} has no column(s) {missing}. If notebook 06 renamed them, update this script.")
    return d


def rate(d):
    return d["injuries_next"].sum() * 200_000 / d["hours_next"].sum()


# ---------- Section 2: the dress rehearsal (model fitted on 2002-2023, mines ranked with 2024 data) ----------
reh = need("dress_rehearsal_predictions_06.csv",
           ["MINE_ID", "STATE", "PRIMARY_CANVASS", "band", "predicted", "rate_next", "injuries_next", "hours_next"])
mines = [{"b": r.band, "p": round(r.predicted, 2), "a": round(r.rate_next, 2), "i": int(r.injuries_next),
          "h": int(r.hours_next), "c": COMMODITY.get(r.PRIMARY_CANVASS, "Other"), "st": r.STATE}
         for r in reh.itertuples()]
all_rate = rate(reh)
summary = {}
for b in BANDS:
    g = reh[reh["band"] == b]
    summary[b] = dict(n=len(g), rate=round(rate(g), 4), vs_all=round(rate(g) / all_rate, 4),
                      inj_share=round(g["injuries_next"].sum() / reh["injuries_next"].sum(), 4),
                      hours_share=round(g["hours_next"].sum() / reh["hours_next"].sum(), 4),
                      zero=round((g["injuries_next"] == 0).mean(), 4))

ci = need("dress_rehearsal_intervals_06.csv", ["estimate", "low", "high"]).set_index("Unnamed: 0")
bt = need("band_backtest_06.csv", ["method", "band", "times_overall", "share_of_injuries_next"])
bt_high = bt[(bt["method"].str.startswith("Gradient boosting")) & (bt["band"] == "High")].iloc[0]
trust = dict(d2=ci.loc["D2"].round(4).to_dict(), gain_vs_blend=ci.loc["gain_vs_blend_pct"].round(2).to_dict(),
             test_high_times=round(float(bt_high["times_overall"]), 3),
             test_high_inj_share=round(float(bt_high["share_of_injuries_next"]) / 100, 4))
json.dump({"year_data": int(reh["CAL_YR"].iloc[0]), "rows": mines, "all_rate": round(all_rate, 4),
           "summary": summary, "trust": trust}, open(OUT / "mines.json", "w"), separators=(",", ":"))

# ---------- Section 3: the 2026 forecast, with ranges and mine names ----------
fc = need("predictions_2026.csv", ["MINE_ID", "STATE", "PRIMARY_CANVASS", "CURRENT_MINE_TYPE", "priority_band",
                                   "predicted_rate_2026", "hours", "injuries"])
iv = need("forecast_intervals_2026.csv", ["MINE_ID", "rate_low_90", "rate_high_90", "same_band_share",
                                          "expected_injuries_2026", "prob_zero_injuries"])
f = fc.merge(iv[["MINE_ID", "rate_low_90", "rate_high_90", "same_band_share", "expected_injuries_2026",
                 "prob_zero_injuries"]], on="MINE_ID", how="left", validate="one_to_one")
names = msha.load_msha("Mines.txt", usecols=["MINE_ID", "CURRENT_MINE_NAME"])
names["key"] = names["MINE_ID"].astype(str).str.lstrip("0")
f["key"] = f["MINE_ID"].astype(str).str.lstrip("0")
f = f.merge(names.drop_duplicates("key")[["key", "CURRENT_MINE_NAME"]], on="key", how="left")
mp = [{"st": r.STATE, "c": COMMODITY.get(r.PRIMARY_CANVASS, "Other"), "t": r.CURRENT_MINE_TYPE, "b": r.priority_band,
       "p": round(r.predicted_rate_2026, 2), "lo": round(r.rate_low_90, 2), "hi": round(r.rate_high_90, 2),
       "k": round(r.same_band_share, 2), "z": round(r.prob_zero_injuries, 2), "h": int(r.hours), "i": int(r.injuries),
       "nm": r.CURRENT_MINE_NAME.title() if isinstance(r.CURRENT_MINE_NAME, str) else "Unnamed mine"}
      for r in f.itertuples()]
json.dump(mp, open(OUT / "map.json", "w"), separators=(",", ":"))

# ---------- Numbers shown in the page (filled in automatically; printed here to check against notebook 06) ----------
hi = summary["High"]
f26 = f["priority_band"].value_counts()
high = f[f["priority_band"] == "High"]
top3 = high["STATE"].value_counts().head(3)
width = ((high["rate_high_90"] - high["rate_low_90"]) / 2 / high["predicted_rate_2026"]).median()
print(f"Section 2: {len(reh):,} mines ranked with {int(reh['CAL_YR'].iloc[0])} data; High band "
      f"{hi['n']:,} mines, rate {hi['rate']:.2f} = {hi['vs_all']:.1f}x the {all_rate:.2f} average; "
      f"{hi['inj_share']:.0%} of injuries from {hi['hours_share']:.0%} of hours; {hi['zero']:.0%} had no injury")
print(f"           D2 {trust['d2']['estimate']:.1%} ({trust['d2']['low']:.1%} to {trust['d2']['high']:.1%}); "
      f"{trust['gain_vs_blend']['estimate']:.1f}% better than the blend; test years 2021-2024: High band "
      f"{trust['test_high_times']:.1f}x, {trust['test_high_inj_share']:.0%} of injuries")
print(f"Section 3: {len(f):,} mines forecast; High {f26.get('High', 0):,}, Elevated {f26.get('Elevated', 0):,}, "
      f"Typical {f26.get('Typical', 0):,}; top states {top3.to_dict()} = {top3.sum() / len(high):.0%} of the High band")
print(f"           High mines: median 90% range ±{width:.0%}; {(high['same_band_share'] >= 0.8).mean():.0%} stay High "
      f"in at least 80% of refits; median chance of no injury {high['prob_zero_injuries'].median():.0%}")
missing_names = f["CURRENT_MINE_NAME"].isna().sum()
if missing_names:
    print(f"Note: {missing_names} mines have no name in Mines.txt and show as 'Unnamed mine'")
