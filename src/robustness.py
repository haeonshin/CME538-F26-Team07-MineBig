"""Robustness checks for the next-year injury-rate model (notebook 06, Part B).

Added after the Dec 2026 TA feedback, which asked us to show that the 2026 forecast can be trusted:
    - hyperparameter tuning, checked on more than one validation year (the grid search itself is in forecast.py)
    - more feature engineering, each idea tested on the validation years before it is kept
    - other ways of splitting the data: random rows, grouped by mine, grouped by state (spatial), by time
    - a "dress rehearsal": the exact 2026 recipe moved back one year (fit on t <= 2023, predict 2025), with a random
      holdout inside 2024, 95% intervals on its scores, and a check that the stated uncertainty ranges are honest
    - a leakage audit: can any information from the future reach the model?
    - how certain the 2026 forecast is: refits on resampled mines, different random seeds, and dropping one state

Every function returns a DataFrame so the notebook can show it and the pipeline can save it.
"""
import numpy as np
import pandas as pd
from scipy.stats import nbinom, poisson, spearmanr
from sklearn.model_selection import GroupKFold, KFold

from src import forecast as F
from src.config import (BAND_SHARES, CV_FOLDS, DATA_PROCESSED, L2_VALUES, MIN_HOURS, MIN_STATE_ROWS,
                        N_BOOT_CI_REHEARSAL, N_BOOT_FORECAST, N_BOOT_GAIN, N_SEEDS, N_SHUFFLE, REHEARSAL_YEAR, SEED,
                        TRAIN_END, VALID_END)
from src.msha import injury_rate

GBM = "Gradient boosting"
BLEND = "credibility blend"
LAST = "same as last year"


# ---------------------------------------------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------------------------------------------
def level(d, p):
    """Hours-weighted average prediction divided by the actual pooled rate (1.00 = no overall bias)."""
    return np.average(p, weights=d["hours_next"]) / F.pooled(d)


def scores(d, p):
    return dict(D2=F.d2(d, p), deviance=F.deviance(d, p), level=level(d, p), top10_lift=F.lift(d, p),
                spearman=spearmanr(p, d["rate_next"]).statistic)


def three_methods(fit_set, ev, k_best, gbm_best, feats):
    """Predictions of the final recipe, the credibility blend and 'same as last year' for `ev`, fitted on `fit_set`."""
    gbm = F.fit(F.make_gbm(gbm_best), fit_set, feats, "gbm")
    return {GBM: F.predict(gbm, ev, feats, "gbm"), BLEND: F.blend(ev, fit_set, k_best), LAST: ev["rate"].to_numpy()}


def rows_by_mine(d):
    ids = d["MINE_ID"].to_numpy()
    return np.unique(ids), pd.Series(np.arange(len(d))).groupby(ids).apply(np.array)


def paired_gain(d, p_base, p_new, n_boot=N_BOOT_GAIN, seed=SEED):
    """How much lower `p_new`'s deviance is than `p_base`'s on `d`, with a 95% interval from resampling mines
    (all of a mine's years stay together). Positive = the new predictions are better."""
    y, w = d["rate_next"].to_numpy(), d["hours_next"].to_numpy()
    a, b = F.unit_deviance(y, p_base) * w, F.unit_deviance(y, p_new) * w
    mines, rows_of = rows_by_mine(d)
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(n_boot):
        idx = np.concatenate(rows_of.loc[rng.choice(mines, len(mines))].to_numpy())
        boot.append((a[idx].sum() - b[idx].sum()) / w[idx].sum())
    gain = (a.sum() - b.sum()) / w.sum()
    return gain, *np.percentile(boot, [2.5, 97.5])


# ---------------------------------------------------------------------------------------------------------------
# 1. Hyperparameter tuning: is the chosen setting a fluke of one validation period?
# ---------------------------------------------------------------------------------------------------------------
def tuning_by_year(ms, settings, years=range(TRAIN_END + 1, VALID_END + 1)):
    """Each setting re-checked on every validation year separately: fit on all years before t, score year t.
    If the winner of the pooled search is also good in each year, the choice is not a fluke of one period."""
    feats = F.HISTORY + F.ENFORCEMENT
    rows = []
    for yr in years:
        fit_set, ev = ms[ms["CAL_YR"] <= yr - 1], ms[ms["CAL_YR"] == yr]
        for s in settings:
            m = F.fit(F.make_gbm(s), fit_set, feats, "gbm")
            rows.append(dict(setting=s, year_t=yr, deviance=F.deviance(ev, F.predict(m, ev, feats, "gbm"))))
    out = pd.DataFrame(rows)
    out["rank_in_year"] = out.groupby("year_t")["deviance"].rank()
    return out


