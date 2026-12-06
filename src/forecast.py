"""Next-year injury-rate model (pipeline stage "forecast"; explained step by step in notebook 06).

Everything notebook 06 computes lives here as functions, so the notebook and the pipeline use the same code:
the notebook calls these functions and shows the results with charts and interpretation, and `run()` calls them
headlessly and writes every output file.

Outputs written by run():
    data/processed/predictions_test.csv        every method's prediction on the test years (t = 2021-2024)
    data/processed/predictions_2026.csv        2026 forecast and priority band per mine (the final model)
    data/processed/validation_results_06.csv   validation scores of every method (used to choose the final model)
    data/processed/model_results_06.csv        test scores of every method
    data/processed/test_intervals_06.csv       95% intervals for test deviance and gains (mine resampling)
    data/processed/group_stability_06.csv      final model's D² and level by commodity, mine type, size, year
    data/processed/rolling_backtest_06.csv     walk-forward D² for each year 2017-2024
    data/processed/exposure_filter_06.csv      who the 20,000-hours-in-t+1 filter removes (test years)
    data/processed/exposure_thresholds_06.csv  final model's scores when that filter is loosened or tightened
    data/processed/assumption_checks_06.csv    validation scores with one data assumption changed at a time
    data/processed/band_backtest_06.csv        what happened next year in each priority band (test years)
    data/processed/acceptance_06.csv           the acceptance criteria and whether each passed
    data/processed/enforcement_gain_06.csv     what enforcement history adds, with bootstrap intervals
    data/processed/overfitting_06.csv          D² on training / validation / test years (models fitted on 2002-2016)
    data/processed/learning_curve_06.csv       gradient-boosting D² after every tree, training vs validation
    data/processed/feature_ladder_06.csv       validation and test scores as feature groups are added
    models/next_year_gbm.joblib                the final fitted model (scikit-learn)

The robustness checks added after the Dec 2026 TA feedback (hyperparameter search, random / mine-grouped / spatial
splits, the 2025 dress rehearsal, the leakage audit and the 2026 forecast intervals) live in src/robustness.py.
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import d2_tweedie_score, mean_absolute_error, mean_poisson_deviance, mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from itertools import product

from src.config import (ACCEPTANCE, BAND_SHARES, DATA_PROCESSED, EXPOSURE_THRESHOLDS, FIRST_T, FORECAST_YEAR,
                        GLM_ALPHAS, K_GRID, LEARNING_CURVE_TREES, MIN_HOURS, MODELS, N_BOOTSTRAP, N_BOOTSTRAP_CI,
                        SEED, SIZE_BINS, SIZE_LABELS, TRAIN_END, TUNING_GRID, TUNING_MAX_TREES, VALID_END)
from src.msha import injury_rate

# ---------------------------------------------------------------------------------------------------------------
# 1. Data, national trend and features
# ---------------------------------------------------------------------------------------------------------------
HISTORY_BASE = ["log_hours", "ug_share", "rate_vs_national", "rate_3yr_vs_national", "log_injuries", "log_injuries_3yr",
                "log_serious_3yr", "years_of_history", "hours_growth", "log_contractor_injuries"]
# Added in Dec 2026 (round 2 of feature engineering, notebook 06 Section 4c): the mine's long-run injury ratio
HISTORY = HISTORY_BASE + ["long_run_ratio"]
LONG_RUN_YEARS = 10                     # window of the long-run injury ratio (chosen on the validation years)
ENFORCEMENT = ["log_inspections", "insp_hours_per_1000_work_hours", "viol_per_200k_hours", "ss_per_200k_hours",
               "ss_per_200k_hours_3yr", "orders_per_200k_hours", "log_orders", "log_high_negligence", "ss_share",
               "viol_per_inspection"]
CATEGORICAL = ["PRIMARY_CANVASS", "CURRENT_MINE_TYPE"]
FEATURE_SETS = {"history only": HISTORY, "history + enforcement": HISTORY + ENFORCEMENT}
FINAL_NAME = "Gradient boosting, history + enforcement"   # expected winner; run() re-derives it from validation
GENERIC = {"Gradient boosting": "Gradient boosting", "Poisson regression": "Poisson regression",
           "credibility blend": "credibility blend"}   # labels used by the overfitting and walk-forward tables

# Hazard-family citation counts from notebook 08, engineered into citations per 200,000 hours worked
HAZARD_FAMILIES = ["combustibles_and_ventilation", "electrical", "ground_control", "machine_guarding",
                   "mobile_equipment_and_haulage", "walkways_housekeeping_falls"]
HAZARD = [f"haz_{f}_per_200k_hours" for f in HAZARD_FAMILIES]


def load_table():
    """Mine-year table from notebook 04."""
    return pd.read_csv(DATA_PROCESSED / "mine_year_table.csv.gz", dtype={"MINE_ID": str})


def national_rates(table):
    """Pooled injury rate per year of all mines with at least MIN_HOURS hours that year."""
    big = table[table["hours"] >= MIN_HOURS]
    return big.groupby("CAL_YR").apply(lambda g: injury_rate(g["injuries"].sum(), g["hours"].sum()),
                                       include_groups=False).rename("national_rate")


def injury_ratio(table, national, window=LONG_RUN_YEARS):
    """Long-run injury ratio of every mine-year: injuries in years t-window+1 .. t divided by the injuries expected in
    those years at each year's national rate (an 'observed / expected' ratio; 1.0 = exactly the national rate).
    Only years up to t are used, so it is known at the end of year t. 0.5 is added to the observed and the expected
    count so a mine with very few hours is pulled gently toward 1.0. Data start in 2000, so before 2009 the window holds
    fewer years than `window` (all the history that exists)."""
    t = table[["MINE_ID", "CAL_YR", "hours", "injuries"]].copy()
    t["expected"] = t["hours"] * t["CAL_YR"].map(national) / 200_000
    out = t[["MINE_ID", "CAL_YR"]].copy()
    obs = np.zeros(len(out))
    exp = np.zeros(len(out))
    for k in range(window):                      # bring in year t-k for every row
        lag = t[["MINE_ID", "CAL_YR", "injuries", "expected"]].copy()
        lag["CAL_YR"] += k
        m = out.merge(lag, on=["MINE_ID", "CAL_YR"], how="left")
        obs += m["injuries"].fillna(0).to_numpy()
        exp += m["expected"].fillna(0).to_numpy()
    return pd.Series((obs + 0.5) / (exp + 0.5), index=table.index)


def with_long_run_ratio(table, national):
    """Table with the long_run_ratio column added (computed once from every mine-year of the full table)."""
    if "long_run_ratio" in table.columns:
        return table
    table = table.copy()
    table["long_run_ratio"] = injury_ratio(table, national)
    return table


def add_features(df, national):
    """Model inputs, using only information known by the end of year t."""
    d = df.copy()
    d["national_rate"] = d["CAL_YR"].map(national)
    d["rate_vs_national"] = d["rate"] / d["national_rate"]
    d["rate_3yr_vs_national"] = d["rate_3yr"] / d["national_rate"]
    d["log_hours"] = np.log10(d["hours"])
    d["log_injuries"] = np.log1p(d["injuries"])
    d["log_injuries_3yr"] = np.log1p(d["injuries_3yr"])
    d["log_serious_3yr"] = np.log1p(d["serious_3yr"])
    d["hours_growth"] = np.log(d["hours"] / d["hours_prev1"]).replace([np.inf, -np.inf], np.nan)
    d["log_contractor_injuries"] = np.log1p(d["contractor_injuries"])
    d["log_inspections"] = np.log1p(d["n_inspections"])
    d["orders_per_200k_hours"] = injury_rate(d["n_orders"], d["hours"])
    d["log_orders"] = np.log1p(d["n_orders"])
    d["log_high_negligence"] = np.log1p(d["n_high_negligence"])
    return d


def add_hazard_features(d, path=DATA_PROCESSED / "hazard_family_features.csv.gz"):
    """Join notebook 08's hazard-family citation counts and turn them into citations per 200,000 hours.
    Returns (d, True) if the file exists, else (d, False) so the feature test can be skipped."""
    if not path.exists():
        return d, False
    feat = pd.read_csv(path, dtype={"MINE_ID": str})
    d = d.merge(feat, on=["MINE_ID", "CAL_YR"], how="left")
    for fam, col in zip(HAZARD_FAMILIES, HAZARD):
        d[col] = d[f"n_cit_{fam}"].fillna(0) / d["hours"] * 200_000
    return d, True


def model_set(table, national):
    """Rows of notebook 04's model set from FIRST_T on, with features and the time split."""
    table = with_long_run_ratio(table, national)
    ms = table[table["in_model_set"] & (table["CAL_YR"] >= FIRST_T)].copy()
    ms["split"] = np.select([ms["CAL_YR"] <= TRAIN_END, ms["CAL_YR"] <= VALID_END], ["train", "valid"], "test")
    ms = add_features(ms, national)
    ms, _ = add_hazard_features(ms)
    return ms


