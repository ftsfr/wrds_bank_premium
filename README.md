# WRDS Bank Regulatory Premium

WRDS Bank Regulatory Premium database tables including call reports, CRSP linkage, and LEI data.

## Overview

This pipeline pulls key tables from the WRDS Bank Regulatory Premium database, which provides comprehensive bank regulatory data.

## Tables Pulled

| Table | Description |
|-------|-------------|
| wrds_struct_rel_ultimate | Ultimate parent structure relationships |
| wrds_call_research | Call report research data (quarterly) |
| wrds_bank_crsp_link | Bank to CRSP stock linkage |
| idrssd_to_lei | RSSD ID to LEI mapping |
| lei_main | Legal Entity Identifier main data |
| lei_legalevents | LEI legal events |
| lei_otherentnames | LEI other entity names |
| lei_successorentity | LEI successor entities |

## Data Sources

- **WRDS Bank Regulatory Premium**: Requires WRDS subscription with Bank Regulatory access

## Outputs

- Individual parquet files for each table
- `ftsfr_bank_total_assets.parquet`: total assets of each U.S. commercial bank and quarter, in thousands of dollars
- `ftsfr_bank_total_assets_ew_quartile.parquet`, `ftsfr_bank_total_assets_vw_quartile.parquet`: mean total assets by size quartile

`unique_id` is the RSSD ID as text with a decimal, for example "852218.0". `y` is the WRDS variable
`assets`, item 2170 of the Call Report: consolidated assets of the bank, not of its holding company.

## Method

### Which filers are banks

The paper uses the Call Reports of "all U.S. commercial banks" (p. 1839). `wrds_call_research` holds
other filers too. `src/commercial_banks.py` applies these rules:

