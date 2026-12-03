import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analysis import pct_within, tidy, to_quarter  # noqa: E402
from make_sample_data import make_sample  # noqa: E402


def test_to_quarter_handles_month_and_quarter():
    assert to_quarter("2023Q1") == "2023Q1"
    assert to_quarter(202305) == "2023Q2"
    assert to_quarter("2023-12") == "2023Q4"


def test_tidy_creates_both_standards():
    df = tidy(make_sample(2020, 2020))
    assert set(df["Standard"]) == {"31-day", "62-day"}
    assert df["Board"].notna().all()


def test_tidy_drops_non_board_rows():
    raw = make_sample(2020, 2020).head(3).copy()
    raw.loc[0, "HB"] = "S92000003"  # Scotland total, not a board
    assert len(tidy(raw)) == 2 * 2  # 2 rows left x 2 standards


def test_pct_within_uses_summed_counts():
    df = pd.DataFrame({
        "Board": ["A", "A"], "Eligible": [100, 10], "WithinTarget": [90, 10],
    })
    result = pct_within(df, ["Board"])
    # (90 + 10) / 110 = 90.9%, not the average of 90% and 100%
    assert result.loc[0, "PctWithinTarget"] == pytest.approx(90.9)
    assert not result.loc[0, "MetTarget"]
