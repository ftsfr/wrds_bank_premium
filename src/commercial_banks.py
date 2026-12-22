"""
Keep only the U.S. commercial banks of wrds_call_research.

Rule from the paper: Drechsler, Savov and Schnabl (2017, QJE, p. 1839) use the Call
Reports of "all U.S. commercial banks". The WRDS table holds more than that:

- rcon9804 = 20: U.S. branches and agencies of foreign banks (form FFIEC 002).
- rcon9804 = 30: Edge and agreement corporations (form FR 2886b). They are subsidiaries
  of banks whose consolidated assets are in the table too, so they count twice.
- rssd9048 (charter type) other than 200: savings banks, savings associations,
  cooperative banks, industrial banks, non-deposit trust companies and others.

The codes are defined in the Federal Reserve's MDRM, items RCON9804 and RSSD9048. Charter
type 0 is "not available or not applicable (for branches)": it is not commercial and is not
filled. See README.md.

The charter type is missing for about 10% of the rows, all from 2001 on and mostly small
commercial banks, so "rssd9048 == 200" alone would lose half of the banks in some years.
See fill_charter_type and commercial_bank_mask.
"""

import pandas as pd

COMMERCIAL_BANK = 200
FOREIGN_BRANCH_FORM = 20
EDGE_CORPORATION_FORM = 30

# From this report date savings institutions file Call Reports, no longer Thrift Financial
# Reports (FDIC Quarterly Banking Profile, 2012Q4, footnote to Table II-A).
THRIFTS_FILE_CALL_REPORTS = pd.Timestamp("2012-03-31")

COLUMNS_NEEDED = ["rssd9001", "date", "rcon9804", "rssd9048"]


def fill_charter_type(df: pd.DataFrame) -> pd.Series:
    """
    Charter type of each row, with gaps filled from the bank's own other quarters.

    The last known earlier value is used, or the first later one if there is none. A bank
    whose charter type is never reported stays missing.
    """
    ordered = df.sort_values(["rssd9001", "date"])
    filled = ordered.groupby("rssd9001")["rssd9048"].ffill()
    filled = filled.groupby(ordered["rssd9001"]).bfill()
    return filled.reindex(df.index)


def commercial_bank_mask(df: pd.DataFrame) -> pd.Series:
    """
    True for the rows of commercial banks. df needs COLUMNS_NEEDED, a unique index, and all
    the quarters of each bank (the fill and the first quarter depend on them).

    Banks whose charter type is never reported are kept, unless they first appear when
    savings institutions moved to the Call Report or later: most of those are savings
    institutions.
    """
    ordinary_form = ~df["rcon9804"].isin([FOREIGN_BRANCH_FORM, EDGE_CORPORATION_FORM])
    charter = fill_charter_type(df)
    first_date = df.groupby("rssd9001")["date"].transform("min")
    commercial = charter.eq(COMMERCIAL_BANK).fillna(False).astype(bool)
    never_typed_bank = charter.isna() & (first_date < THRIFTS_FILE_CALL_REPORTS)
    return ordinary_form & (commercial | never_typed_bank)
