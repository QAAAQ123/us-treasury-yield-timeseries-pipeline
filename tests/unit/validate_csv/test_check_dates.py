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


def test_all_date_problems_are_reported_together():
    """결측, 중복, 역순이 겹치면 한 번에 모두 알린다"""
    df = _make_df("2026-01-02", None, "2026-01-01", "2026-01-01")

    with pytest.raises(ValueError, match="비어.*중복.*오름차순"):
        _check_dates(df)


def test_missing_date_alone_is_not_reported_as_other_problems():
    """날짜가 비어 있기만 하면 중복이나 순서 문제로 알리지 않는다"""
    df = _make_df("2026-01-01", None, None, "2026-01-02")

    with pytest.raises(ValueError, match="비어") as error:
        _check_dates(df)

    assert "중복" not in str(error.value)
    assert "오름차순" not in str(error.value)
