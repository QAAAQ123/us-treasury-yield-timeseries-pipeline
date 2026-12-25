import pytest

from constants import CURVE_LABELS, SPREAD_LABELS
from validate_csv import _check_columns


def test_all_columns_present_passes(valid_df):
    """필수 컬럼이 모두 있으면 통과한다"""
    assert _check_columns(valid_df, CURVE_LABELS) is None


@pytest.mark.parametrize("missing_col", ["yield_1m", "yield_30y"])
def test_missing_curve_column_raises_value_error(valid_df, missing_col):
    """Curve 컬럼이 빠지면 컬럼 이름이 담긴 ValueError가 난다"""
    df = valid_df.drop(columns=[missing_col])

    with pytest.raises(ValueError, match=missing_col):
        _check_columns(df, CURVE_LABELS)


def test_missing_spread_column_raises_value_error(valid_df):
    """Spread 컬럼도 같은 방식으로 검사한다"""
    df = valid_df[["date"]].assign(spread_10y_2y=0.5)

    with pytest.raises(ValueError, match="spread_10y_3m"):
        _check_columns(df, SPREAD_LABELS)
