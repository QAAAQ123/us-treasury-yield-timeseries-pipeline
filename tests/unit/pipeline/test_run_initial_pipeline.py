from datetime import date
from unittest.mock import Mock, patch

import pytest

import pipeline
from extract import YIELD_CURVE_ARCHIVE_URL, YIELD_CURVE_YEAR_URL

TODAY = date(2025, 3, 3)
ARCHIVE_URL = YIELD_CURVE_ARCHIVE_URL.format(start=1990, end=2023)
YEAR_URLS = {year: YIELD_CURVE_YEAR_URL.format(year=year) for year in (2024, 2025)}


def _xml(*days):
    """날짜 문자열 목록으로 Treasury XML 바이트를 만든다(10Y 금리만 포함)."""
    entries = "".join(
        f"""
        <entry>
            <content type="application/xml">
                <m:properties>
                    <d:NEW_DATE m:type="Edm.DateTime">{day}T00:00:00</d:NEW_DATE>
                    <d:BC_10YEAR m:type="Edm.Double">4.5</d:BC_10YEAR>
                </m:properties>
            </content>
        </entry>"""
        for day in days
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom"
          xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"
          xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">
        {entries}
    </feed>""".encode()


@pytest.fixture
def initialize_csv(monkeypatch, requests_mock):
    monkeypatch.setattr(pipeline, "TODAY", TODAY)
    requests_mock.get(ARCHIVE_URL, content=_xml("2023-12-28", "2023-12-29"))
    requests_mock.get(YEAR_URLS[2024], content=_xml("2024-01-02"))
    with patch.object(pipeline, "initialize_csv") as initialize_csv:
        yield initialize_csv


def test_validation_runs_before_missing_data_handling(initialize_csv, requests_mock):
    """초기 적재도 결측을 채우기 전에 원본 레코드로 수집 검증을 실행한다"""
    requests_mock.get(YEAR_URLS[2025], content=_xml("2025-01-02"))
    calls = Mock()

    with (
        patch.object(
            pipeline, "validate_records", wraps=pipeline.validate_records
        ) as validate,
        patch.object(
            pipeline, "handle_missing_data", wraps=pipeline.handle_missing_data
        ) as fill,
    ):
        calls.attach_mock(validate, "validate")
        calls.attach_mock(fill, "fill")
        pipeline.run_initial_pipeline()

    assert [name for name, *_ in calls.mock_calls] == ["validate", "fill"]
    validated_dates = [r["date"] for r in validate.call_args.args[0]]
    assert validated_dates == [
        date(2023, 12, 28),
        date(2023, 12, 29),
        date(2024, 1, 2),
        date(2025, 1, 2),
    ]


def test_invalid_dates_stop_before_initialize_csv(initialize_csv, requests_mock):
    """원본 날짜가 중복되면 결측 처리 전에 중단하고 CSV를 만들지 않는다"""
    requests_mock.get(YEAR_URLS[2025], content=_xml("2025-01-02", "2025-01-02"))

    with (
        patch.object(pipeline, "handle_missing_data") as fill,
        pytest.raises(ValueError),
    ):
        pipeline.run_initial_pipeline()

    fill.assert_not_called()
    initialize_csv.assert_not_called()
