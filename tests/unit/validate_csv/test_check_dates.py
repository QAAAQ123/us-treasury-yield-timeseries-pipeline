import pandas as pd
import pytest

from validate_csv import _check_dates


def _make_df(*days):
    return pd.DataFrame({"date": pd.to_datetime(list(days))})


def test_unique_ascending_dates_pass():
    """날짜가 중복 없이 오름차순이면 통과한다"""
    assert _check_dates(_make_df("2026-01-01", "2026-01-02")) is None


@pytest.mark.parametrize(
    ("days", "message"),
    [
        (("2026-01-01", None), "비어"),
        (("2026-01-01", "2026-01-01"), "중복.*2026-01-01"),
        (("2026-01-02", "2026-01-01"), "오름차순"),
    ],
)
def test_invalid_dates_raise_value_error(days, message):
    """날짜가 비었거나, 중복되거나, 순서가 어긋나면 ValueError가 난다"""
    with pytest.raises(ValueError, match=message):
        _check_dates(_make_df(*days))