def split(ms):
    return ms[ms["split"] == "train"], ms[ms["split"] == "valid"], ms[ms["split"] == "test"]


# ---------------------------------------------------------------------------------------------------------------
# 2. Scoring
# ---------------------------------------------------------------------------------------------------------------
def pooled(d):
    return injury_rate(d["injuries_next"].sum(), d["hours_next"].sum())


def lift(d, pred, top=0.10):
    chosen = pred >= np.quantile(pred, 1 - top)
    rate = lambda m: injury_rate(d.loc[m, "injuries_next"].sum(), d.loc[m, "hours_next"].sum())
    return rate(chosen) / rate(np.ones(len(d), dtype=bool))


def deviance(d, pred):
    return mean_poisson_deviance(d["rate_next"], np.clip(pred, 1e-3, None), sample_weight=d["hours_next"])


def d2(d, pred):
    """Share of Poisson deviance explained (like R² for counts); comparable across periods with different rates."""
    return d2_tweedie_score(d["rate_next"], np.clip(pred, 1e-3, None), sample_weight=d["hours_next"], power=1)


def score(name, d, pred, family):
    y, w = d["rate_next"], d["hours_next"]
    return dict(model=name, family=family, deviance=deviance(d, pred),
                RMSE=mean_squared_error(y, pred) ** 0.5, MAE=mean_absolute_error(y, pred),
                level=np.average(pred, weights=w) / injury_rate(d["injuries_next"].sum(), w.sum()),
                top10_lift=lift(d, pred),
                spearman=spearmanr(pred, y).statistic if np.ptp(pred) > 0 else np.nan)


# ---------------------------------------------------------------------------------------------------------------
# 3. Baselines, credibility blend and models
# ---------------------------------------------------------------------------------------------------------------
def relative(d):
    """Injuries next year divided by injuries expected at the year-t national rate."""
    return d["injuries_next"].sum() / (d["hours_next"] * d["national_rate"]).sum() * 200_000


def blend(d, fit_on, K):
    """Credibility blend: own 3-year rate pulled toward the peer-group rate; weight = hours_3yr / (hours_3yr + K)."""
    peer_rel = fit_on.groupby(CATEGORICAL).apply(relative, include_groups=False).rename("peer_rel")
    peer = d.join(peer_rel, on=CATEGORICAL)["peer_rel"].fillna(relative(fit_on)) * d["national_rate"]
    w = d["hours_3yr"] / (d["hours_3yr"] + K)
    return (w * d["rate_3yr"] + (1 - w) * peer).to_numpy()


