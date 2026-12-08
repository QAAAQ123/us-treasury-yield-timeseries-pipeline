from datetime import date
from unittest.mock import patch

import pandas as pd
import pytest
import requests

import pipeline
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
