from datetime import date

import pandas as pd
import pytest

from validate_csv import _check_freshness

LAST_DATE = pd.DataFrame({"date": pd.to_datetime(["2026-01-01", "2026-01-02"])})


@pytest.mark.parametrize("today", [date(2026, 1, 4), date(2026, 1, 8)])
def test_recent_last_date_passes(today):
    """마지막 날짜와의 차이가 6일 이하면 통과한다"""
    assert _check_freshness(LAST_DATE, today) is None


@pytest.mark.parametrize("today", [date(2026, 1, 9), date(2026, 1, 11)])
def test_stale_last_date_raises_value_error(today):
    """차이가 7일 이상이면 마지막 날짜가 담긴 ValueError가 난다"""
    with pytest.raises(ValueError, match="2026-01-02"):
        _check_freshness(LAST_DATE, today)