1. Leave out report forms 20 and 30 (`rcon9804`). Form 20 are U.S. branches and agencies of foreign
   banks (FFIEC 002). Form 30 are Edge and agreement corporations (FR 2886b), subsidiaries of banks
   that are in the table with their consolidated assets, so they count twice: the Call Report
   consolidates "all majority-owned Edge and Agreement subsidiaries" (FFIEC 031 and 041
   [General Instructions](https://www.fdic.gov/resources/bankers/call-reports/crinst-031-041/2017/2017-03-generalinst.pdf),
   March 2017, p. 10). The form numbers are defined in the Federal Reserve's
   [MDRM](https://www.federalreserve.gov/apps/mdrm/), item RCON9804.
2. Keep charter type 200, commercial bank (`rssd9048`). The other types are savings banks (300),
   savings and loan associations (310), cooperative banks (320), industrial banks (340), non-deposit
   trust companies (250) and a few more. The codes are defined in the MDRM, item RSSD9048.
   Type 0, "not available or not applicable (for branches)", is left out as well. On other forms than
   20 and 30 it occurs only in 1976-1985, for 294 filers. None of them ever has type 200, and 185 file
   form 20 or 30 in other quarters.
3. The charter type is missing for 10% of the rows, all from 2001 on, mostly small commercial banks.
   Fill it from the bank's own other quarters: the last earlier value, or else the first later one.
4. Keep the banks whose charter type is never reported, except the 182 that first appear in 2012Q1 or
   later (178 of them in 2012Q1 itself). Savings institutions moved from the Thrift Financial Report
   to the Call Report in 2012 (FDIC
   [Quarterly Banking Profile 2012Q4](https://www.fdic.gov/analysis/quarterly-banking-profile/fdic-quarterly/2013-vol7-1/fdic-quarterly-vol7no1.pdf),
   footnote to Table II-A). We assume that these are savings institutions.
5. Leave out rows with missing or zero total assets (3 zero rows remain after rules 1 to 4).

The result compared with the FDIC's number of insured commercial banks at year-end
([2012Q4](https://www.fdic.gov/analysis/quarterly-banking-profile/fdic-quarterly/2013-vol7-1/fdic-quarterly-vol7no1.pdf)
and [2023Q4](https://www.fdic.gov/analysis/quarterly-banking-profile/qbp/2023dec/qbp.pdf) profiles, Table I-A):

| Year-end | FDIC | This pipeline | All filers with assets |
|------|------|------|------|
| 2009 | 6,840 | 6,841 | 7,597 |
| 2010 | 6,530 | 6,539 | 7,267 |
| 2011 | 6,291 | 6,325 | 7,056 |
| 2012 | 6,096 | 6,173 | 7,209 |
| 2019 | 4,518 | 4,525 | 5,441 |
| 2020 | 4,375 | 4,374 | 5,260 |
| 2023 | 4,026 | 4,001 | 4,845 |

Total assets at the end of 2023 are $22.2 trillion here and $22.5 trillion at the FDIC (Table III-A).
For 1994-2013 the mean is $1,047 million and the standard deviation $21,253 million; the paper reports
$1,028 and $21,961 million (Table I, Panel D, for the banks it matches to branch data).

### Size quartiles

The quartile series are this repository's own construction. The paper does not contain them, and no
rule in it applies.

- Each quarter, the banks of that quarter are ranked by their total assets in that quarter (ties by
  RSSD ID). Membership therefore changes: the series follow size groups, not a fixed set of banks.
- Equal-weight: four groups with the same number of banks (the sizes differ by one at most), simple mean.
- Value-weight: four groups with about 25% of the quarter's total assets, mean weighted by the same
  quarter's assets. A bank that straddles a boundary goes to the higher quartile, so the average
  shares of Q1 to Q4 are 24.9%, 24.5%, 23.0% and 27.5% (Q3 is as low as 14.8% and Q4 as high as 35.6%).
- In the value-weight version Q3 has 4 to 84 banks and Q4 has 2 to 15, so these series jump when one
  large bank merges or crosses a boundary (Q3 by up to 70% in a quarter, Q4 by up to 41%). The jump
  is a change of members, not growth of banks.

### What was wrong before December 2026

- Every filer counted as a bank. At the end of 2023 that added $5.8 trillion to $22.2 trillion, of
  which $3.0 trillion were branches of foreign banks, $1.3 trillion Edge corporations and $1.5 trillion
  savings institutions and other charters. Up to 26% of total assets in a quarter did not belong. It
  also created breaks: large Edge corporations in 2001, savings institutions in 2012Q1, and 2012Q4,
  when the raw table lacks most branches of foreign banks.
- 3,058 rows had zero total assets.
- Banks were assigned to a quartile once, by the assets in their first quarter, which compared dollars
  of 1976 with dollars of 2023. The value-weight groups held 41%, 28%, 22% and 10% of assets in 1976Q1
  instead of 25% each, and the "largest banks" had 1 to 6 members, never JPMorgan Chase Bank, Wells Fargo Bank or today's
  Bank of America, N.A. The weights were the assets of the first quarter as well.
- The documentation named the item `bhck2170`, which belongs to holding companies (FR Y-9C).

Effect on the last quarter, 2024Q1, in millions of dollars:

| Series | Q1 | Q2 | Q3 | Q4 |
|------|------|------|------|------|
| Equal-weight, before | 968 | 1,015 | 1,228 | 19,903 |
| Equal-weight, now | 87 | 232 | 530 | 21,761 |
| Value-weight, before | 5,890 | 92,143 | 420,394 | 518,930 |
| Value-weight, now | 17,571 | 271,014 | 1,338,516 | 3,101,873 |

## Tests

`uv run python -m pytest tests` runs on invented numbers and needs no WRDS data.

## Requirements

- WRDS account with Bank Regulatory Premium access
- Python 3.12, which uv installs if it is missing

## Setup

1. Configure WRDS credentials in `~/.pgpass`
2. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). On the first run it installs Python and every
   package, at the versions in `uv.lock`
3. Run pipeline: `uv run doit`

## Academic References

### Primary Paper

- **Drechsler, Savov, and Schnabl (2017)** - "The Deposits Channel of Monetary Policy"
  - Quarterly Journal of Economics
  - Uses the Call Reports of U.S. commercial banks, among other data, to study monetary policy transmission
  - This pipeline uses the same source data and the same definition of a bank. It does not replicate the paper's results

### Key Applications

- Bank balance sheet analysis
- Regulatory capital studies
- LEI data for entity resolution across datasets