def choose_k(train, valid):
    scores = {K: deviance(valid, blend(valid, train, K)) for K in K_GRID}
    return min(scores, key=scores.get), scores


GLM_ALPHA = 1e-4      # penalty of the Poisson regression; notebook 06 / run() replace it with the tuned value


def make_glm(features, alpha=None):
    pre = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), features),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL)])
    return make_pipeline(pre, PoissonRegressor(alpha=GLM_ALPHA if alpha is None else alpha, max_iter=1000))


def choose_glm_alpha(train, valid):
    """The Poisson regression's one hyperparameter (penalty strength), chosen on the validation years.
    Returns (best alpha, table of validation deviance by alpha)."""
    feats = HISTORY + ENFORCEMENT
    rows = [dict(alpha=a, valid_deviance=deviance(valid, predict(fit(make_glm(feats, a), train, feats, "glm"),
                                                                 valid, feats, "glm")))
            for a in GLM_ALPHAS]
    table = pd.DataFrame(rows)
    return float(table.loc[table["valid_deviance"].idxmin(), "alpha"]), table


def setting_name(learning_rate, max_leaf_nodes, min_samples_leaf):
    return f"rate {learning_rate}, {max_leaf_nodes} leaves, min leaf {min_samples_leaf}"


# Every combination in the tuning grid (src/config.py), by name. Early stopping picks the number of trees.
GBM_SETTINGS = {setting_name(lr, leaves, leaf): dict(learning_rate=lr, max_iter=TUNING_MAX_TREES, max_leaf_nodes=leaves,
                                                     min_samples_leaf=leaf)
                for lr, leaves, leaf in product(*TUNING_GRID.values())}


def make_gbm(setting, **overrides):
    params = dict(loss="poisson", l2_regularization=1.0, categorical_features="from_dtype", random_state=SEED)
    return HistGradientBoostingRegressor(**{**params, **GBM_SETTINGS[setting], **overrides})


def X(d, features):
    return d[features + CATEGORICAL].astype({c: "category" for c in CATEGORICAL})


def fit(model, d, features, kind, relative_target=True):
    """Fit on the rate relative to the national rate (default), weighting each mine-year by its hours in t+1."""
    target = d["rate_next"] / d["national_rate"] if relative_target else d["rate_next"]
    if kind == "glm":
        model.fit(d[features + CATEGORICAL], target, poissonregressor__sample_weight=d["hours_next"])
    else:
        model.fit(X(d, features), target, sample_weight=d["hours_next"])
    return model


def predict(model, d, features, kind, relative_target=True):
    out = model.predict(d[features + CATEGORICAL] if kind == "glm" else X(d, features))
    return out * d["national_rate"].to_numpy() if relative_target else out


def choose_gbm_setting(train, valid):
    """Hyperparameter search: every combination in TUNING_GRID is fitted on the training years and scored on the
    validation years; the lowest validation deviance wins. Returns (best setting name, table of every setting)."""
    feats = HISTORY + ENFORCEMENT
    rows = []
    for name, params in GBM_SETTINGS.items():
        m = fit(make_gbm(name), train, feats, "gbm")
        p = predict(m, valid, feats, "gbm")
        rows.append(dict(setting=name, learning_rate=params["learning_rate"], max_leaf_nodes=params["max_leaf_nodes"],
                         min_samples_leaf=params["min_samples_leaf"], trees=m.n_iter_,
                         valid_deviance=deviance(valid, p), valid_D2=d2(valid, p)))
    table = pd.DataFrame(rows).sort_values("valid_deviance").reset_index(drop=True)
    table["vs_best_pct"] = (table["valid_deviance"] / table["valid_deviance"].iloc[0] - 1) * 100
    return table["setting"].iloc[0], table


def fit_and_score(fit_set, eval_set, k_best, gbm_best):
    """Fit every candidate method on `fit_set` and score it on `eval_set`.
    Returns (predictions, family of each method, fitted models, score table)."""
    pred = {"average rate": np.full(len(eval_set), pooled(fit_set)),
            "same as last year": eval_set["rate"].to_numpy(),
            "3-year rate": eval_set["rate_3yr"].to_numpy(),
            "credibility blend": blend(eval_set, fit_set, k_best)}
    family = {"average rate": "baseline", "same as last year": "baseline", "3-year rate": "baseline",
              "credibility blend": "blend"}
    models = {}
    for label, feats in FEATURE_SETS.items():
        for kind, maker, name in [("glm", lambda f=feats: make_glm(f), "Poisson regression"),
                                  ("gbm", lambda: make_gbm(gbm_best), "Gradient boosting")]:
            key = f"{name}, {label}"
            models[key] = (fit(maker(), fit_set, feats, kind), feats, kind)
            pred[key] = predict(models[key][0], eval_set, feats, kind)
            family[key] = "model"
    results = pd.DataFrame([score(k, eval_set, p, family[k]) for k, p in pred.items()]).set_index("model")
    return pred, family, models, results


def validation_comparison(train, valid, k_best, gbm_best):
    """Model selection: every candidate fitted on the training years (2002-2016) only and scored on the validation
    years (2017-2020). The test years are not touched."""
    return fit_and_score(train, valid, k_best, gbm_best)


def choose_final(val_results):
    """The rule, fixed before the test: the non-baseline method with the lowest validation deviance."""
    candidates = val_results[val_results["family"] != "baseline"]
    return candidates["deviance"].idxmin()


def fit_and_test(train, valid, test, k_best, gbm_best):
    """Refit every method on 2002-2020 (training + validation years) and score it once on the test years."""
    return fit_and_score(pd.concat([train, valid]), test, k_best, gbm_best)


