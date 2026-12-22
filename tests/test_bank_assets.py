"""Tests with invented numbers only. Run with: pytest tests"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

import create_aggregated_assets as agg
import create_ftsfr_datasets as fmt

NAN = np.nan


def raw(*rows):
    """Rows of (rssd9001, date, rcon9804, rssd9048, assets)."""
    df = pd.DataFrame(rows, columns=["rssd9001", "date", "rcon9804", "rssd9048", "assets"])
    return df.assign(
        date=pd.to_datetime(df["date"]),
        rssd9001=df["rssd9001"].astype(float),
        rcon9804=df["rcon9804"].astype("Int64"),  # nullable integers, as in the WRDS table
        rssd9048=df["rssd9048"].astype("Int64"),
    )


def format_(df, tmp_path, monkeypatch):
    """Run the script itself on an invented table."""
    monkeypatch.setattr(fmt, "DATA_DIR", tmp_path)
    df.to_parquet(tmp_path / "wrds_call_research.parquet")
    fmt.main()
    return pd.read_parquet(tmp_path / "ftsfr_bank_total_assets.parquet")


def aggregate(sizes_by_date, tmp_path, monkeypatch):
    """Run the aggregation script. sizes_by_date is {date: {rssd: assets}}."""
    monkeypatch.setattr(agg, "DATA_DIR", tmp_path)
    rows = [(f"{float(i)}", d, float(a)) for d, s in sizes_by_date.items() for i, a in s.items()]
    df = pd.DataFrame(rows, columns=["unique_id", "ds", "y"])
    df["ds"] = pd.to_datetime(df["ds"])
    df.to_parquet(tmp_path / "ftsfr_bank_total_assets.parquet")
    agg.create_aggregated_assets()
    out = []
    for kind in ["ew", "vw"]:
        x = pd.read_parquet(tmp_path / f"ftsfr_bank_total_assets_{kind}_quartile.parquet")
        x["unique_id"] = x["unique_id"].astype(str)
        out.append(x.pivot(index="ds", columns="unique_id", values="y"))
    return out


def test_only_commercial_banks_and_no_nested_edge_corporation(tmp_path, monkeypatch):
    d = "2005-03-31"
    df = raw(
        (1, d, 51, 200, 1000),  # bank, consolidates filer 2
        (2, d, 30, 400, 300),  # Edge corporation of bank 1
        (3, d, 20, 0, 400),  # branch of a foreign bank
        (4, d, 20, NAN, 400),  # the same, without a charter type
        (9, d, 30, NAN, 300),  # Edge corporation without a charter type
        (5, d, 41, 300, 50),  # savings bank
        (6, d, 41, 340, 60),  # industrial bank
        (7, d, 41, 200, 0),  # nothing reported
        (8, d, 41, 200, NAN),
    )
    out = format_(df, tmp_path, monkeypatch)
    assert out["unique_id"].tolist() == ["1.0"]
    assert out["y"].tolist() == [1000]


def test_missing_charter_type_is_filled_in_both_directions(tmp_path, monkeypatch):
    dates = ["2005-03-31", "2005-06-30", "2005-09-30", "2005-12-31"]
    charters = {
        1: [NAN, 200, NAN, NAN],  # commercial throughout
        2: [NAN, 300, NAN, NAN],  # savings bank throughout
        3: [200, NAN, 300, NAN],  # becomes a savings bank: the earlier value comes first
    }
    rows = [(b, d, 41, c, 10) for b, cs in charters.items() for d, c in zip(dates, cs)]
    df = raw(*rows).iloc[::-1]  # the order of the rows must not matter
    out = format_(df, tmp_path, monkeypatch)
    kept = {k: g["ds"].dt.strftime("%Y-%m-%d").tolist() for k, g in out.groupby("unique_id")}
    assert kept == {"1.0": dates, "3.0": dates[:2]}


def test_banks_without_any_charter_type_are_kept_if_first_seen_before_2012(tmp_path, monkeypatch):
    df = raw(
        (1, "2011-12-31", 41, NAN, 10),
        (1, "2012-03-31", 41, NAN, 11),
        (2, "2012-03-31", 41, NAN, 20),  # savings institutions start to file
        (3, "2012-03-31", 41, 200, 30),  # a known commercial bank may enter at any time
    )
    out = format_(df, tmp_path, monkeypatch)
    assert out["unique_id"].tolist() == ["1.0", "1.0", "3.0"]


def test_quartiles_follow_the_assets_of_the_quarter(tmp_path, monkeypatch):
    # Bank 1 starts as the smallest and ends as the largest
    first = {1: 1, 2: 2, 3: 3, 4: 4}
    last = {1: 400, 2: 2, 3: 3, 4: 4}
    ew, _ = aggregate({"2000-03-31": first, "2000-06-30": last}, tmp_path, monkeypatch)
    assert ew.loc["2000-03-31"].tolist() == [1, 2, 3, 4]
    assert ew.loc["2000-06-30"].tolist() == [2, 3, 4, 400]


def test_value_weight_mean_uses_the_assets_of_the_quarter(tmp_path, monkeypatch):
    # Shares: 1 + 3 of 16, then one bank of 4 each. The bank sizes change between quarters
    first = {1: 3, 2: 1, 3: 4, 4: 4, 5: 4}
    last = {1: 1, 2: 3, 3: 4, 4: 4, 5: 4}
    _, vw = aggregate({"2000-03-31": first, "2000-06-30": last}, tmp_path, monkeypatch)
    q1 = (1 * 1 + 3 * 3) / 4
    assert vw.loc["2000-03-31"].tolist() == pytest.approx([q1, 4, 4, 4])
    assert vw.loc["2000-06-30"].tolist() == pytest.approx([q1, 4, 4, 4])


def quartiles(sizes, assign):
    df = pd.DataFrame({"unique_id": [f"{float(i)}" for i in sizes], "y": list(sizes.values())})
    df["ds"] = pd.Timestamp("2000-03-31")
    out = assign(df)
    return dict(zip(out["unique_id"], out["quartile"].astype(str)))


def test_ties_are_broken_by_the_number_of_the_rssd_id():
    # As text, "10.0" would come before "9.0"
    q = quartiles({10: 5, 9: 5, 100: 5, 8: 5}, agg.assign_ew_quartiles)
    assert [q[k] for k in ["8.0", "9.0", "10.0", "100.0"]] == agg.EW_LABELS


def test_equal_weight_groups_have_the_same_number_of_banks():
    q = quartiles({i: i for i in range(1, 11)}, agg.assign_ew_quartiles)
    sizes = pd.Series(q).value_counts()
    assert sizes.sum() == 10 and sizes.max() - sizes.min() <= 1


def test_a_bank_that_straddles_a_boundary_goes_to_the_higher_quartile():
    # Cumulative shares: 20%, 40%, 60%, 80%, 100%
    q = quartiles({1: 20, 2: 20, 3: 20, 4: 20, 5: 20}, agg.assign_vw_quartiles)
    assert list(q.values()) == [*agg.VW_LABELS, "Q4_large_vw"]
