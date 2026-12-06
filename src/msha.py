"""Shared helpers for loading MSHA Open Government Data files.

Every notebook should load raw MSHA files through `load_msha()` so that the
same cleaning rules are applied everywhere (proposal Sections 5.3 and 6.1).

Usage from a notebook in notebooks/:

    import sys; sys.path.append("..")
    from src.msha import load_msha, ELIGIBLE_CODES

    accidents = load_msha("Accidents.txt")
    hours = load_msha("MinesProdQuarterly.txt",
                      usecols=["MINE_ID", "CAL_YR", "HOURS_WORKED"])

Changes in the Oct 2026 review (notebooks 00, 03, 04):
- `unzip_if_needed()`: a raw file that only exists as `<name>.zip` (Violations) is
  extracted automatically the first time `load_msha()` or `check_columns()` asks for it.
- `DEFAULT_NA_TOKENS`: documents the tokens pandas itself turns into NaN *before*
  MISSING_CODES are applied (checked on the 2026 files: only free-text columns
  such as NEAREST_TOWN contain them, so this is harmless).
- `DQLog`: one data-quality logger used by notebooks 00, 03 and 04.
- `concat_categorical()`: memory-safe concatenation of chunked frames.
- Plot style (`set_plot_style`, `COLORS`, `SEQ_CMAP`, `DIV_CMAP`, `save_fig`) so every
  figure in the project uses the same validated, colour-blind-safe palette.

Changes for the unified pipeline (Nov 2026):
- Shared analysis settings (`FIRST_YEAR`, `LAST_FULL_YEAR`, `MODEL_MIN_HOURS`, `SEED`) are defined here once and
  imported by every notebook instead of being re-typed in each one.
- Notebooks 01-08 all use `DQLog`, so `run_pipeline.py` can combine one data-quality log for the whole project.
"""
import csv
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

# Folder that holds the unzipped raw files (relative to the project root).
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
FIGURES = PROJECT_ROOT / "figures"

# MSHA does not always leave missing values blank. These codes mean "missing".
# (Accidents.txt alone has ~1.06M "?" cells and ~1.0M "NO VALUE FOUND" cells.)
MISSING_CODES = ["?", "NULL", "NO VALUE FOUND", "No Value Found", ""]

# pandas converts these to NaN by default while reading (keep_default_na=True).
# Listed so notebook 00 can audit where they occur.
DEFAULT_NA_TOKENS = ["", "#N/A", "#N/A N/A", "#NA", "-1.#IND", "-1.#QNAN", "-NaN", "-nan",
                     "1.#IND", "1.#QNAN", "<NA>", "N/A", "NA", "NULL", "NaN", "None",
                     "n/a", "nan", "null"]

# Degree-of-injury codes kept as eligible employee injuries (proposal 6.3).
ELIGIBLE_CODES = ["01", "02", "03", "04", "05", "06"]
SERIOUS_CODES = ["01", "02"]            # fatality or permanent disability
LOST_TIME_CODES = ["01", "02", "03", "04"]  # serious + days away from work

# Subunit 99 = office workers at the mine site. Excluded from both injury
# counts and hours so the numerator and denominator cover the same work.
OFFICE_SUBUNIT = "99"

# Shared analysis settings: defined once here and imported by every notebook, so the
# whole pipeline uses the same years, threshold and random seed.
FIRST_YEAR, LAST_FULL_YEAR = 2000, 2025     # 2026 is a partial year and is never used for annual figures
MODEL_MIN_HOURS = 20_000                    # model set: mine-years with >= 20,000 hours (about 10 full-time workers)
SEED = 538                                  # random seed for every model and bootstrap

# Columns that are numbers in each file. Everything else stays as text so that
# IDs such as MINE_ID = "0100003" keep their leading zeros.
NUMERIC_COLUMNS = {
    "CAL_YR", "CAL_QTR", "FISCAL_YR", "FISCAL_QTR",
    "TOT_EXPER", "MINE_EXPER", "JOB_EXPER", "NO_INJURIES",
    "DAYS_LOST", "DAYS_RESTRICT", "SCHEDULE_CHARGE",
    "AVG_EMPLOYEE_CNT", "HOURS_WORKED", "COAL_PRODUCTION",
    # Inspections and Violations files (added for notebooks 03-04)
    # The real Inspections header uses SUM(...) names, which differ from MSHA's definition file.
    "NBR_INSPECTOR", "SUM(TOTAL_INSP_HOURS)", "SUM(TOTAL_ON_SITE_HOURS)",
    "SUM(TOTAL_INSP_HRS_SPVR_TRAINEE)", "SUM(TOTAL_ON_SITE_HRS_SPVR_TRAINEE)",
    "NO_AFFECTED", "PROPOSED_PENALTY",
    # Clock times (hhmm). Invalid values such as 9999 are handled by clean_hhmm().
    "ACCIDENT_TIME", "SHIFT_BEGIN_TIME",
}


