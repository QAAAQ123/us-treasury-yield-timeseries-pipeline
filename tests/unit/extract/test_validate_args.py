from datetime import date

import pytest

from extract import _validate_args


@pytest.mark.parametrize("year", ["2024", 2024.4])
def test_year_is_not_expected_type_raises_typeerror(year):
    with pytest.raises(TypeError):
        _validate_args(year)


def test_year_below_2024_raises_valueerror():
    with pytest.raises(ValueError):
        _validate_args(2023)


def test_year_after_current_year_raises_valueerror():
    year = date.today().year + 1

    with pytest.raises(ValueError):
        _validate_args(year)


def test_valid_year_returns_none():
    result = _validate_args(2024)

    assert result is None