def l2_check(train, valid, gbm_best, values=L2_VALUES):
    """L2 penalty on leaf values. Weights are rescaled to mean 1 first: with raw hours as weights (up to millions) any
    penalty is negligible, which is why l2_regularization had no effect in the main grid."""
    feats = F.HISTORY + F.ENFORCEMENT
    target = train["rate_next"] / train["national_rate"]
    w = train["hours_next"] / train["hours_next"].mean()
    rows = []
    for l2 in values:
        m = F.make_gbm(gbm_best, l2_regularization=l2).fit(F.X(train, feats), target, sample_weight=w)
        p = F.predict(m, valid, feats, "gbm")
        rows.append(dict(l2_regularization=l2, trees=m.n_iter_, valid_deviance=F.deviance(valid, p)))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------------------------
# 2. Feature engineering, round 2: candidate features, each tested on the validation years
# ---------------------------------------------------------------------------------------------------------------
def candidate_features(table, national):
    """Candidate features for round 2, all known by the end of year t. Returns one row per (MINE_ID, CAL_YR)."""
    t = table[["MINE_ID", "CAL_YR", "STATE", "hours", "injuries", "serious", "lost_time"]].copy()
    t["expected"] = t["hours"] * t["CAL_YR"].map(national) / 200_000
    out = t[["MINE_ID", "CAL_YR"]].copy()
    # long-run injury ratio with different windows (the 10-year one is in forecast.py)
    for w in (3, 5, 7):
        out[f"long_run_ratio_{w}yr"] = F.injury_ratio(table, national, window=w).to_numpy()
    # year-by-year lags for trend, streak and volatility
    lags = {}
    for k in range(5):
        lag = t[["MINE_ID", "CAL_YR", "hours", "injuries", "expected"]].copy()
        lag["CAL_YR"] += k
        lags[k] = out[["MINE_ID", "CAL_YR"]].merge(lag, on=["MINE_ID", "CAL_YR"], how="left")
    smoothed = {k: (lags[k]["injuries"] + 0.5) / (lags[k]["expected"] + 0.5) for k in (0, 1)}
    out["ratio_trend"] = np.log(smoothed[0]) - np.log(smoothed[1])       # this year vs last year (log ratio)
    streak, alive = np.zeros(len(out)), np.ones(len(out), dtype=bool)
    for k in range(5):
        alive &= ((lags[k]["injuries"] == 0) & (lags[k]["hours"] > 0)).to_numpy()
        streak += alive
    out["zero_injury_streak"] = streak                                   # consecutive injury-free years, up to 5
    hrs = pd.concat([lags[k]["hours"] for k in range(3)], axis=1)
    out["hours_volatility_3yr"] = (hrs.std(axis=1) / hrs.mean(axis=1)).to_numpy()
    # severity mix
    tt = table[["serious_3yr", "injuries_3yr", "lost_time", "injuries"]]
    out["serious_share_3yr"] = (tt["serious_3yr"] / tt["injuries_3yr"].replace(0, np.nan)).to_numpy()
    out["lost_time_share"] = (tt["lost_time"] / tt["injuries"].replace(0, np.nan)).to_numpy()
    # spatial context: the state's pooled rate (mines with >= 20,000 hours) in year t and over 3 years, ÷ national
    big = t[t["hours"] >= MIN_HOURS].groupby(["STATE", "CAL_YR"])[["injuries", "hours"]].sum().reset_index()
    big = big.sort_values(["STATE", "CAL_YR"])
    big["state_rate_vs_national"] = injury_rate(big["injuries"], big["hours"]) / big["CAL_YR"].map(national)
    roll = big.groupby("STATE")[["injuries", "hours"]].rolling(3, min_periods=1).sum().reset_index(level=0, drop=True)
    big["state_rate_3yr_vs_national"] = injury_rate(roll["injuries"], roll["hours"]) / big["CAL_YR"].map(national)
    out["STATE"] = t["STATE"].to_numpy()
    out = out.merge(big[["STATE", "CAL_YR", "state_rate_vs_national", "state_rate_3yr_vs_national"]],
                    on=["STATE", "CAL_YR"], how="left").drop(columns="STATE")
    return out


WINDOW_CANDIDATES = {"3 years": "long_run_ratio_3yr", "5 years": "long_run_ratio_5yr", "7 years": "long_run_ratio_7yr",
                     "10 years": "long_run_ratio"}
OTHER_CANDIDATES = {
    "Trend and streaks": ["ratio_trend", "zero_injury_streak", "hours_volatility_3yr"],
    "Severity mix": ["serious_share_3yr", "lost_time_share"],
    "State context (spatial)": ["state_rate_vs_national", "state_rate_3yr_vs_national"],
}


