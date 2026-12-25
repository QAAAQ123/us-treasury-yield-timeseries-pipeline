import pandas as pd
import pytest

from load_csv import _to_spread


def test_spread_is_yield_diff(valid_df):
    valid_df["yield_30y"] = [3.0, 2.5]
    valid_df["yield_10y"] = [2.0, 1.7]
    valid_df["yield_5y"] = [1.8, 1.6]
    valid_df["yield_2y"] = [1.5, 1.3]
    valid_df["yield_3m"] = [1.2, 0.5]

    result = _to_spread(valid_df)

    assert result["spread_10y_2y"].tolist() == pytest.approx([0.5, 0.4])
    assert result["spread_10y_3m"].tolist() == pytest.approx([0.8, 1.2])
    assert result["spread_30y_5y"].tolist() == pytest.approx([1.2, 0.9])
    assert result["spread_2y_3m"].tolist() == pytest.approx([0.3, 0.8])


def test_missing_yield_makes_spread_empty(valid_df):
    """계산에 쓰는 금리가 하나라도 없으면 스프레드도 빈 값이다"""
    valid_df["yield_30y"] = [None, 2.5]
    valid_df["yield_3m"] = [1.2, None]

    result = _to_spread(valid_df)

    assert result["spread_30y_5y"].isna().tolist() == [True, False]
    assert result["spread_2y_3m"].isna().tolist() == [False, True]


def test_spread_df_has_date(valid_df):

    result = _to_spread(valid_df)

    pd.testing.assert_series_equal(result["date"], valid_df["date"])


def test_spread_df_has_expected_columns(valid_df):
    result = _to_spread(valid_df)

    assert list(result.columns) == [
        "date",
        "spread_10y_2y",
        "spread_10y_3m",
        "spread_30y_5y",
        "spread_2y_3m",
    ]
