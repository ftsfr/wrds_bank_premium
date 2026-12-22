"""
Create FTSFR-standardized datasets from WRDS Bank Premium data.

Note: This module primarily provides reference/linking tables rather than
time series data, so the FTSFR format (unique_id, ds, y) is applied to
the wrds_call_research table which has a date column.

Only U.S. commercial banks with positive total assets are kept: see commercial_banks.py.
"""

import sys
from pathlib import Path

sys.path.insert(1, "./src/")

import pandas as pd
import chartbook

from commercial_banks import COLUMNS_NEEDED, commercial_bank_mask

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"


def make_bank_total_assets(df: pd.DataFrame) -> pd.DataFrame:
    """Total assets (thousands of dollars) of each commercial bank and quarter."""
    df = df.reset_index(drop=True)
    # Zero total assets means that nothing was reported, not that the bank is empty
    keep = commercial_bank_mask(df) & (df["assets"] > 0)

    df_subset = df.loc[keep, ["rssd9001", "date", "assets"]]
    df_subset = df_subset.rename(columns={
        "rssd9001": "unique_id",
        "date": "ds",
        "assets": "y"
    })

    # Ensure unique_id is string. rssd9001 is a float, so the ids look like "852218.0"
    df_subset["unique_id"] = df_subset["unique_id"].astype(str)

    # Sort and reset index
    return df_subset.sort_values(["unique_id", "ds"]).reset_index(drop=True)


def main():
    """Create FTSFR dataset from wrds_call_research table."""
    print("Loading wrds_call_research...")
    df = pd.read_parquet(
        DATA_DIR / "wrds_call_research.parquet", columns=[*COLUMNS_NEEDED, "assets"]
    )

    print(f"Total rows: {len(df)}")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"Unique filers (rssd9001): {df['rssd9001'].nunique()}")

    # Total assets is the primary metric
    df_subset = make_bank_total_assets(df)

    print(f"\nFTSFR dataset: {len(df_subset)} rows, {df_subset['unique_id'].nunique()} unique banks")

    df_subset.to_parquet(DATA_DIR / "ftsfr_bank_total_assets.parquet")
    print("Saved ftsfr_bank_total_assets.parquet")

    print("\nDone!")


if __name__ == "__main__":
    main()