def feature_round2(ms_cand, gbm_setting):
    """Round 2 of feature engineering, decided on the validation years only.
    Step A: the long-run injury ratio with windows of 3, 5, 7 and 10 years, each added to the Nov 2026 model.
    Step B: three other ideas, each added to the Nov 2026 model + the 10-year ratio.
    A candidate is kept only if the 95% interval of its validation gain (resampling mines) is above zero."""
    train, valid = ms_cand[ms_cand["split"] == "train"], ms_cand[ms_cand["split"] == "valid"]

    def pred(feats):
        return F.predict(F.fit(F.make_gbm(gbm_setting), train, feats, "gbm"), valid, feats, "gbm")

    nov = F.HISTORY_BASE + F.ENFORCEMENT
    p_nov = pred(nov)
    rows = []
    for label, col in WINDOW_CANDIDATES.items():
        p = pred(nov + [col])
        g, lo, hi = paired_gain(valid, p_nov, p)
        rows.append(dict(step="A. long-run injury ratio", candidate=f"window of {label}", features=col,
                         valid_deviance=F.deviance(valid, p), gain=g, gain_low=lo, gain_high=hi))
    base = nov + ["long_run_ratio"]
    p_base = pred(base)
    for label, cols in OTHER_CANDIDATES.items():
        p = pred(base + cols)
        g, lo, hi = paired_gain(valid, p_base, p)
        rows.append(dict(step="B. on top of the 10-year ratio", candidate=label, features=", ".join(cols),
                         valid_deviance=F.deviance(valid, p), gain=g, gain_low=lo, gain_high=hi))
    out = pd.DataFrame(rows)
    ref = np.where(out["step"].str.startswith("A"), F.deviance(valid, p_nov), F.deviance(valid, p_base))
    out["gain_pct"] = out["gain"] / ref * 100
    out["interval_above_0"] = out["gain_low"] > 0
    return out, F.deviance(valid, p_nov)


# ---------------------------------------------------------------------------------------------------------------
# 3. Different ways of splitting the data
# ---------------------------------------------------------------------------------------------------------------
def state_groups(ms):
    """Each state with at least MIN_STATE_ROWS model-set rows is its own group; the rest are pooled."""
    counts = ms["STATE"].value_counts()
    big = set(counts[counts >= MIN_STATE_ROWS].index)
    return ms["STATE"].where(ms["STATE"].isin(big), "other states")


def out_of_fold(ms, folds, k_best, gbm_best, feats):
    """Pooled out-of-fold predictions: `folds` is a list of (fit_index, eval_index) pairs."""
    pred = {m: np.full(len(ms), np.nan) for m in (GBM, BLEND, LAST)}
    for fit_idx, ev_idx in folds:
        p = three_methods(ms.iloc[fit_idx], ms.iloc[ev_idx], k_best, gbm_best, feats)
        for m in pred:
            pred[m][ev_idx] = p[m]
    return pred


def split_comparison(ms, k_best, gbm_best, feats=None):
    """The same three methods scored under five ways of splitting the data. To compare like with like, every scheme
    is scored on the SAME rows: the 2021-2024 mine-years (for the random, mine and state schemes these are their
    out-of-fold predictions). Schemes 1-3 are also scored on all years, for reference.
    Returns (scores table, leave-one-state-out predictions for the test years)."""
    feats = feats or F.HISTORY + F.ENFORCEMENT
    ms = ms.reset_index(drop=True)
    pos = np.arange(len(ms))
    late = (ms["CAL_YR"] > VALID_END).to_numpy()
    test = ms[late]
    results, extra = [], {}

    def add(scheme, what, pred, n_fit_rows, all_rows=None):
        for m, p in pred.items():
            row = dict(scheme=scheme, how=what, method=m, eval_rows=int(late.sum()), fit_rows=n_fit_rows,
                       **scores(test, p[late] if len(p) == len(ms) else p))
            row["D2_all_years"] = F.d2(ms, p) if all_rows else np.nan
            results.append(row)

    # 1. random rows, all years mixed
    folds = list(KFold(CV_FOLDS, shuffle=True, random_state=SEED).split(pos))
    add("1. Random rows", f"{CV_FOLDS}-fold, rows shuffled, all years 2002–2024 mixed",
        out_of_fold(ms, folds, k_best, gbm_best, feats), int(len(ms) * (1 - 1 / CV_FOLDS)), all_rows=True)
    # 2. grouped by mine: no mine on both sides
    folds = list(GroupKFold(CV_FOLDS).split(pos, groups=ms["MINE_ID"]))
    add("2. Grouped by mine", f"{CV_FOLDS}-fold, every mine wholly in one fold, all years mixed",
        out_of_fold(ms, folds, k_best, gbm_best, feats), int(len(ms) * (1 - 1 / CV_FOLDS)), all_rows=True)
    # 3. grouped by state (spatial), all years mixed: leave one state out
    groups = state_groups(ms)
    folds = [(pos[groups != g], pos[groups == g]) for g in groups.unique()]
    add("3. Leave one state out", f"{groups.nunique()} folds (one per state; small states pooled), all years mixed",
        out_of_fold(ms, folds, k_best, gbm_best, feats), int(len(ms) * (1 - 1 / groups.nunique())), all_rows=True)
    # 4. by time (the main protocol of this notebook)
    past = ms[~late]
    add("4. By time (main result)", "fit on 2002–2020, score 2021–2024",
        three_methods(past, test, k_best, gbm_best, feats), len(past))
    # 5. by time AND by state: the held-out state's test years, from a model that never saw that state at all
    tgroups = groups[test.index]
    p_ts = {m: np.full(len(test), np.nan) for m in (GBM, BLEND, LAST)}
    for g in tgroups.unique():
        ev_mask = (tgroups == g).to_numpy()
        p = three_methods(past[groups[past.index] != g], test[ev_mask], k_best, gbm_best, feats)
        for m in p_ts:
            p_ts[m][ev_mask] = p[m]
    add("5. By time and state", "fit on 2002–2020 without the state, score that state in 2021–2024", p_ts, len(past))
    extra["state_time"] = test.assign(group=tgroups.to_numpy(), **{f"pred_{k}": v for k, v in p_ts.items()})
    return pd.DataFrame(results), extra


