import pytest
import requests

from extract import (
    YIELD_CURVE_CURRENT_MONTH_URL,
    YIELD_CURVE_YEAR_URL,
    fetch_current_month_yield_curve_xml,
    fetch_yield_curve_xml,
)


@pytest.mark.parametrize("year", [2024, 2025])
def test_200_with_body_returns_bytes(year, requests_mock):
    requests_mock.get(
        YIELD_CURVE_YEAR_URL.format(year=year), content=b"<data/>", status_code=200
    )

    result = fetch_yield_curve_xml(year)

    assert result == b"<data/>"


@pytest.mark.parametrize("year", [2024, 2025])
def test_200_with_empty_body_returns_none(year, requests_mock):
    requests_mock.get(
        YIELD_CURVE_YEAR_URL.format(year=year), content=None, status_code=200
    )

    result = fetch_yield_curve_xml(year)

    assert result is None


@pytest.mark.parametrize(
    "status_code",
    [202, 204, 400, 401, 404, 500, 503],
)
def test_non_200_status_raises_httperror(status_code, requests_mock):
    requests_mock.get(YIELD_CURVE_YEAR_URL.format(year=2024), status_code=status_code)

    with pytest.raises(requests.HTTPError):
        fetch_yield_curve_xml(2024)


def test_timeout_raises_readtimeout(requests_mock):
    requests_mock.get(YIELD_CURVE_YEAR_URL.format(year=2024), exc=requests.ReadTimeout)

    with pytest.raises(requests.ReadTimeout):
        fetch_yield_curve_xml(2024)


@pytest.mark.parametrize("year", [1800, 2023])
def test_invalid_args_raises_valueerror(year, requests_mock):
    with pytest.raises(ValueError):
        fetch_yield_curve_xml(year)

    assert requests_mock.call_count == 0


@pytest.mark.parametrize("year", ["2024", 2024.5])
def test_invalid_args_raises_typeerror(year, requests_mock):
    with pytest.raises(TypeError):
        fetch_yield_curve_xml(year)

    assert requests_mock.call_count == 0


def test_current_month_200_with_body_returns_bytes(requests_mock):
    requests_mock.get(YIELD_CURVE_CURRENT_MONTH_URL, content=b"<data/>")

    assert fetch_current_month_yield_curve_xml() == b"<data/>"


def test_current_month_200_with_empty_body_returns_none(requests_mock):
    requests_mock.get(YIELD_CURVE_CURRENT_MONTH_URL, content=None)

    assert fetch_current_month_yield_curve_xml() is None


@pytest.mark.parametrize("status_code", [204, 404, 500])
def test_current_month_non_200_status_raises_httperror(status_code, requests_mock):
    requests_mock.get(YIELD_CURVE_CURRENT_MONTH_URL, status_code=status_code)

    with pytest.raises(requests.HTTPError):
        fetch_current_month_yield_curve_xml()
