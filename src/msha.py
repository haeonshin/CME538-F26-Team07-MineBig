"""Shared helpers for loading MSHA Open Government Data files.

Every notebook should load raw MSHA files through `load_msha()` so that the
same cleaning rules are applied everywhere (proposal Sections 5.3 and 6.1).

Usage from a notebook in notebooks/:

    import sys; sys.path.append("..")
    from src.msha import load_msha, ELIGIBLE_CODES

    accidents = load_msha("Accidents.txt")
    hours = load_msha("MinesProdQuarterly.txt",
                      usecols=["MINE_ID", "CAL_YR", "HOURS_WORKED"])
"""
from pathlib import Path

import numpy as np
import pandas as pd

# Folder that holds the unzipped raw files (relative to the project root).
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
FIGURES = PROJECT_ROOT / "figures"

# MSHA does not always leave missing values blank. These codes mean "missing".
MISSING_CODES = ["?", "NULL", "NO VALUE FOUND", "No Value Found", ""]

# Degree-of-injury codes kept as eligible employee injuries (proposal 6.3).
ELIGIBLE_CODES = ["01", "02", "03", "04", "05", "06"]
SERIOUS_CODES = ["01", "02"]            # fatality or permanent disability
LOST_TIME_CODES = ["01", "02", "03", "04"]  # serious + days away from work

# Subunit 99 = office workers at the mine site. Excluded from both injury
# counts and hours so the numerator and denominator cover the same work.
OFFICE_SUBUNIT = "99"

# Columns that are numbers in each file. Everything else stays as text so that
# IDs such as MINE_ID = "0100003" keep their leading zeros.
NUMERIC_COLUMNS = {
    "CAL_YR", "CAL_QTR", "FISCAL_YR", "FISCAL_QTR",
    "TOT_EXPER", "MINE_EXPER", "JOB_EXPER", "NO_INJURIES",
    "DAYS_LOST", "DAYS_RESTRICT", "SCHEDULE_CHARGE",
    "AVG_EMPLOYEE_CNT", "HOURS_WORKED", "COAL_PRODUCTION",
}


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Strip spaces, turn MSHA missing codes into NaN, convert numeric columns."""
    for col in df.columns:
        if col in NUMERIC_COLUMNS:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        else:
            df[col] = df[col].str.strip().replace(MISSING_CODES, np.nan)
    return df


def load_msha(filename, usecols=None, chunksize=None, data_dir=DATA_RAW):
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
    """
    reader = pd.read_csv(
        Path(data_dir) / filename,
        sep="|",
        encoding="latin1",
        dtype=str,
        usecols=usecols,
        chunksize=chunksize,
    )
    if chunksize is None:
        return _clean(reader)
    return (_clean(chunk) for chunk in reader)


def injury_rate(injuries, hours):
    """Injuries per 200,000 employee-hours (about 100 full-time workers for a year)."""
    return injuries * 200_000 / hours