def by_state(pred_frame):
    """Final model vs 'same as last year' in each held-out state (scheme 5: never saw the state, future years)."""
    rows = []
    for g, d in pred_frame.groupby("group"):
        rows.append(dict(state=g, mine_years=len(d), mines=d["MINE_ID"].nunique(),
                         share_of_injuries=d["injuries_next"].sum() / pred_frame["injuries_next"].sum(),
                         actual_rate=F.pooled(d), D2_model=F.d2(d, d[f"pred_{GBM}"]),
                         D2_blend=F.d2(d, d[f"pred_{BLEND}"]), D2_last_year=F.d2(d, d[f"pred_{LAST}"]),
                         level_model=level(d, d[f"pred_{GBM}"])))
    return pd.DataFrame(rows).sort_values("mine_years", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------------------------------------------
# 4. Dress rehearsal: the 2026 recipe, one year earlier
# ---------------------------------------------------------------------------------------------------------------
def dress_rehearsal(ms, k_best, gbm_best, feats=None, year=REHEARSAL_YEAR):
    """Fit exactly as for 2026 (every model-set year whose outcome is known by the end of `year`), predict `year`.
    Returns (per-mine predictions, scores of each method, what happened in each priority band)."""
    feats = feats or F.HISTORY + F.ENFORCEMENT
    fit_set, ev = ms[ms["CAL_YR"] <= year - 1], ms[ms["CAL_YR"] == year].copy()
    p = three_methods(fit_set, ev, k_best, gbm_best, feats)
    glm = F.fit(F.make_glm(feats), fit_set, feats, "glm")
    p["Poisson regression"] = F.predict(glm, ev, feats, "glm")
    p["3-year rate"] = ev["rate_3yr"].to_numpy()
    table = pd.DataFrame([dict(method=m, **scores(ev, v)) for m, v in p.items()]).set_index("method")
    table = table.sort_values("deviance")
    ev["predicted"] = p[GBM]
    ev["predicted_blend"] = p[BLEND]
    ev["predicted_last_year"] = p[LAST]
    ev["expected_injuries"] = ev["predicted"] * ev["hours_next"] / 200_000
    ev["band"] = F.assign_bands(ev["predicted"].to_numpy(), ev["CAL_YR"].to_numpy())
    bands = ev.groupby("band").apply(lambda g: pd.Series(dict(
        mines=len(g), predicted=np.average(g["predicted"], weights=g["hours_next"]), actual=F.pooled(g),
        share_of_injuries=g["injuries_next"].sum() / ev["injuries_next"].sum(),
        share_of_hours=g["hours_next"].sum() / ev["hours_next"].sum(),
        pct_zero_injuries=(g["injuries_next"] == 0).mean() * 100)), include_groups=False)
    bands["times_overall"] = bands["actual"] / F.pooled(ev)
    return ev, table, bands.loc[["High", "Elevated", "Typical"]]


REHEARSAL_COLUMNS = ["MINE_ID", "CAL_YR", "STATE", "PRIMARY_CANVASS", "CURRENT_MINE_TYPE", "hours", "rate",
                     "hours_next", "injuries_next", "rate_next", "predicted", "predicted_blend",
                     "predicted_last_year", "expected_injuries", "band"]


def rehearsal_predictions(ev):
    """One row per mine from the dress rehearsal (2024 data, 2025 outcome), for the Risk Stories page."""
    return ev[REHEARSAL_COLUMNS].sort_values(["predicted", "MINE_ID"], ascending=[False, True])


def random_holdout_in_year(ms, k_best, gbm_best, feats=None, year=REHEARSAL_YEAR, folds=CV_FOLDS):
    """A random holdout inside one year. Every `year` mine-year is predicted twice:
    (a) by time only: fitted on t <= year-1 (the dress rehearsal), and
    (b) randomly: fitted on t <= year-1 PLUS a random 80% of the other `year` mine-years (5 folds).
    If (b) scored much better than (a), the model would be gaining from same-year rows, a sign of leakage."""
    feats = feats or F.HISTORY + F.ENFORCEMENT
    past = ms[ms["CAL_YR"] <= year - 1]
    ev = ms[ms["CAL_YR"] == year].reset_index(drop=True)
    p_time = three_methods(past, ev, k_best, gbm_best, feats)
    p_rand = {m: np.zeros(len(ev)) for m in p_time}
    for fit_idx, ev_idx in KFold(folds, shuffle=True, random_state=SEED).split(ev):
        p = three_methods(pd.concat([past, ev.iloc[fit_idx]]), ev.iloc[ev_idx], k_best, gbm_best, feats)
        for m in p:
            p_rand[m][ev_idx] = p[m]
    rows = []
    for m in p_time:
        rows.append(dict(method=m, D2_by_time=F.d2(ev, p_time[m]), D2_random_holdout=F.d2(ev, p_rand[m]),
                         level_by_time=level(ev, p_time[m]), level_random_holdout=level(ev, p_rand[m])))
    out = pd.DataFrame(rows).set_index("method")
    out["difference_points"] = (out["D2_random_holdout"] - out["D2_by_time"]) * 100
    return out


def rehearsal_intervals(ev, n_boot=N_BOOT_CI_REHEARSAL, seed=SEED):
    """95% intervals (resampling mines) for the dress rehearsal: the final model's D², and how much lower its deviance
    is than the credibility blend's and 'same as last year''s."""
    y, w = ev["rate_next"].to_numpy(), ev["hours_next"].to_numpy()
    dev = {k: F.unit_deviance(y, ev[c].to_numpy()) * w
           for k, c in [("model", "predicted"), ("blend", "predicted_blend"), ("last", "predicted_last_year")]}
    null = F.unit_deviance(y, np.full(len(y), np.average(y, weights=w))) * w
    rng = np.random.default_rng(seed)
    n = len(ev)
    boot = {"D2": [], "gain_vs_blend_pct": [], "gain_vs_last_year_pct": []}
    for _ in range(n_boot):
        i = rng.integers(0, n, n)                 # one row per mine in a single year, so rows = mines
        yy, ww = y[i], w[i]
        nul = (F.unit_deviance(yy, np.full(n, np.average(yy, weights=ww))) * ww).sum()
        m, b, l = dev["model"][i].sum(), dev["blend"][i].sum(), dev["last"][i].sum()
        boot["D2"].append(1 - m / nul)
        boot["gain_vs_blend_pct"].append((1 - m / b) * 100)
        boot["gain_vs_last_year_pct"].append((1 - m / l) * 100)
    est = {"D2": 1 - dev["model"].sum() / null.sum(),
           "gain_vs_blend_pct": (1 - dev["model"].sum() / dev["blend"].sum()) * 100,
           "gain_vs_last_year_pct": (1 - dev["model"].sum() / dev["last"].sum()) * 100}
    return pd.DataFrame({k: dict(estimate=est[k], low=np.percentile(v, 2.5), high=np.percentile(v, 97.5))
                         for k, v in boot.items()}).T


def extra_spread(d, pred):
    """How much more the injury counts vary than a Poisson distribution allows ('overdispersion').
    Method of moments for a negative binomial: variance = mean + alpha × mean². alpha = 0 means Poisson is enough."""
    mu = np.asarray(pred) * d["hours_next"].to_numpy() / 200_000
    y = d["injuries_next"].to_numpy()
    return max(float(((y - mu) ** 2 - y).sum() / (mu ** 2).sum()), 0.0)


def count_range(mu, alpha=0.0, coverage=0.90):
    """Range of injury counts that holds `coverage` of the probability, and the chance of zero injuries, for expected
    counts `mu`: Poisson if alpha = 0, otherwise a negative binomial with the extra spread alpha."""
    mu = np.clip(np.asarray(mu, float), 1e-9, None)
    q = [(1 - coverage) / 2, 1 - (1 - coverage) / 2]
    if alpha <= 0:
        return poisson.ppf(q[0], mu), poisson.ppf(q[1], mu), np.exp(-mu)
    n = 1 / alpha
    p = n / (n + mu)
    return nbinom.ppf(q[0], n, p), nbinom.ppf(q[1], n, p), nbinom.pmf(0, n, p)


def interval_check(ev, alpha):
    """Are the stated uncertainty ranges honest? On the dress-rehearsal year, each mine's 90% range of injuries
    (expected count = predicted rate × hours in year t, as for 2026) is compared with what happened. Poisson and
    negative-binomial ranges side by side, overall and by band, plus predicted vs actual share with zero injuries."""
    mu = ev["predicted"] * ev["hours"] / 200_000
    y = ev["injuries_next"].to_numpy()
    out = ev[["band"]].copy()
    for name, a in [("poisson", 0.0), ("neg_binomial", alpha)]:
        lo, hi, p0 = count_range(mu, a)
        out[f"inside_{name}"] = (y >= lo) & (y <= hi)
        out[f"p_zero_{name}"] = p0
    out["actual_zero"] = y == 0
    table = out.groupby("band").agg(
        mines=("band", "size"),
        inside_90pct_range_poisson=("inside_poisson", "mean"), inside_90pct_range_neg_binomial=("inside_neg_binomial", "mean"),
        predicted_zero_poisson=("p_zero_poisson", "mean"), predicted_zero_neg_binomial=("p_zero_neg_binomial", "mean"),
        actual_zero=("actual_zero", "mean")).reindex(["High", "Elevated", "Typical"])
    allrow = pd.DataFrame([dict(
        mines=len(out), inside_90pct_range_poisson=out["inside_poisson"].mean(),
        inside_90pct_range_neg_binomial=out["inside_neg_binomial"].mean(),
        predicted_zero_poisson=out["p_zero_poisson"].mean(), predicted_zero_neg_binomial=out["p_zero_neg_binomial"].mean(),
        actual_zero=out["actual_zero"].mean())], index=["All mines"])
    return pd.concat([table, allrow])


# ---------------------------------------------------------------------------------------------------------------
# 5. Leakage audit
# ---------------------------------------------------------------------------------------------------------------
def leakage_audit(table, national, ms, train, valid, test, k_best, gbm_best, feats=None, cutoff=VALID_END):
    """Checks that no information from after year t can reach a prediction for year t+1. Returns one row per check."""
    feats = feats or F.HISTORY + F.ENFORCEMENT
    rows = []

    def add(check, guards, result, passed):
        rows.append(dict(check=check, guards_against=guards, result=result, passed=bool(passed)))

    # 1. no outcome columns among the inputs
    bad = [c for c in feats + F.CATEGORICAL if c.endswith("_next") or c.startswith("y_") or c == "n_special_assess"]
    add("No outcome column is an input", "the answer being handed to the model",
        f"{len(feats) + len(F.CATEGORICAL)} inputs checked; {len(bad)} outcome columns", not bad)

    # 2. lag features match the mine's own earlier rows
    t = table.set_index(["MINE_ID", "CAL_YR"])
    d = ms[["MINE_ID", "CAL_YR", "hours_prev1", "injuries_3yr", "hours_3yr"]].copy()
    prev = [t.reindex(pd.MultiIndex.from_arrays([d["MINE_ID"], d["CAL_YR"] - k]))[["hours", "injuries"]].to_numpy()
            for k in (0, 1, 2)]
    inj3 = np.nansum([p[:, 1] for p in prev], axis=0)
    hrs3 = np.nansum([p[:, 0] for p in prev], axis=0)
    diff = max(np.nanmax(np.abs(np.nan_to_num(prev[1][:, 0]) - d["hours_prev1"].fillna(0))),
               np.nanmax(np.abs(inj3 - d["injuries_3yr"])), np.nanmax(np.abs(hrs3 - d["hours_3yr"])))
    add("History features are rebuilt from years t, t−1, t−2 only", "a 'past' feature that secretly includes year t+1",
        f"largest difference over {len(d):,} rows: {diff:.1e}", diff < 1e-6)

    # 3. the long-run ratio and national rate do not change when every year after the cutoff is deleted
    cut = table[table["CAL_YR"] <= cutoff]
    nat_cut = F.national_rates(cut)
    ratio_cut = F.injury_ratio(cut, nat_cut)
    full = F.with_long_run_ratio(table, national).loc[cut.index, "long_run_ratio"]
    diff_ratio = float(np.max(np.abs(ratio_cut.to_numpy() - full.to_numpy())))
    diff_nat = float(np.max(np.abs(nat_cut - national.loc[nat_cut.index])))
    add(f"Long-run ratio and national rate unchanged when all data after {cutoff} are deleted",
        "features or the trend adjustment computed with future years",
        f"largest change: ratio {diff_ratio:.1e}, national rate {diff_nat:.1e}", max(diff_ratio, diff_nat) < 1e-9)

    # 4. predictions do not move when the test outcomes are scrambled
    rng = np.random.default_rng(SEED)
    past = pd.concat([train, valid])
    p1 = three_methods(past, test, k_best, gbm_best, feats)
    scrambled = test.copy()
    for c in ["rate_next", "injuries_next", "serious_next", "lost_time_next"]:
        scrambled[c] = rng.permutation(scrambled[c].to_numpy())
    p2 = three_methods(past, scrambled, k_best, gbm_best, feats)
    moved = max(float(np.max(np.abs(p1[m] - p2[m]))) for m in p1)
    add("Test predictions unchanged when the test outcomes are scrambled", "a prediction that peeks at its own answer",
        f"largest change in any prediction: {moved:.1e}", moved == 0)

    # 5. target-shuffle test: a model trained on shuffled outcomes must score about zero on the future
    d2s = []
    for i in range(N_SHUFFLE):
        sh = past.copy()
        perm = np.random.default_rng(SEED + i).permutation(len(sh))
        sh["rate_next"] = sh["rate_next"].to_numpy()[perm]
        sh["hours_next"] = sh["hours_next"].to_numpy()[perm]
        m = F.fit(F.make_gbm(gbm_best), sh, feats, "gbm")
        d2s.append(F.d2(test, F.predict(m, test, feats, "gbm")))
    real = F.d2(test, p1[GBM])
    add("Model trained on shuffled outcomes scores ≈ 0 on the test years (under 5%)",
        "a pipeline that scores well whatever the target (a hidden leak)",
        f"D² with shuffled training outcomes: {np.mean(d2s) * 100:.1f}% (range {min(d2s) * 100:.1f}% to "
        f"{max(d2s) * 100:.1f}%); real model: {real * 100:.1f}%", max(d2s) < 0.05 and real > 5 * max(max(d2s), 0.01))

    # 6. no single input is suspiciously good on its own
    single = {}
    for f in feats:
        m = F.fit(F.make_gbm(gbm_best), train, [f], "gbm")
        single[f] = F.d2(valid, F.predict(m, valid, [f], "gbm"))
    best_f = max(single, key=single.get)
    add("No single input explains almost everything on its own", "a feature that is really a copy of the target",
        f"best single input: {best_f} (validation D² {single[best_f] * 100:.1f}%)", single[best_f] < 0.5)

    # 7. every choice made without the test years (procedural; checked by construction in forecast.py)
    add("K, boosting settings, features and the final model chosen on 2017–2020 only",
        "tuning to the test years", "choose_k, choose_gbm_setting, feature_round2 and choose_final only receive "
        "training and validation rows", True)
    return pd.DataFrame(rows), pd.Series(single).sort_values(ascending=False)


# ---------------------------------------------------------------------------------------------------------------
# 6. How certain is the 2026 forecast?
# ---------------------------------------------------------------------------------------------------------------
def bands_from(pred):
    hi, el = np.quantile(pred, [1 - BAND_SHARES["High"], 1 - BAND_SHARES["High"] - BAND_SHARES["Elevated"]])
    return np.select([pred >= hi, pred >= el], ["High", "Elevated"], "Typical")


def forecast_intervals(ms, latest, feats, gbm_best, n_boot=N_BOOT_FORECAST, seed=SEED, alpha=0.0):
    """Refit the final model on `n_boot` resamples of mines (all of a mine's years kept together) and forecast 2026
    each time. The spread shows how much the forecast depends on which mines happened to be in the data.
    Returns one row per forecast mine."""
    mines, rows_of = rows_by_mine(ms)
    rng = np.random.default_rng(seed)
    preds, bands = [], []
    for _ in range(n_boot):
        idx = np.concatenate(rows_of.loc[rng.choice(mines, len(mines))].to_numpy())
        m = F.fit(F.make_gbm(gbm_best), ms.iloc[idx], feats, "gbm")
        p = F.predict(m, latest, feats, "gbm")
        preds.append(p)
        bands.append(bands_from(p))
    preds, bands = np.array(preds), np.array(bands)
    out = latest[["MINE_ID", "STATE", "PRIMARY_CANVASS", "CURRENT_MINE_TYPE", "hours"]].copy()
    out["predicted_rate_2026"] = latest["predicted_rate_2026"].to_numpy()
    out["priority_band"] = latest["priority_band"].to_numpy()
    out["rate_low_90"], out["rate_high_90"] = np.percentile(preds, [5, 95], axis=0)
    out["same_band_share"] = (bands == out["priority_band"].to_numpy()).mean(axis=0)
    out["high_share"] = (bands == "High").mean(axis=0)
    # what the forecast means in injuries, if the mine works the same hours in 2026 as in 2025
    # (negative binomial with the extra spread `alpha` measured on 2021-2024; Poisson if alpha = 0)
    out["expected_injuries_2026"] = out["predicted_rate_2026"] * out["hours"] / 200_000
    out["injuries_low_90"], out["injuries_high_90"], out["prob_zero_injuries"] = count_range(
        out["expected_injuries_2026"], alpha)
    return out


def state_jackknife(ms, latest, feats, gbm_best):
    """Drop one state at a time, refit, and forecast 2026 for the mines in the other states. If the forecasts of the
    remaining mines barely move, no single state drives the model."""
    groups = state_groups(ms)
    full = latest["predicted_rate_2026"].to_numpy()
    lat_groups = latest["STATE"].where(latest["STATE"].isin(set(groups.unique())), "other states").to_numpy()
    full_bands = latest["priority_band"].to_numpy()
    rows = []
    for g in groups.unique():
        m = F.fit(F.make_gbm(gbm_best), ms[(groups != g).to_numpy()], feats, "gbm")
        keep = lat_groups != g
        p = F.predict(m, latest[keep], feats, "gbm")
        change = np.abs(p / full[keep] - 1)
        rows.append(dict(state_left_out=g, rows_left_out=int((groups == g).sum()),
                         spearman_vs_full=spearmanr(p, full[keep]).statistic,
                         median_change_pct=np.median(change) * 100, p95_change_pct=np.percentile(change, 95) * 100,
                         band_agreement=(bands_from(p) == full_bands[keep]).mean()))
    return pd.DataFrame(rows).sort_values("rows_left_out", ascending=False).reset_index(drop=True)


def seed_stability(ms, latest, feats, gbm_best, n_seeds=N_SEEDS):
    """Refit the final model with different random seeds (the seed only changes which 10% of rows early stopping
    holds out). If the 2026 forecasts barely move, the result does not depend on luck in training."""
    full = latest["predicted_rate_2026"].to_numpy()
    full_bands = latest["priority_band"].to_numpy()
    rows, preds = [], []
    for s in range(1, n_seeds + 1):
        m = F.fit(F.make_gbm(gbm_best, random_state=SEED + s), ms, feats, "gbm")
        p = F.predict(m, latest, feats, "gbm")
        preds.append(p)
        rows.append(dict(seed=SEED + s, trees=m.n_iter_, spearman_vs_final=spearmanr(p, full).statistic,
                         median_change_pct=np.median(np.abs(p / full - 1)) * 100,
                         band_agreement=(bands_from(p) == full_bands).mean()))
    spread = np.std(np.array(preds), axis=0) / full
    return pd.DataFrame(rows), float(np.median(spread))


# ---------------------------------------------------------------------------------------------------------------
# Pipeline entry point (called at the end of forecast.run)
# ---------------------------------------------------------------------------------------------------------------
def run_all(table, national, ms, train, valid, test, k_best, gbm_best, final_model, feats, latest, log=print):
    out = DATA_PROCESSED
    tuning = pd.read_csv(out / "tuning_grid_06.csv") if (out / "tuning_grid_06.csv").exists() else None
    if tuning is not None:
        tuning_by_year(ms, list(tuning["setting"].head(5))).to_csv(out / "tuning_by_year_06.csv", index=False)
    l2_check(train, valid, gbm_best).to_csv(out / "tuning_l2_06.csv", index=False)
    F.choose_glm_alpha(train, valid)[1].to_csv(out / "tuning_glm_alpha_06.csv", index=False)
    cand = ms.merge(candidate_features(table, national), on=["MINE_ID", "CAL_YR"], how="left")
    feature_round2(cand, gbm_best)[0].to_csv(out / "feature_round2_06.csv", index=False)
    splits, extra = split_comparison(ms, k_best, gbm_best, feats)
    splits.to_csv(out / "split_comparison_06.csv", index=False)
    by_state(extra["state_time"]).to_csv(out / "spatial_by_state_06.csv", index=False)
    ev, rehearsal, bands = dress_rehearsal(ms, k_best, gbm_best, feats)
    rehearsal.to_csv(out / "dress_rehearsal_06.csv")
    bands.to_csv(out / "dress_rehearsal_bands_06.csv")
    rehearsal_predictions(ev).to_csv(out / "dress_rehearsal_predictions_06.csv", index=False)
    random_holdout_in_year(ms, k_best, gbm_best, feats).to_csv(out / "random_holdout_2024_06.csv")
    rehearsal_intervals(ev).to_csv(out / "dress_rehearsal_intervals_06.csv")
    past, later = ms[ms["CAL_YR"] <= VALID_END], ms[ms["CAL_YR"] > VALID_END]
    alpha = extra_spread(later, three_methods(past, later, k_best, gbm_best, feats)[GBM])
    interval_check(ev, alpha).to_csv(out / "interval_check_06.csv")
    audit, _ = leakage_audit(table, national, ms, train, valid, test, k_best, gbm_best, feats)
    audit.to_csv(out / "leakage_audit_06.csv", index=False)
    forecast_intervals(ms, latest, feats, gbm_best, alpha=alpha).to_csv(out / "forecast_intervals_2026.csv", index=False)
    seed_stability(ms, latest, feats, gbm_best)[0].to_csv(out / "seed_stability_06.csv", index=False)
    state_jackknife(ms, latest, feats, gbm_best).to_csv(out / "state_jackknife_06.csv", index=False)
    log(f"robustness: leakage checks passed {int(audit['passed'].sum())} of {len(audit)}")
