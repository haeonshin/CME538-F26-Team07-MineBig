"""Project-wide settings used by the pipeline (run_pipeline.py) and the modules in src/.

Change a value here and every stage that uses it picks it up, so notebooks and modules cannot drift apart.
"""
from src.msha import PROJECT_ROOT, DATA_RAW, DATA_PROCESSED, FIGURES

DATA_EXTERNAL = PROJECT_ROOT / "data" / "external"
MODELS = PROJECT_ROOT / "models"
REPORTS = PROJECT_ROOT / "reports"
NOTEBOOKS = PROJECT_ROOT / "notebooks"

# ----- Next-year model (notebook 06) -----
SEED = 538
MIN_HOURS = 20_000                     # model set: at least this many hours in year t and t+1 (notebook 04)
FIRST_T = 2002                         # first year t with two previous years of data
TRAIN_END, VALID_END = 2016, 2020      # t <= 2016 train, 2017-2020 validation, 2021-2024 test
FORECAST_YEAR = 2026                   # forecast made from year t = 2025
K_GRID = [20_000, 50_000, 100_000, 200_000, 400_000, 800_000]   # credibility-blend K candidates (hours)
N_BOOTSTRAP = 300                      # mine resamples for the enforcement-gain interval
BAND_SHARES = {"High": 0.10, "Elevated": 0.20}                   # top 10% High, next 20% Elevated
LEARNING_CURVE_TREES = 1000            # overfitting check: trees grown with early stopping off
N_BOOTSTRAP_CI = 1000                  # mine resamples for the confidence intervals on test scores (Section 9, 12)
SIZE_BINS = [20_000, 50_000, 200_000, 1_000_000, float("inf")]   # hours in year t, for the stability check
SIZE_LABELS = ["20k–50k hours", "50k–200k hours", "200k–1M hours", "1M+ hours"]
EXPOSURE_THRESHOLDS = [1_000, 5_000, 10_000, 20_000, 50_000]     # hours in t+1, for the exposure-filter check

# Robustness checks added after the Dec 2026 TA feedback (notebook 06, Part B; src/robustness.py)
TUNING_GRID = dict(learning_rate=[0.03, 0.05, 0.1], max_leaf_nodes=[7, 15, 31, 63], min_samples_leaf=[50, 200, 800])
TUNING_MAX_TREES = 1000                # early stopping decides the number of trees for every grid point
L2_VALUES = [0, 1, 10, 100]            # extra check: L2 penalty on leaf values (with weights rescaled to mean 1)
GLM_ALPHAS = [1e-4, 1e-3, 1e-2, 0.03, 0.1, 0.3, 1.0]   # Poisson regression penalty strengths (chosen on validation)
CV_FOLDS = 5                           # folds for the random-row and grouped-by-mine comparisons
MIN_STATE_ROWS = 1_000                 # states with fewer model-set rows are pooled into one "other states" group
REHEARSAL_YEAR = 2024                  # dress rehearsal: fit on t <= 2023, predict t = 2024 (outcomes in 2025)
N_SHUFFLE = 5                          # target-shuffle (leakage) test repeats
N_BOOT_FORECAST = 25                   # mine-bootstrap refits for the 2026 forecast intervals
N_BOOT_GAIN = 300                      # mine resamples for the feature-candidate gain intervals
N_BOOT_CI_REHEARSAL = 1000             # mine resamples for the dress-rehearsal score intervals
N_SEEDS = 10                           # random seeds for the seed-stability check

# Acceptance criteria for the final next-year model (notebook 06, Section 5a). Written down on Nov 26, 2026, after the
# D2/D3 feedback; earlier versions of the notebook had already shown test results, so this is a documented check
# rather than a blind pre-registration.
ACCEPTANCE = dict(
    min_gain_vs_last_year=0.50,        # test deviance at least 50% lower than "same as last year" (proposal baseline)
    level_range=(0.90, 1.10),          # overall predicted level within ±10% of the actual pooled rate
    max_decile_error=0.20,             # every tenth of predictions within ±20% of its actual pooled rate
    max_valid_test_gap=0.03,           # D² on validation and test years within 3 points (models fitted on 2002-2016)
    max_train_valid_gap=0.10,          # D² drop from training to validation years at most 10 points
    min_top10_lift=2.0,                # the 10% highest-predicted mines have at least twice the overall rate
)

# ----- Interactive map (notebook 07) -----
MAP_RECENT_YEARS = range(2021, 2026)
MIN_STATE_YEAR_HOURS = 1_000_000
MIN_COUNTY_HOURS = 500_000
MIN_MINE_HOURS = 100_000
