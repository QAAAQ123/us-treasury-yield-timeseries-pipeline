from datetime import date

import pytest

from validate_records import _find_missing_business_days


def _make_records(*days):
    return [{"date": day, "yield_10y": 4.5} for day in days]


def test_all_business_days_observed_returns_empty_list():
    """범위 안의 SIFMA 영업일이 모두 원본에 있으면 빈 목록을 반환한다"""
    # 2010-10-09~10 주말, 10-11 Columbus Day(SIFMA 휴장)
    fake_records = _make_records(
        date(2010, 10, 8), date(2010, 10, 12), date(2010, 10, 13)
    )

    result = _find_missing_business_days(fake_records)

    assert result == []


@pytest.mark.parametrize(
    ("days", "expected"),
    [
        (
            (date(2010, 10, 12), date(2010, 10, 14)),
            [date(2010, 10, 13)],
        ),
        # 재무부 원본에서 실제로 빠진 영업일(이슈 #16)
        (
            (date(1994, 4, 26), date(1994, 4, 28)),
            [date(1994, 4, 27)],
        ),
        (
            (date(2026, 12, 7), date(2026, 12, 11)),
            [date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10)],
        ),
    ],
)
def test_missing_business_day_is_returned(days, expected):
    """관측일 사이에 빠진 영업일이 있으면 그 날짜를 오름차순으로 반환한다"""
    fake_records = _make_records(*days)

    result = _find_missing_business_days(fake_records)

    assert result == expected


def test_observed_holiday_is_not_reported():
    """휴장일인데 원본에 있는 날짜는 누락으로 보지 않는다"""
    fake_records = _make_records(
        date(2010, 10, 8), date(2010, 10, 11), date(2010, 10, 12)
    )

    result = _find_missing_business_days(fake_records)

    assert result == []


def test_range_is_limited_to_first_and_last_observed_dates():
    """첫 관측일 이전과 마지막 관측일 이후의 영업일은 검사하지 않는다"""
    fake_records = _make_records(date(2026, 12, 9))

    result = _find_missing_business_days(fake_records)

    assert result == []
