import pytest

from extract import fetch_current_month_yield_curve_xml, fetch_yield_curve_xml


@pytest.mark.integration
@pytest.mark.parametrize("year", [2024])
def test_year_returns_non_empty_bytes(year):
    result = fetch_yield_curve_xml(year)

    assert isinstance(result, bytes)
    assert len(result) > 0


@pytest.mark.integration
def test_current_month_returns_non_empty_bytes():
    result = fetch_current_month_yield_curve_xml()

    assert isinstance(result, bytes)
    assert len(result) > 0