def enforcement_gain(test, pred, results, n_boot=N_BOOTSTRAP):
    """Deviance improvement from adding enforcement features, with a mine-resampling 95% interval."""
    rng = np.random.default_rng(SEED)
    mine_ids = test["MINE_ID"].to_numpy()
    unique_mines = np.unique(mine_ids)
    rows_of = pd.Series(np.arange(len(test))).groupby(mine_ids).apply(np.array)
    gain = lambda d, p0, p1: deviance(d, p0) - deviance(d, p1)
    rows = []
    for name in ["Poisson regression", "Gradient boosting"]:
        p0, p1 = pred[f"{name}, history only"], pred[f"{name}, history + enforcement"]
        gains = np.array([gain(test.iloc[idx], p0[idx], p1[idx]) for idx in
                          (np.concatenate(rows_of[rng.choice(unique_mines, len(unique_mines))].to_numpy())
                           for _ in range(n_boot))])
        rows.append(dict(model=name, deviance_gain=gain(test, p0, p1),
                         pct_gain=gain(test, p0, p1) / results.loc[f"{name}, history only", "deviance"] * 100,
                         ci_low=np.percentile(gains, 2.5), ci_high=np.percentile(gains, 97.5),
                         share_of_resamples_better=(gains > 0).mean()))
    return pd.DataFrame(rows).set_index("model")


def decile_table(d, p):
    """Average predicted vs actual pooled rate in each tenth of predictions."""
    g = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False).to_numpy()
    w = d["hours_next"].to_numpy()
    return pd.DataFrame({"predicted": [np.average(p[g == k], weights=w[g == k]) for k in range(10)],
                         "actual": [injury_rate(d["injuries_next"].to_numpy()[g == k].sum(), w[g == k].sum())
                                    for k in range(10)]})


# ---------------------------------------------------------------------------------------------------------------
# 3b. Uncertainty: confidence intervals by resampling mines
# ---------------------------------------------------------------------------------------------------------------
def unit_deviance(y, mu):
    """Poisson deviance of each row (the same formula sklearn's mean_poisson_deviance averages)."""
    y, mu = np.asarray(y, float), np.clip(np.asarray(mu, float), 1e-3, None)
    with np.errstate(divide="ignore", invalid="ignore"):
        ylogy = np.where(y > 0, y * np.log(y / mu), 0.0)
    return 2 * (ylogy - y + mu)


def bootstrap_deviance(d, preds, n_boot=N_BOOTSTRAP_CI, seed=SEED):
    """Hours-weighted deviance of each method in `n_boot` resamples of mines (drawn with replacement, keeping all of a
    mine's years together, because the same mine appears in several test years). Returns one row per resample."""
    w, y = d["hours_next"].to_numpy(), d["rate_next"].to_numpy()
    codes, mines = pd.factorize(d["MINE_ID"])
    n = len(mines)
    per_mine_w = np.bincount(codes, weights=w, minlength=n)
    per_mine_dev = np.column_stack([np.bincount(codes, weights=w * unit_deviance(y, p), minlength=n)
                                    for p in preds.values()])
    counts = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=n_boot)
    return pd.DataFrame((counts @ per_mine_dev) / (counts @ per_mine_w)[:, None], columns=list(preds))


def test_intervals(test, pred, final, reference="same as last year", n_boot=N_BOOTSTRAP_CI):
    """95% intervals for each method's test deviance, its improvement over `reference`, and the final model's
    advantage over it (positive = final model better)."""
    boot = bootstrap_deviance(test, pred, n_boot)
    point = {m: deviance(test, p) for m, p in pred.items()}
    rows = []
    for m in pred:
        gain = 1 - boot[m] / boot[reference]
        edge = boot[m] - boot[final]
        rows.append(dict(model=m, deviance=point[m], dev_low=boot[m].quantile(0.025), dev_high=boot[m].quantile(0.975),
                         gain_vs_last_year=1 - point[m] / point[reference],
                         gain_low=gain.quantile(0.025), gain_high=gain.quantile(0.975),
                         final_better_by=point[m] - point[final], final_better_low=edge.quantile(0.025),
                         final_better_high=edge.quantile(0.975), share_final_better=(edge > 0).mean()))
    return pd.DataFrame(rows).set_index("model")


# ---------------------------------------------------------------------------------------------------------------
# 3c. Stability across mine groups and across years
# ---------------------------------------------------------------------------------------------------------------
def size_class(hours):
    return pd.cut(hours, SIZE_BINS, labels=SIZE_LABELS, right=False).astype(str)


def d2_interval(d, p, n_boot=N_BOOTSTRAP_CI, seed=SEED):
    """Approximate 95% interval for D² by resampling mines (the 'average rate' reference is held at the group mean)."""
    null = np.full(len(d), np.average(d["rate_next"], weights=d["hours_next"]))
    boot = bootstrap_deviance(d, {"model": p, "null": null}, n_boot, seed)
    r = 1 - boot["model"] / boot["null"]
    return r.quantile(0.025), r.quantile(0.975)


