import logging
from datetime import date
from unittest.mock import Mock, patch

import pandas as pd
import pytest
import requests

import pipeline
import validate_records
from extract import YIELD_CURVE_YEAR_URL

TODAY = date(2026, 1, 5)
PREV_YEAR_URL = YIELD_CURVE_YEAR_URL.format(year=2025)
CURRENT_YEAR_URL = YIELD_CURVE_YEAR_URL.format(year=2026)


def _xml(*observations):
    """(날짜 문자열, 10Y 금리) 목록으로 Treasury 연도별 XML 바이트를 만든다."""
    entries = "".join(
        f"""
        <entry>
            <content type="application/xml">
                <m:properties>
                    <d:NEW_DATE m:type="Edm.DateTime">{day}T00:00:00</d:NEW_DATE>
                    <d:BC_10YEAR m:type="Edm.Double">{value}</d:BC_10YEAR>
                </m:properties>
            </content>
        </entry>"""
        for day, value in observations
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom"
          xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"
          xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">
        {entries}
    </feed>""".encode()


@pytest.fixture
def update_csv(monkeypatch):
    monkeypatch.setattr(pipeline, "TODAY", TODAY)
    with patch.object(pipeline, "update_csv") as update_csv:
        yield update_csv


def _saved_df(update_csv):
    return update_csv.call_args.args[0]


def test_requests_prev_and_current_year_in_order(update_csv, requests_mock):
    """날짜 오름차순으로 합치기 위해 전년도, 올해 순서로 요청한다"""
    requests_mock.get(PREV_YEAR_URL, content=_xml(("2025-12-31", "4.17")))
    requests_mock.get(CURRENT_YEAR_URL, content=_xml(("2026-01-02", "4.19")))

    pipeline.run_incremental_pipeline()

    assert [r.url for r in requests_mock.request_history] == [
        PREV_YEAR_URL,
        CURRENT_YEAR_URL,
    ]


def test_year_boundary_holiday_returns_filled_record(update_csv, requests_mock):
    """전년도 마지막 영업일과 올해 첫 영업일 사이의 휴장일이 채워진다"""
    requests_mock.get(PREV_YEAR_URL, content=_xml(("2025-12-31", "4.17")))
    requests_mock.get(CURRENT_YEAR_URL, content=_xml(("2026-01-02", "4.19")))

    pipeline.run_incremental_pipeline()

    df = _saved_df(update_csv)
    assert df["date"].tolist() == list(
        pd.to_datetime(["2025-12-31", "2026-01-01", "2026-01-02"])
    )
    assert df["yield_10y"].tolist() == [4.17, 4.17, 4.19]


@pytest.mark.parametrize("content", [None, _xml()])
def test_no_records_skips_update_csv(content, update_csv, requests_mock):
    """두 해 모두 응답 본문이 비었거나 entry가 없으면 CSV 적재를 건너뛴다"""
    requests_mock.get(PREV_YEAR_URL, content=content)
    requests_mock.get(CURRENT_YEAR_URL, content=content)

    pipeline.run_incremental_pipeline()

    update_csv.assert_not_called()


@pytest.mark.parametrize("status_code", [400, 404, 500, 503])
def test_error_status_raises_httperror(status_code, update_csv, requests_mock):
    """새해 데이터 파일이 아직 없는 404도 실패로 드러낸다"""
    requests_mock.get(PREV_YEAR_URL, content=_xml(("2025-12-31", "4.17")))
    requests_mock.get(CURRENT_YEAR_URL, status_code=status_code)

    with pytest.raises(requests.HTTPError):
        pipeline.run_incremental_pipeline()

    update_csv.assert_not_called()


def test_validation_runs_before_missing_data_handling(update_csv, requests_mock):
    """수집 검증이 결측을 채우기 전에 원본 레코드로 실행된다"""
    requests_mock.get(PREV_YEAR_URL, content=_xml(("2025-12-31", "4.17")))
    requests_mock.get(CURRENT_YEAR_URL, content=_xml(("2026-01-02", "4.19")))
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
        pipeline.run_incremental_pipeline()

    assert [name for name, *_ in calls.mock_calls] == ["validate", "fill"]
    validated_dates = [r["date"] for r in validate.call_args.args[0]]
    assert validated_dates == [date(2025, 12, 31), date(2026, 1, 2)]


def test_missing_business_day_logs_warning_and_loads(update_csv, requests_mock, caplog):
    """영업일이 빠져도 경고만 남기고 CSV 적재는 계속한다"""
    requests_mock.get(PREV_YEAR_URL, content=_xml(("2025-12-31", "4.17")))
    requests_mock.get(
        CURRENT_YEAR_URL, content=_xml(("2026-01-02", "4.19"), ("2026-01-07", "4.20"))
    )

    with caplog.at_level(logging.WARNING):
        pipeline.run_incremental_pipeline()

    assert "2026-01-05" in caplog.text
    assert "2026-01-06" in caplog.text
    update_csv.assert_called_once()


@pytest.mark.parametrize(
    "current_year_observations",
    [
        (("2026-01-02", "4.19"), ("2026-01-02", "4.20")),
        (("2026-01-05", "4.19"), ("2026-01-02", "4.20")),
    ],
)
def test_invalid_dates_stop_before_update_csv(
    current_year_observations, update_csv, requests_mock
):
    """날짜가 중복되거나 역순이면 결측 처리 전에 중단하고 CSV를 바꾸지 않는다"""
    requests_mock.get(PREV_YEAR_URL, content=_xml(("2025-12-31", "4.17")))
    requests_mock.get(CURRENT_YEAR_URL, content=_xml(*current_year_observations))

    with (
        patch.object(pipeline, "handle_missing_data") as fill,
        pytest.raises(ValueError),
    ):
        pipeline.run_incremental_pipeline()

    fill.assert_not_called()
    update_csv.assert_not_called()


def test_calendar_unavailable_logs_warning_and_loads(update_csv, requests_mock, caplog):
    """달력을 쓸 수 없어도 경고만 남기고 CSV 적재는 계속한다"""
    requests_mock.get(PREV_YEAR_URL, content=_xml(("2025-12-31", "4.17")))
    requests_mock.get(CURRENT_YEAR_URL, content=_xml(("2026-01-02", "4.19")))

    with (
        patch.object(
            validate_records.mcal, "get_calendar", side_effect=RuntimeError("down")
        ),
        caplog.at_level(logging.WARNING),
    ):
        pipeline.run_incremental_pipeline()

    assert "영업일 검사를 건너뜁니다" in caplog.text
    update_csv.assert_called_once()