# --------------------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------------------
def unzip_if_needed(filename, data_dir=DATA_RAW):
    """Return the path of a raw file, extracting it from `<stem>.zip` if only the zip exists."""
    path = Path(data_dir) / filename
    if path.exists():
        return path
    archive = path.with_suffix(".zip")
    if not archive.exists():
        raise FileNotFoundError(f"Neither {path.name} nor {archive.name} found in {path.parent}")
    with zipfile.ZipFile(archive) as zf:
        member = next((m for m in zf.namelist() if Path(m).name == filename), None)
        if member is None:
            raise FileNotFoundError(f"{archive.name} does not contain {filename}: {zf.namelist()}")
        print(f"Extracting {filename} from {archive.name} ...")
        zf.extract(member, path.parent)
        extracted = path.parent / member
        if extracted != path:            # zip stored it inside a sub-folder
            extracted.replace(path)
    return path


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Strip spaces, turn MSHA missing codes into NaN, convert numeric columns."""
    for col in df.columns:
        if col in NUMERIC_COLUMNS:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        else:
            df[col] = df[col].str.strip().replace(MISSING_CODES, np.nan)
    return df


def load_msha(filename, usecols=None, chunksize=None, data_dir=DATA_RAW, literal=False):
    """Load one pipe-delimited MSHA file with the project's cleaning rules.

    Parameters
    ----------
    filename : str
        File name inside data/raw, e.g. "Accidents.txt".
    usecols : list of str, optional
        Only read these columns. Strongly recommended for the large
        Inspections and Violations files.
    chunksize : int, optional
        If given, return an iterator of cleaned chunks instead of one
        DataFrame (use for Violations.txt, which is about 1.4 GB).
    literal : bool, default False
        If True, treat the file as literal pipe-delimited text and ignore
        quote characters. The MSHA files wrap text fields in double quotes, so with
        literal=True those quote marks stay in the values. Use it ONLY to compare
        row counts: the count should be the same with literal=False and literal=True
        (if not, a stray quote in a free-text field is swallowing rows).
    """
    reader = pd.read_csv(
        unzip_if_needed(filename, data_dir),
        sep="|",
        encoding="latin1",
        dtype=str,
        usecols=usecols,
        chunksize=chunksize,
        quoting=csv.QUOTE_NONE if literal else csv.QUOTE_MINIMAL,
    )
    if chunksize is None:
        return _clean(reader)
    return (_clean(chunk) for chunk in reader)


def check_columns(filename, wanted, data_dir=DATA_RAW):
    """Stop early, with a clear message, if the file header lacks columns we plan to read.

    The real MSHA headers sometimes differ from the definition files (for example the
    Inspections hours columns are called SUM(TOTAL_INSP_HOURS)), so check before a long load.
    """
    header = pd.read_csv(unzip_if_needed(filename, data_dir), sep="|", encoding="latin1", nrows=0)
    header.columns = header.columns.str.strip()
    missing = [c for c in wanted if c not in header.columns]
    if missing:
        raise KeyError(f"{filename} has no column(s) {missing}.\nColumns found: {list(header.columns)}")
    print(f"{filename}: all {len(wanted)} requested columns found")
    return list(header.columns)


def concat_categorical(parts):
    """Concatenate chunk DataFrames whose category columns have different category sets.

    A plain pd.concat silently turns such columns back into (large) text columns.
    """
    from pandas.api.types import union_categoricals
    out = {}
    for col in parts[0].columns:
        if isinstance(parts[0][col].dtype, pd.CategoricalDtype):
            # Normalise category dtypes first: a chunk where a column is entirely empty gets
            # float/object categories, which union_categoricals refuses to combine with text ones.
            cols = []
            for p in parts:
                c = p[col]
                cats = c.cat.categories
                if len(cats) == 0:
                    c = c.astype(pd.CategoricalDtype(pd.Index([], dtype=object)))
                elif cats.dtype != object:
                    c = c.cat.rename_categories(pd.Index(cats.astype(str), dtype=object))
                cols.append(c)
            out[col] = pd.Series(union_categoricals(cols))
        else:
            out[col] = pd.concat([p[col] for p in parts], ignore_index=True)
    return pd.DataFrame(out)


# --------------------------------------------------------------------------------------
# Small calculation helpers
# --------------------------------------------------------------------------------------
def injury_rate(injuries, hours):
    """Injuries per 200,000 employee-hours (about 100 full-time workers for a year)."""
    return injuries * 200_000 / hours


def to_date(series: pd.Series) -> pd.Series:
    """Parse MSHA dates (mm/dd/yyyy). Unparseable values become NaT."""
    return pd.to_datetime(series, format="%m/%d/%Y", errors="coerce")


def clean_hhmm(series: pd.Series) -> pd.Series:
    """Turn invalid clock times into NaN.

    MSHA stores times as hhmm numbers (e.g. 1430 = 2:30 pm). The value 9999 is a
    placeholder, and some other values are impossible (hours > 23 or minutes > 59).
    A value of 0 is a valid midnight and is kept.
    """
    hours, minutes = series // 100, series % 100
    valid = (series >= 0) & (hours <= 23) & (minutes <= 59)
    return series.where(valid)


# --------------------------------------------------------------------------------------
# Data-quality log
# --------------------------------------------------------------------------------------
class DQLog:
    """Collects data-quality checks as rows: notebook, table, check, value, expected, status.

    log.check(...)   records a value, optionally compared with an expected value
                     (exact, or within a relative tolerance `rtol`); status is PASS/FAIL/INFO.
    log.frame()      returns the log as a DataFrame; log.save(path) writes it to CSV.
    strict=True makes a FAIL raise immediately (use for checks that must never fail).
    """

    def __init__(self, notebook):
        self.notebook, self.rows = notebook, []

    def check(self, table, check, value, expected=None, rtol=0.0, strict=False):
        if expected is None:
            status = "INFO"
        elif isinstance(value, (int, float, np.number)) and isinstance(expected, (int, float, np.number)):
            ok = abs(value - expected) <= rtol * max(abs(expected), 1e-12) if rtol else value == expected
            status = "PASS" if ok else "FAIL"
        else:
            status = "PASS" if value == expected else "FAIL"
        self.rows.append(dict(notebook=self.notebook, table=table, check=check,
                              value=value, expected=expected, status=status))
        fmt = lambda x: f"{x:,.4g}" if isinstance(x, float) else (f"{x:,}" if isinstance(x, (int, np.integer)) else str(x))
        exp = "" if expected is None else f"   (expected {fmt(expected)})"
        print(f"[{status:4s}] {table}: {check} = {fmt(value)}{exp}")
        if strict and status == "FAIL":
            raise AssertionError(f"{table}: {check} = {value}, expected {expected}")
        return value

    def frame(self):
        return pd.DataFrame(self.rows, columns=["notebook", "table", "check", "value", "expected", "status"])

    def save(self, path):
        df = self.frame()
        df.to_csv(path, index=False)
        return df


# --------------------------------------------------------------------------------------
# Plot style (validated categorical palette; see README / dataviz notes)
# --------------------------------------------------------------------------------------
# Categorical slots, always used in this fixed order. Slots 1-3 pass colour-blind
# separation checks for every pair; slot 3 (aqua) is below 3:1 contrast on white,
# so charts that use it always carry a legend or direct labels.
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
COLORS = {"Coal": PALETTE[0], "Metal/non-metal": PALETTE[1],
          "Surface": PALETTE[0], "Underground": PALETTE[1], "Facility": PALETTE[2]}
SECTOR = {"C": "Coal", "M": "Metal/non-metal"}
INK, INK_2, MUTED, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
SEQ_BLUE = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5",
            "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]


def _cmaps():
    from matplotlib.colors import LinearSegmentedColormap
    seq = LinearSegmentedColormap.from_list("msha_seq", SEQ_BLUE)
    div = LinearSegmentedColormap.from_list("msha_div", ["#104281", "#3987e5", "#f0efec", "#e66767", "#a32424"])
    return seq, div


def set_plot_style():
    """Apply the project figure style (call once per notebook)."""
    import matplotlib as mpl
    import seaborn as sns
    sns.set_theme(style="whitegrid", palette=PALETTE)
    mpl.rcParams.update({
        "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight",
        "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb",
        "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK_2, "axes.titlecolor": INK,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelsize": 10, "xtick.color": MUTED, "ytick.color": MUTED,
        "xtick.labelsize": 9, "ytick.labelsize": 9, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False, "legend.fontsize": 9, "lines.linewidth": 2,
        "font.family": "sans-serif",
    })
    return _cmaps()


SEQ_CMAP, DIV_CMAP = _cmaps()


def save_fig(fig, name):
    """Save a figure as PNG into figures/ (created if needed) and return the path."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / f"{name}.png"
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
    return path


def bar_labels(ax, fmt="{:,.0f}", inside=False, color=INK_2, fontsize=8, **kw):
    """Write the value at the end of every bar in `ax` (horizontal or vertical bars)."""
    for container in ax.containers:
        ax.bar_label(container, labels=[fmt.format(v) if np.isfinite(v) and v != 0 else ""
                                        for v in container.datavalues],
                     label_type="center" if inside else "edge", padding=0 if inside else 3,
                     color=color, fontsize=fontsize, **kw)