def group_stability(test, pred, final, compare=("credibility blend", "same as last year")):
    """D² and overall level of the final model in each commodity, mine type, size class, inspection status and test
    year, with the same D² for comparison methods. Shows whether the model works for every kind of mine."""
    groups = {"commodity": test["PRIMARY_CANVASS"].astype(str),
              "mine type": test["CURRENT_MINE_TYPE"].astype(str),
              "size (hours in year t)": size_class(test["hours"]),
              "inspected in year t": np.where(test["n_inspections"] > 0, "yes", "no record (zero-filled)"),
              "test year t": test["CAL_YR"].astype(str)}
    total_inj = test["injuries_next"].sum()
    rows = []
    for gname, g in groups.items():
        g = pd.Series(np.asarray(g), index=test.index)
        levels = [l for l in SIZE_LABELS if l in set(g)] if gname.startswith("size") else sorted(g.unique())
        for level in levels:
            m = (g == level).to_numpy()
            sub, p = test[m], pred[final][m]
            lo, hi = d2_interval(sub, p)
            row = dict(grouping=gname, group=level, mine_years=int(m.sum()), mines=sub["MINE_ID"].nunique(),
                       share_of_next_year_injuries=sub["injuries_next"].sum() / total_inj,
                       actual_rate=pooled(sub), D2_final=d2(sub, p), D2_low=lo, D2_high=hi,
                       level_final=np.average(p, weights=sub["hours_next"]) / pooled(sub))
            for c in compare:
                row[f"D2_{c}"] = d2(sub, pred[c][m])
            rows.append(row)
    return pd.DataFrame(rows)


def rolling_backtest(ms, k_best, gbm_best, years=range(TRAIN_END + 1, 2025)):
    """Walk-forward check: for each year t, fit on every earlier year (t' <= t-1, whose outcomes are known by the end
    of year t) and predict year t. Same settings as the final model. A stability check, not a second test."""
    feats = HISTORY + ENFORCEMENT
    rows = []
    for yr in years:
        fit_set, ev = ms[ms["CAL_YR"] <= yr - 1], ms[ms["CAL_YR"] == yr]
        preds = {"same as last year": ev["rate"].to_numpy(), "3-year rate": ev["rate_3yr"].to_numpy(),
                 "credibility blend": blend(ev, fit_set, k_best),
                 "Poisson regression": predict(fit(make_glm(feats), fit_set, feats, "glm"), ev, feats, "glm"),
                 "Gradient boosting": predict(fit(make_gbm(gbm_best), fit_set, feats, "gbm"), ev, feats, "gbm")}
        for method, p in preds.items():
            rows.append(dict(year_t=yr, outcome_year=yr + 1, method=method, mine_years=len(ev), D2=d2(ev, p),
                             deviance=deviance(ev, p), level=np.average(p, weights=ev["hours_next"]) / pooled(ev)))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------------------------
# 3d. Checking the data assumptions: next-year exposure, zero-filled enforcement, current mine attributes
# ---------------------------------------------------------------------------------------------------------------
def next_year_status(d):
    return np.select([d["hours_next"].isna() | (d["hours_next"] <= 0), d["hours_next"] < MIN_HOURS],
                     ["closed or no hours in t+1", "fewer than 20,000 hours in t+1"], "in model set")


def exposure_sensitivity(table, national, model, feats, kind, first=VALID_END + 1, last=2024):
    """What the 'at least 20,000 hours in t+1' filter does, on the test years. Uses the model fitted on 2002-2020.
    Returns (who the filter removes, scores when the filter is loosened or tightened)."""
    table = with_long_run_ratio(table, national)
    d = table[table["CAL_YR"].between(first, last) & (table["hours"] >= MIN_HOURS)].copy()
    d = add_features(d, national)
    d["pred"] = predict(model, d, feats, kind)
    d["status"] = next_year_status(d)
    who = d.groupby("status").apply(lambda g: pd.Series(dict(
        mine_years=len(g), share=len(g) / len(d), median_hours_t=g["hours"].median(),
        rate_t=injury_rate(g["injuries"].sum(), g["hours"].sum()),
        predicted_rate=np.average(g["pred"], weights=g["hours"]),
        actual_rate_next=(injury_rate(g["injuries_next"].sum(), g["hours_next"].sum())
                          if g["hours_next"].fillna(0).sum() > 0 else np.nan))), include_groups=False)
    rows = []
    for thr in EXPOSURE_THRESHOLDS:
        sub = d[d["hours_next"] >= thr]
        p = sub["pred"].to_numpy()
        rows.append(dict(min_hours_next=thr, mine_years=len(sub), D2=d2(sub, p), deviance=deviance(sub, p),
                         level=np.average(p, weights=sub["hours_next"]) / pooled(sub), top10_lift=lift(sub, p)))
    return who, pd.DataFrame(rows)


def assumption_checks(train, valid, gbm_best):
    """Refit the final model's design on 2002-2016 with one assumption changed at a time; score on validation years.
    If the score barely moves, the result does not depend on that assumption."""
    feats = HISTORY + ENFORCEMENT
    target = train["rate_next"] / train["national_rate"]

    def val_score(m, dv, cols, cats=True):
        Xv = X(dv, cols) if cats else dv[cols]
        p = m.predict(Xv) * dv["national_rate"].to_numpy()
        return deviance(dv, p), d2(dv, p)

    rows = []
    base = fit(make_gbm(gbm_best), train, feats, "gbm")
    rows.append(("Final design (as used)", "-", *val_score(base, valid, feats)))

    # 1. weights from hours in year t (known when predicting) instead of t+1
    m = make_gbm(gbm_best).fit(X(train, feats), target, sample_weight=train["hours"])
    rows.append(("Weight each mine-year by hours in t, not t+1", "next-year exposure", *val_score(m, valid, feats)))

    # 2. enforcement features unknown (missing) instead of 0 for mine-years with no matched inspection
    def unknown_enf(d):
        d = d.copy()
        d.loc[d["n_inspections"] == 0, ENFORCEMENT] = np.nan
        return d
    tr2, va2 = unknown_enf(train), unknown_enf(valid)
    m = fit(make_gbm(gbm_best), tr2, feats, "gbm")
    rows.append(("No inspection record: enforcement = missing, not 0", "zero-filled enforcement",
                 *val_score(m, va2, feats)))

    # 3. drop the current-attribute categories (commodity, mine type from today's Mines table)
    m = make_gbm(gbm_best, categorical_features=None).fit(train[feats], target, sample_weight=train["hours_next"])
    rows.append(("Without commodity and mine type", "current mine attributes", *val_score(m, valid, feats, cats=False)))

    out = pd.DataFrame(rows, columns=["variant", "assumption tested", "valid_deviance", "valid_D2"])
    out["change_vs_final_pct"] = (out["valid_deviance"] / out["valid_deviance"].iloc[0] - 1) * 100
    return out


