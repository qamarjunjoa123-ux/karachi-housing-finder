"""
Take-Home Exercise Starter: Pure Pandas + NumPy + SQLite service
================================================================
Fill in each `# TODO` below using the hints, then verify with:
  pytest -v week2/day2/04_takehome_karachi_housing/tests/test_housing.py
"""

import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

# Use this mapping in Task 1 to standardize messy raw neighborhood strings
AREA_MAP = {
    "dha phase 6": "DHA Phase 6",
    "dha-6": "DHA Phase 6",
    "clifton": "Clifton",
    "pechs": "PECHS",
    "gulshan-e-iqbal": "Gulshan-e-Iqbal",
    "gulshan": "Gulshan-e-Iqbal",
    "north nazimabad": "North Nazimabad",
    "bahria town": "Bahria Town",
}

MATCH_FEATURE_COLS = ["bedrooms", "sqft", "price_crore"]


def run_housing_etl(
    areas_df: pd.DataFrame,
    raw_listings_df: pd.DataFrame,
    db_path: Path,
) -> tuple[pd.DataFrame, dict]:
    """
    Task 1: Build a repeatable (idempotent) ETL pipeline.
      - Input:  untouched areas_df (6 rows) and raw_listings_df (23 rows)
      - Output: (clean_df with 20 rows, report dict) + SQLite DB + quality_report.json
    """
    clean = raw_listings_df.copy()
    report = {"raw_listings": int(len(clean))}

    before = len(clean)
    clean = clean.drop_duplicates(subset=["listing_id"], keep="first").copy()
    report["duplicates_removed"] = int(before - len(clean))

    clean["area_name"] = (
        clean["area_raw"].astype("string").str.strip().str.lower().map(AREA_MAP)
    )
    area_lookup = dict(zip(areas_df["area_name"], areas_df["area_id"]))
    clean["area_id"] = clean["area_name"].map(area_lookup)

    # Remove invalid prices first; calculate IQR only from plausible positive prices.
    before = len(clean)
    clean = clean.loc[clean["price_crore"] > 0].copy()
    report["negative_prices_dropped"] = int(before - len(clean))

    q1 = float(clean["price_crore"].quantile(0.25))
    q3 = float(clean["price_crore"].quantile(0.75))
    iqr = q3 - q1
    upper_limit = q3 + 1.5 * iqr
    before = len(clean)
    clean = clean.loc[clean["price_crore"] <= upper_limit].copy()
    report["outlier_prices_dropped"] = int(before - len(clean))
    report["price_outlier_upper_limit_crore"] = round(float(upper_limit), 4)

    report["missing_year_built_kept"] = int(clean["year_built"].isna().sum())
    columns = [
        "listing_id", "title", "area_id", "area_name", "bedrooms", "baths",
        "sqft", "price_crore", "year_built",
    ]
    clean = clean[columns].reset_index(drop=True)
    report["clean_listings"] = int(len(clean))

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        areas_df.to_sql("areas", conn, if_exists="replace", index=False)
        clean.to_sql("listings", conn, if_exists="replace", index=False)

    with (db_path.parent / "quality_report.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return clean, report

def query_all_listings(db_path: Path) -> pd.DataFrame:
    """Task 2a: Return all clean listings joined with neighborhood `zone` from SQLite."""
    sql = """
        SELECT l.listing_id, l.title, a.area_name, a.zone, l.bedrooms,
               l.baths, l.sqft, l.price_crore, l.year_built
        FROM listings AS l
        INNER JOIN areas AS a ON l.area_id = a.area_id
        ORDER BY l.listing_id ASC
    """
    with sqlite3.connect(db_path) as conn:
        result = pd.read_sql_query(sql, conn)
    result["price_per_sqft_pkr"] = result["price_crore"] * 10_000_000 / result["sqft"]
    return result

def query_area_summary(db_path: Path, min_listings: int = 1) -> pd.DataFrame:
    """Task 2b: INNER JOIN + GROUP BY + parameterized HAVING COUNT(l.listing_id) >= ?."""
    sql = """
        SELECT a.area_name, a.zone, COUNT(l.listing_id) AS listing_count,
               ROUND(AVG(l.price_crore), 2) AS avg_price_crore,
               ROUND(AVG(l.sqft), 0) AS avg_sqft
        FROM listings AS l
        INNER JOIN areas AS a ON l.area_id = a.area_id
        GROUP BY a.area_name, a.zone
        HAVING COUNT(l.listing_id) >= ?
        ORDER BY avg_price_crore DESC
    """
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=(min_listings,))

def query_empty_areas(db_path: Path) -> pd.DataFrame:
    """Task 2c: LEFT JOIN + WHERE l.listing_id IS NULL to find areas with zero listings."""
    sql = """
        SELECT a.area_id, a.area_name, a.zone
        FROM areas AS a
        LEFT JOIN listings AS l ON a.area_id = l.area_id
        WHERE l.listing_id IS NULL
        ORDER BY a.area_name ASC
    """
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn)

def find_similar_homes(
    listings_df: pd.DataFrame,
    target_bedrooms: int,
    target_sqft: int,
    target_price_crore: float,
    top_n: int = 5,
) -> pd.DataFrame:
    """
    Task 3: Rank the closest matching Karachi homes by [bedrooms, sqft, price_crore].
    Uses min-max scaling (0..1) + Euclidean distance (`np.linalg.norm(home_vec - target_vec)`).
    """
    if listings_df.empty:
        return listings_df.assign(match_pct=pd.Series(dtype=float))
    if top_n <= 0:
        return listings_df.head(0).assign(match_pct=pd.Series(dtype=float))

    raw_matrix = listings_df[MATCH_FEATURE_COLS].to_numpy(dtype=np.float64)
    col_min = raw_matrix.min(axis=0)
    col_max = raw_matrix.max(axis=0)
    safe_span = np.where(col_max - col_min == 0, 1.0, col_max - col_min)
    norm_matrix = (raw_matrix - col_min) / safe_span

    target_raw = np.array(
        [float(target_bedrooms), float(target_sqft), float(target_price_crore)],
        dtype=np.float64,
    )
    target_norm = (target_raw - col_min) / safe_span
    max_dist = float(np.sqrt(len(MATCH_FEATURE_COLS)))
    distances = np.linalg.norm(norm_matrix - target_norm, axis=1)
    match_scores = np.round(np.maximum(0.0, 1.0 - distances / max_dist) * 100, 1)

    ranked = listings_df.copy()
    ranked["match_pct"] = match_scores
    return ranked.sort_values(
        ["match_pct", "listing_id"], ascending=[False, True]
    ).head(top_n).reset_index(drop=True)
