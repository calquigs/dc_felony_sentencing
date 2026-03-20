"""
Load DC felony sentencing data from Open Data DC CSV, with file cache and optional refresh.
"""

from pathlib import Path

import pandas as pd
import requests

# Open Data DC felony sentences CSV (ArcGIS layer 40)
OPEN_DATA_CSV_URL = (
    "https://opendata.dc.gov/api/download/v1/items/f92f4556f26b4737a040fb996eaefca3/csv?layers=40"
)

# Cache path relative to project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = PROJECT_ROOT / "data"
CACHE_PATH = CACHE_DIR / "felony_sentences.csv"

# Columns to keep for display/analysis (exclude GIS/metadata-only)
DISPLAY_COLUMNS = [
    "RID",
    "GENERIC_CASE_ID",
    "GENERIC_OFFENDER_ID",
    "CHARGE_NUMBER",
    "SENTENCE_YEAR",
    "RACE",
    "GENDER",
    "AGE_GROUP",
    "OFFENSE",
    "OFFENSE_TYPE",
    "HOMICIDE_TYPE",
    "OFFENSE_SEVERITY_GROUP",
    "SENTENCE_TYPE",
    "SENTENCE_IMPOSED_MONTHS",
    "SENTENCE_SUSPENDED_MONTHS",
    "SENTENCE_TO_SERVE_MONTHS",
    "SENTENCE_PROBATION_MONTHS",
    "VVCA_AMT",
    "FINE_AMT",
    "RESTITUTION_AMT",
    "FINE_SUSPENDED_AMT",
]

# Numeric columns for type coercion
NUMERIC_COLUMNS = [
    "CHARGE_NUMBER",
    "SENTENCE_YEAR",
    "SENTENCE_IMPOSED_MONTHS",
    "SENTENCE_SUSPENDED_MONTHS",
    "SENTENCE_TO_SERVE_MONTHS",
    "SENTENCE_PROBATION_MONTHS",
    "VVCA_AMT",
    "FINE_AMT",
    "RESTITUTION_AMT",
    "FINE_SUSPENDED_AMT",
]


def _download_csv() -> pd.DataFrame:
    """Download felony sentences CSV from Open Data DC and return as DataFrame."""
    resp = requests.get(OPEN_DATA_CSV_URL, timeout=60)
    resp.raise_for_status()
    return pd.read_csv(pd.io.common.BytesIO(resp.content))


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Select display columns and coerce dtypes."""
    available = [c for c in DISPLAY_COLUMNS if c in df.columns]
    out = df[available].copy()
    for col in NUMERIC_COLUMNS:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    return out


def get_sentencing_df(refresh: bool = False) -> pd.DataFrame:
    """
    Load sentencing DataFrame: use cached CSV if present and refresh=False,
    otherwise download from Open Data DC and optionally save to cache.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    use_cache = CACHE_PATH.exists() and not refresh

    if use_cache:
        df = pd.read_csv(CACHE_PATH)
    else:
        df = _download_csv()
        df = _normalize(df)
        df.to_csv(CACHE_PATH, index=False)

    # If we loaded from cache, still normalize (in case columns changed)
    if use_cache:
        df = _normalize(df)
    return df