# ---------------------------------------------------------------------------------------------------------------
# 3e. Priority bands checked on the test years, and the acceptance criteria
# ---------------------------------------------------------------------------------------------------------------
def assign_bands(pred, years):
    """High = top 10% of predictions within each year, Elevated = next 20%, Typical = the rest."""
    pct = pd.Series(pred).groupby(np.asarray(years)).rank(pct=True, method="first").to_numpy()
    hi, el = 1 - BAND_SHARES["High"], 1 - BAND_SHARES["High"] - BAND_SHARES["Elevated"]
    return np.select([pct > hi, pct > el], ["High", "Elevated"], "Typical")


def band_backtest(test, pred, methods):
    """Apply the 2026 band rule to the test years (predictions from models fitted on 2002-2020) and look at what
    actually happened next year in each band."""
    total_inj, overall = test["injuries_next"].sum(), pooled(test)
    rows = []
    for m in methods:
        bands = assign_bands(pred[m], test["CAL_YR"])
        for b in ["High", "Elevated", "Typical"]:
            sub = test[bands == b]
            rows.append(dict(method=m, band=b, mine_years=len(sub), mean_predicted=np.average(pred[m][bands == b]),
                             actual_rate_next=pooled(sub), times_overall=pooled(sub) / overall,
                             pct_zero_injuries_next=(sub["injuries_next"] == 0).mean() * 100,
                             share_of_injuries_next=sub["injuries_next"].sum() / total_inj * 100,
                             share_of_hours_next=sub["hours_next"].sum() / test["hours_next"].sum() * 100))
    return pd.DataFrame(rows)


def acceptance_checks(results, intervals, overfit, groups, deciles, backtest, final, gbm_label="Gradient boosting"):
    """Compare the final model with the criteria in config.ACCEPTANCE. `overfit` and `backtest` use the generic
    method labels ('Gradient boosting', ...); `gbm_label` names the final model's row there."""
    A = ACCEPTANCE
    r, ci = results.loc[final], intervals.loc[final]
    d2p = overfit[overfit["method"] == gbm_label].set_index("period")["D2"]
    tr, va, te = d2p.filter(like="train").iloc[0], d2p.filter(like="validation").iloc[0], d2p.filter(like="test").iloc[0]
    dec_err = (deciles["predicted"] / deciles["actual"] - 1).abs().max()
    simple = ["average rate", "same as last year", "3-year rate"]
    beats_simple = min(intervals.loc[s, "final_better_low"] for s in simple)
    grp = groups[groups["grouping"].isin(["commodity", "mine type", "size (hours in year t)"])]
    wf = backtest.pivot(index="year_t", columns="method", values="deviance")
    rows = [
        ("Beats the proposal baseline ('same as last year')", f"deviance ≥ {A['min_gain_vs_last_year']:.0%} lower, interval above 0",
         f"{ci['gain_vs_last_year']:.0%} lower (95% CI {ci['gain_low']:.0%}–{ci['gain_high']:.0%})",
         ci["gain_low"] >= A["min_gain_vs_last_year"]),
        ("Beats every simple baseline", "95% interval of the deviance difference above 0",
         f"smallest lower bound {beats_simple:.3f}", beats_simple > 0),
        ("Right overall level", f"{A['level_range'][0]:.2f}–{A['level_range'][1]:.2f}", f"{r['level']:.2f}",
         A["level_range"][0] <= r["level"] <= A["level_range"][1]),
        ("Calibrated in every tenth of predictions", f"within ±{A['max_decile_error']:.0%}",
         f"largest error {dec_err:.0%}", dec_err <= A["max_decile_error"]),
        ("Validation and test agree (models fitted on 2002-2016)", f"D² within {A['max_valid_test_gap'] * 100:.0f} points",
         f"{va:.1%} vs {te:.1%}", abs(va - te) <= A["max_valid_test_gap"]),
        ("Not badly overfit", f"training − validation D² ≤ {A['max_train_valid_gap'] * 100:.0f} points",
         f"{(tr - va) * 100:.1f} points", tr - va <= A["max_train_valid_gap"]),
        ("Works in every commodity, mine type and size class", "D² > 0 in every group (test years)",
         f"lowest {grp['D2_final'].min():.1%} ({grp.loc[grp['D2_final'].idxmin(), 'group']})", grp["D2_final"].min() > 0),
        ("Beats 'same as last year' in every walk-forward year", "every year 2017-2024",
         f"{(wf[gbm_label] < wf['same as last year']).sum()} of {len(wf)} years",
         bool((wf[gbm_label] < wf["same as last year"]).all())),
        ("Ranks mines usefully", f"top-10% lift ≥ {A['min_top10_lift']:.1f}", f"{r['top10_lift']:.2f}",
         r["top10_lift"] >= A["min_top10_lift"]),
    ]
    return pd.DataFrame(rows, columns=["criterion", "threshold", "result", "passed"])


