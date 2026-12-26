# WRDS Bank Regulatory Premium

Quarterly total assets of US commercial banks, from 1976Q1 to 2024Q1, and the raw tables of the WRDS Bank Regulatory Premium database.

**Replication.** The sample matches Table I, Panel D in Drechsler, Savov and Schnabl (2017): mean bank assets for 1994-2013 are $1,047 million here and $1,028 million in the paper (see the [replication notes](docs_src/replication_notes.md#which-filers-are-banks)).

## What you get

| File in `_data/` | Content |
|---|---|
| `ftsfr_bank_total_assets.parquet` | Total assets of each of 20,845 banks |
| `ftsfr_bank_total_assets_ew_quartile.parquet` | Mean by size, with the same number of banks in each quartile |
| `ftsfr_bank_total_assets_vw_quartile.parquet` | Asset-weighted mean by size, with about the same assets in each quartile |

Columns: `unique_id` (the bank's RSSD ID, for example "852218.0", or the quartile), `ds` (quarter end) and `y` (thousands of dollars).

## Quickstart

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and a WRDS account with Bank Regulatory Premium. Keep your WRDS password in `~/.pgpass`.

```bash
git clone https://github.com/ftsfr/wrds_bank_premium.git
cd wrds_bank_premium
cp .env.example .env
```

Set `WRDS_USERNAME` in `.env`, then pull the data and build everything:

```bash
uv run doit
```

The files are written to `_data/`, and a site with charts and documentation to `docs/index.html`.

### Check that your data match ours

To match the data used on the current version of the FTSFR website, run:

```bash
uv run chartbook lock --check
```

It compares your files with the hashes in `chartbook.lock`. They match if every line has a ✓: `exact match`, or
`rows match through <date>` if your pull has newer rows. A ✗ names the dates that differ, for example because the source
has revised its data.

## Before you use the data

- **Assets are those of the bank,** not of its holding company.
- **Quartiles are formed again each quarter,** so the series follow size groups and not a fixed set of banks.
- **The asset-weighted quartiles jump** when one large bank merges or crosses a boundary: by up to 70% in a quarter for Q3 and 41% for Q4.

## Method

We keep the commercial banks of the call report table, which also holds savings banks, branches of foreign banks and other institutions. The number of banks is close to the FDIC's, for example 4,001 against 4,026 at the end of 2023. The quartiles are our own construction.

## Data sources

**WRDS Bank Regulatory Premium.** The pipeline also saves each table it pulls:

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

## References

- Drechsler, I., A. Savov, and P. Schnabl (2017). "The Deposits Channel of Monetary Policy." *Quarterly Journal of Economics* 132(4), 1819-1876.

## More

- [Replication notes](docs_src/replication_notes.md): the method in detail, comparisons with the papers, and limits of the data
- [Changelog](CHANGELOG.md): changes to the data
