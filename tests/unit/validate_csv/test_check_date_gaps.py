import pandas as pd
import pytest

from validate_csv import _check_date_gaps


def _make_df(*days):
    return pd.DataFrame({"date": pd.to_datetime(list(days))})


def test_consecutive_dates_pass():
    """주말을 포함해 달력 날짜가 이어지면 통과한다"""
    df = _make_df("2026-01-02", "2026-01-03", "2026-01-04", "2026-01-05")

    assert _check_date_gaps(df) is None


def test_missing_dates_raise_value_error_with_dates():
    """빠진 날짜가 있으면 건수와 날짜가 담긴 ValueError가 난다"""
    df = _make_df("2026-01-01", "2026-01-03", "2026-01-05")

    with pytest.raises(ValueError, match="2건.*2026-01-02.*2026-01-04"):
        _check_date_gaps(df)


def test_many_missing_dates_show_first_ten():
    """빠진 날짜가 많으면 전체 건수와 앞의 10개만 알린다"""
    df = _make_df("2026-01-01", "2026-01-31")

    with pytest.raises(ValueError, match="29건") as error:
        _check_date_gaps(df)

    assert "2026-01-11" in str(error.value)
    assert "2026-01-12" not in str(error.value)