# ---------------------------------------------------------------------------------------------------------------
# 4. Overfitting and underfitting checks (models fitted on the training years only)
# ---------------------------------------------------------------------------------------------------------------
def overfitting_check(train, valid, test, k_best, gbm_best):
    """D², deviance and top-10% lift of each method on training, validation and test years, all methods fitted on
    2002-2016 only, so validation and test are both unseen. Returns (long table, fitted GBM)."""
    feats = HISTORY + ENFORCEMENT
    glm_tr = fit(make_glm(feats), train, feats, "glm")
    gbm_tr = fit(make_gbm(gbm_best), train, feats, "gbm")
    periods = {"train 2002–16": train, "validation 2017–20": valid, "test 2021–24": test}
    rows = []
    for period, d in periods.items():
        preds = {"same as last year": d["rate"].to_numpy(), "3-year rate": d["rate_3yr"].to_numpy(),
                 "credibility blend": blend(d, train, k_best),
                 "Poisson regression": predict(glm_tr, d, feats, "glm"),
                 "Gradient boosting": predict(gbm_tr, d, feats, "gbm")}
        for method, p in preds.items():
            rows.append(dict(period=period, method=method, D2=d2(d, p), deviance=deviance(d, p), top10_lift=lift(d, p)))
    return pd.DataFrame(rows), gbm_tr


def learning_curve(train, valid, gbm_best, n_trees=LEARNING_CURVE_TREES):
    """D² on training and validation years after every tree, early stopping off."""
    feats = HISTORY + ENFORCEMENT
    m = fit(make_gbm(gbm_best, early_stopping=False, max_iter=n_trees), train, feats, "gbm")

    def staged(d):
        nat = d["national_rate"].to_numpy()
        return np.array([d2(d, r * nat) for r in m.staged_predict(X(d, feats))])

    curve = pd.DataFrame({"train": staged(train), "validation": staged(valid)}, index=np.arange(1, n_trees + 1))
    curve.index.name = "trees"
    return curve


# ---------------------------------------------------------------------------------------------------------------
# 5. Feature engineering: what each group of engineered features adds
# ---------------------------------------------------------------------------------------------------------------
def feature_ladder(train, valid, test, gbm_best, has_hazard):
    """Gradient boosting fitted on 2002-2016 with feature groups added one at a time; scored on validation (used
    for decisions) and test (reported only). The last row removes the national-rate adjustment from the final set."""
    steps = [("Last-year rate only", ["rate_vs_national"]),
             ("+ 3-year rate", ["rate_vs_national", "rate_3yr_vs_national"]),
             ("+ size and injury counts", ["rate_vs_national", "rate_3yr_vs_national", "log_hours", "ug_share",
                                           "log_injuries", "log_injuries_3yr", "log_serious_3yr"]),
             ("+ rest of history", HISTORY_BASE),
             ("+ enforcement (Nov 2026 model)", HISTORY_BASE + ENFORCEMENT),
             ("+ 10-year injury ratio (final model)", HISTORY + ENFORCEMENT)]
    if has_hazard:
        steps.append(("+ hazard-family citations (nb 08)", HISTORY + ENFORCEMENT + HAZARD))
    rows = []
    for label, feats in steps:
        m = fit(make_gbm(gbm_best), train, feats, "gbm")
        rows.append(dict(step=label, n_features=len(feats) + len(CATEGORICAL), relative_target=True,
                         valid_deviance=deviance(valid, predict(m, valid, feats, "gbm")),
                         valid_D2=d2(valid, predict(m, valid, feats, "gbm")),
                         test_deviance=deviance(test, predict(m, test, feats, "gbm")),
                         test_D2=d2(test, predict(m, test, feats, "gbm"))))
    raw = [f for f in HISTORY + ENFORCEMENT if f not in ("rate_vs_national", "rate_3yr_vs_national")] + ["rate", "rate_3yr"]
    m = fit(make_gbm(gbm_best), train, raw, "gbm", relative_target=False)
    rows.append(dict(step="Final features, no national-rate adjustment", n_features=len(raw) + len(CATEGORICAL),
                     relative_target=False,
                     valid_deviance=deviance(valid, predict(m, valid, raw, "gbm", False)),
                     valid_D2=d2(valid, predict(m, valid, raw, "gbm", False)),
                     test_deviance=deviance(test, predict(m, test, raw, "gbm", False)),
                     test_D2=d2(test, predict(m, test, raw, "gbm", False))))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------------------------
# 6. Final model, 2026 forecast and saved model
# ---------------------------------------------------------------------------------------------------------------
def fit_final(ms, models, name=FINAL_NAME):
    """The chosen method refitted with the same settings on every model-set year (2002-2024)."""
    model, feats, kind = models[name]
    return fit(clone(model), ms, feats, kind), feats, kind


def forecast(table, national, final_model, feats, kind):
    """Forecast for FORECAST_YEAR for every mine with at least MIN_HOURS hours in the year before."""
    table = with_long_run_ratio(table, national)
    latest = add_features(table[(table["CAL_YR"] == FORECAST_YEAR - 1) & (table["hours"] >= MIN_HOURS)].copy(), national)
    latest["predicted_rate_2026"] = predict(final_model, latest, feats, kind)
    cut_high, cut_elev = np.quantile(latest["predicted_rate_2026"],
                                     [1 - BAND_SHARES["High"], 1 - BAND_SHARES["High"] - BAND_SHARES["Elevated"]])
    latest["priority_band"] = np.select([latest["predicted_rate_2026"] >= cut_high,
                                         latest["predicted_rate_2026"] >= cut_elev], ["High", "Elevated"], "Typical")
    keep = ["MINE_ID", "STATE", "PRIMARY_CANVASS", "CURRENT_MINE_TYPE", "hours", "injuries", "rate", "rate_3yr",
            "long_run_ratio", "n_violations", "ss_per_200k_hours", "predicted_rate_2026", "priority_band"]
    out = latest[keep].sort_values(["predicted_rate_2026", "MINE_ID"], ascending=[False, True])
    return out, latest, (cut_high, cut_elev)


