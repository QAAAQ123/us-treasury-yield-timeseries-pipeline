import pandas as pd
import pytest

from constants import YIELD_DTYPES
from validate_csv import _read_csv


@pytest.fixture
def csv_path(tmp_path):
    return tmp_path / "test.csv"


def test_valid_csv_returns_dataframe(csv_path):
    """날짜는 datetime, 빈 금리는 결측으로 읽는다"""
    csv_path.write_text("date,yield_1m\n2026-01-01,1.5\n2026-01-02,\n")

    df = _read_csv(csv_path, YIELD_DTYPES)

    assert df["date"].tolist() == [
        pd.Timestamp("2026-01-01"),
        pd.Timestamp("2026-01-02"),
    ]
    assert df["yield_1m"].isna().tolist() == [False, True]


@pytest.mark.parametrize(
    "content",
    [
        "",
        "yield_1m\n1.5\n",
        "date,yield_1m\n2026-01-01,1.5\nabc,1.5\n",
        "date,yield_1m\n2026-01-01,abc\n",
        "date,yield_1m\n",
    ],
)
def test_unreadable_csv_raises_value_error(csv_path, content):
    """읽을 수 없거나 데이터 행이 없으면 ValueError가 난다"""
    csv_path.write_text(content)

    with pytest.raises(ValueError):
        _read_csv(csv_path, YIELD_DTYPES)
