"""
Create aggregated total assets datasets by size quartiles.

Two aggregation methods:
1. Equal-weight quartiles (by bank count): Each quartile contains ~25% of banks
2. Value-weight quartiles (by total assets): Each quartile contains ~25% of total banking assets

Every quarter, the banks of that quarter are ranked by their total assets in that quarter
(ties by RSSD ID), so the membership of a quartile changes over time. These series are this
repository's own construction. They are not in Drechsler, Savov and Schnabl (2017).
"""

import sys
sys.path.insert(1, "./src/")

import pandas as pd
import numpy as np
import chartbook

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"

EW_LABELS = ["Q1_small_ew", "Q2_ew", "Q3_ew", "Q4_large_ew"]
VW_LABELS = ["Q1_small_vw", "Q2_vw", "Q3_vw", "Q4_large_vw"]


def sort_by_size(df: pd.DataFrame) -> pd.DataFrame:
    """Sort by quarter, then from the smallest to the largest bank, ties by RSSD ID."""
    return (
        df.assign(rssd=df["unique_id"].astype(float))
        .sort_values(["ds", "y", "rssd"])
        .drop(columns="rssd")
        .reset_index(drop=True)
    )


def assign_ew_quartiles(df: pd.DataFrame) -> pd.DataFrame:
    """
    Assign the banks of each quarter to four groups with the same number of banks
    (the sizes differ by one at most).
    """
    df = sort_by_size(df)
    by_quarter = df.groupby("ds")["y"]
    position = by_quarter.cumcount() * 4 // by_quarter.transform("size")
    df["quartile"] = pd.Categorical.from_codes(position, EW_LABELS, ordered=True)
    return df


def assign_vw_quartiles(df: pd.DataFrame) -> pd.DataFrame:
    """
    Assign the banks of each quarter to four groups with ~25% of that quarter's assets.

    The share is cumulated from the smallest bank. A bank that straddles a boundary goes to
    the higher quartile, so the shares are not exactly 25% and Q4 holds the most.
    """
    df = sort_by_size(df)
    by_quarter = df.groupby("ds")["y"]
    cum_share = by_quarter.cumsum() / by_quarter.transform("sum")
    df["quartile"] = np.select(
        [cum_share <= 0.25, cum_share <= 0.50, cum_share <= 0.75],
        VW_LABELS[:3],
        default=VW_LABELS[3],
    )
    return df


def aggregate_ew(df: pd.DataFrame) -> pd.DataFrame:
    """Mean total assets per equal-weight quartile and quarter."""
    df_agg = (
        assign_ew_quartiles(df)
        .groupby(["ds", "quartile"], observed=True)["y"]
        .mean()
        .reset_index()
        .rename(columns={"quartile": "unique_id"})
    )
    return df_agg.sort_values(["unique_id", "ds"]).reset_index(drop=True)


def aggregate_vw(df: pd.DataFrame) -> pd.DataFrame:
    """Mean total assets per value-weight quartile, weighted by the same quarter's assets."""
    df = assign_vw_quartiles(df)
    df["y_squared"] = df["y"] ** 2
    sums = df.groupby(["ds", "quartile"])[["y", "y_squared"]].sum()
    df_agg = (
        (sums["y_squared"] / sums["y"])
        .astype("float64")
        .reset_index(name="y")
        .rename(columns={"quartile": "unique_id"})
    )
    return df_agg.sort_values(["unique_id", "ds"]).reset_index(drop=True)


def create_aggregated_assets():
    """Create both EW and VW aggregated total assets datasets."""

    # Load FTSFR formatted data
    print("Loading WRDS bank total assets data...")
    df = pd.read_parquet(DATA_DIR / "ftsfr_bank_total_assets.parquet")
    print(f"Total observations: {len(df)}")
    print(f"Unique banks: {df['unique_id'].nunique()}")

    df_ew_agg = aggregate_ew(df)
    print(f"\nEW aggregated dataset: {len(df_ew_agg)} rows")
    print(f"Unique quartiles: {df_ew_agg['unique_id'].unique().tolist()}")

    df_vw_agg = aggregate_vw(df)
    print(f"\nVW aggregated dataset: {len(df_vw_agg)} rows")
    print(f"Unique quartiles: {df_vw_agg['unique_id'].unique().tolist()}")

    # Save datasets
    ew_path = DATA_DIR / "ftsfr_bank_total_assets_ew_quartile.parquet"
    vw_path = DATA_DIR / "ftsfr_bank_total_assets_vw_quartile.parquet"

    df_ew_agg.to_parquet(ew_path)
    df_vw_agg.to_parquet(vw_path)

    print(f"\nSaved: {ew_path}")
    print(f"Saved: {vw_path}")

    return df_ew_agg, df_vw_agg


if __name__ == "__main__":
    create_aggregated_assets()