TEST_COLUMNS = {"average rate": "pred_average", "same as last year": "pred_last_year", "3-year rate": "pred_3yr",
                "credibility blend": "pred_blend",
                "Poisson regression, history only": "pred_glm_history", "Gradient boosting, history only": "pred_gbm_history",
                "Poisson regression, history + enforcement": "pred_glm_full",
                "Gradient boosting, history + enforcement": "pred_gbm_full"}


def test_predictions(test, pred):
    out = test[["MINE_ID", "CAL_YR", "STATE", "PRIMARY_CANVASS", "CURRENT_MINE_TYPE", "hours", "rate", "rate_3yr",
                "national_rate", "rate_next", "injuries_next", "hours_next"]].copy()
    for k, col in TEST_COLUMNS.items():
        out[col] = pred[k]
    return out


def save_model(final_model, out_dir=MODELS):
    """Save the final fitted model with joblib, so it can be reloaded without refitting."""
    out_dir.mkdir(parents=True, exist_ok=True)
    import joblib
    joblib.dump(final_model, out_dir / "next_year_gbm.joblib")
    return out_dir / "next_year_gbm.joblib"


# ---------------------------------------------------------------------------------------------------------------
# Pipeline entry point
# ---------------------------------------------------------------------------------------------------------------
def generic_label(name):
    """'Gradient boosting, history + enforcement' -> 'Gradient boosting' (label in the overfitting/walk-forward tables)."""
    return next((g for g in GENERIC if name.startswith(g)), name)


def run(verbose=True):
    log = print if verbose else (lambda *a, **k: None)
    table = load_table()
    national = national_rates(table)
    ms = model_set(table, national)
    has_hazard = all(c in ms.columns for c in HAZARD)
    train, valid, test = split(ms)
    k_best, _ = choose_k(train, valid)
    global GLM_ALPHA
    GLM_ALPHA, _ = choose_glm_alpha(train, valid)
    gbm_best, tuning = choose_gbm_setting(train, valid)
    tuning.to_csv(DATA_PROCESSED / "tuning_grid_06.csv", index=False)
    log(f"forecast: K = {k_best:,}, boosting setting = {gbm_best}")

    # model selection on the validation years only
    _, _, _, val_results = validation_comparison(train, valid, k_best, gbm_best)
    val_results.to_csv(DATA_PROCESSED / "validation_results_06.csv")
    final = choose_final(val_results)
    log(f"forecast: chosen on validation = {final} (validation deviance {val_results.loc[final, 'deviance']:.3f})")
    if final != FINAL_NAME:
        log(f"forecast: NOTE the validation winner differs from the expected {FINAL_NAME}")

    # one test on 2021-2024
    pred, family, models, results = fit_and_test(train, valid, test, k_best, gbm_best)
    results.to_csv(DATA_PROCESSED / "model_results_06.csv")
    intervals = test_intervals(test, pred, final)
    intervals.to_csv(DATA_PROCESSED / "test_intervals_06.csv")
    enforcement_gain(test, pred, results).to_csv(DATA_PROCESSED / "enforcement_gain_06.csv")
    test_predictions(test, pred).to_csv(DATA_PROCESSED / "predictions_test.csv", index=False)
    log(f"forecast: test deviance of the final model = {results.loc[final, 'deviance']:.3f}")

    # stability, assumptions, overfitting, feature engineering
    groups = group_stability(test, pred, final)
    groups.to_csv(DATA_PROCESSED / "group_stability_06.csv", index=False)
    backtest = rolling_backtest(ms, k_best, gbm_best)
    backtest.to_csv(DATA_PROCESSED / "rolling_backtest_06.csv", index=False)
    model, feats, kind = models[final]
    who, thresholds = exposure_sensitivity(table, national, model, feats, kind)
    who.to_csv(DATA_PROCESSED / "exposure_filter_06.csv")
    thresholds.to_csv(DATA_PROCESSED / "exposure_thresholds_06.csv", index=False)
    assumption_checks(train, valid, gbm_best).to_csv(DATA_PROCESSED / "assumption_checks_06.csv", index=False)
    band_backtest(test, pred, [final, "same as last year"]).to_csv(DATA_PROCESSED / "band_backtest_06.csv", index=False)
    overfit, _ = overfitting_check(train, valid, test, k_best, gbm_best)
    overfit.to_csv(DATA_PROCESSED / "overfitting_06.csv", index=False)
    learning_curve(train, valid, gbm_best).to_csv(DATA_PROCESSED / "learning_curve_06.csv")
    feature_ladder(train, valid, test, gbm_best, has_hazard).to_csv(DATA_PROCESSED / "feature_ladder_06.csv", index=False)
    accept = acceptance_checks(results, intervals, overfit, groups, decile_table(test, pred[final]), backtest, final,
                               generic_label(final))
    accept.to_csv(DATA_PROCESSED / "acceptance_06.csv", index=False)
    log(f"forecast: acceptance criteria passed {int(accept['passed'].sum())} of {len(accept)}")

    # final model, 2026 forecast, export
    final_model, feats, kind = fit_final(ms, models, final)
    fc, latest, cuts = forecast(table, national, final_model, feats, kind)
    fc.to_csv(DATA_PROCESSED / "predictions_2026.csv", index=False)
    save_model(final_model)
    log(f"forecast: {len(fc):,} mines forecast for {FORECAST_YEAR}; model saved to models/next_year_gbm.joblib")

    # robustness checks requested in the Dec 2026 TA feedback (src/robustness.py)
    from src import robustness as R
    R.run_all(table, national, ms, train, valid, test, k_best, gbm_best, final_model, feats, latest, log=log)


if __name__ == "__main__":
    run()
