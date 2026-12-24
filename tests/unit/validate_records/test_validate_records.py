import logging
from datetime import date
from unittest.mock import patch

import pytest

import validate_records
from validate_records import validate_records as run_validation


def _make_records(*days):
    return [{"date": day, "yield_10y": 4.5} for day in days]


def test_empty_records_returns_none():
    """빈 목록이면 달력을 조회하지 않고 끝난다"""
    with patch.object(validate_records.mcal, "get_calendar") as get_calendar:
        result = run_validation([])

    assert result is None
    get_calendar.assert_not_called()


def test_valid_records_return_none_without_warning(caplog):
    """정상 레코드는 예외와 경고 없이 통과한다"""
    fake_records = _make_records(
        date(2010, 10, 8), date(2010, 10, 12), date(2010, 10, 13)
    )

    with caplog.at_level(logging.WARNING):
        result = run_validation(fake_records)

    assert result is None
    assert not caplog.records


def test_completed_validation_logs_record_count_and_range(caplog):
    """검증을 마치면 레코드 수와 날짜 범위를 남긴다"""
    fake_records = _make_records(date(2010, 10, 12), date(2010, 10, 13))

    with caplog.at_level(logging.INFO):
        run_validation(fake_records)

    assert "수집 검증 완료: 2건 (2010-10-12 ~ 2010-10-13)" in caplog.text


def test_missing_business_day_logs_warning_and_continues(caplog):
    """영업일이 빠지면 날짜가 담긴 경고만 남기고 예외는 내지 않는다"""
    fake_records = _make_records(date(2010, 10, 12), date(2010, 10, 14))

    with caplog.at_level(logging.WARNING):
        result = run_validation(fake_records)

    assert result is None
    assert "2010-10-13" in caplog.text


def test_record_without_date_raises_value_error():
    """date 필드가 없는 레코드가 있으면 ValueError가 난다"""
    fake_records = [{"date": date(2010, 10, 12)}, {"yield_10y": 4.5}]

    with pytest.raises(ValueError):
        run_validation(fake_records)


@pytest.mark.parametrize(
    "days",
    [
        (date(2010, 10, 12), date(2010, 10, 12)),
        (date(2010, 10, 13), date(2010, 10, 12)),
    ],
)
def test_unordered_or_duplicate_dates_raise_value_error(days):
    """날짜가 중복되거나 오름차순이 아니면 ValueError가 난다"""
    fake_records = _make_records(*days)

    with pytest.raises(ValueError):
        run_validation(fake_records)


def test_calendar_unavailable_logs_warning_and_continues(caplog):
    """달력을 쓸 수 없으면 경고를 남기고 영업일 검사만 건너뛴다"""
    fake_records = _make_records(date(2010, 10, 12), date(2010, 10, 14))

    with (
        patch.object(
            validate_records.mcal, "get_calendar", side_effect=RuntimeError("down")
        ),
        caplog.at_level(logging.INFO),
    ):
        result = run_validation(fake_records)

    assert result is None
    assert "영업일 검사" in caplog.text
    assert "수집 검증 완료: 2건 (2010-10-12 ~ 2010-10-14)" in caplog.text
