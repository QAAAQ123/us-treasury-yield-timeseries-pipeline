import logging
from datetime import datetime, timedelta

import pandas as pd
import pytest

import validate_csv
from constants import CURVE_DTYPE_MAP, NY_TZ, SPREAD_LABELS
from validate_csv import validate_csv as run_validation


@pytest.fixture
def paths(tmp_path, monkeypatch):
    """어제까지 3일치 정상 Curve·Spread CSV를 임시 폴더에 만든다"""
    yesterday = datetime.now(NY_TZ).date() - timedelta(days=1)
    dates = pd.date_range(end=yesterday, periods=3)
    curve_path = tmp_path / "yield_curve.csv"
    spread_path = tmp_path / "yield_spread.csv"
    for path, columns in (
        (curve_path, CURVE_DTYPE_MAP),
        (spread_path, SPREAD_LABELS),
    ):
        df = pd.DataFrame(1.0, index=range(3), columns=list(columns))
        df.assign(date=dates).to_csv(path, index=False)
    monkeypatch.setattr(validate_csv, "CURVE_PATH", curve_path)
    monkeypatch.setattr(validate_csv, "SPREAD_PATH", spread_path)
    return curve_path, spread_path


def _edit(path, edit):
    edit(pd.read_csv(path)).to_csv(path, index=False)


def test_valid_csvs_pass_and_stay_unchanged(paths, caplog):
    """정상 CSV는 통과하고 파일 내용은 바뀌지 않는다"""
    before = [path.read_bytes() for path in paths]

    with caplog.at_level(logging.INFO):
        result = run_validation()

    assert result is None
    assert [path.read_bytes() for path in paths] == before
    assert "저장된 CSV 검증 완료" in caplog.text


def test_row_with_all_yields_empty_passes(paths):
    """원천에 금리가 없던 행(2010-10-11 등)은 문제로 보지 않는다"""
    for path in paths:
        df = pd.read_csv(path)
        df.loc[1, df.columns != "date"] = None
        df.to_csv(path, index=False)
        assert pd.read_csv(path).iloc[1, 1:].isna().all()

    assert run_validation() is None


def test_problems_in_both_files_are_reported_together(paths):
    """두 파일의 문제를 파일 이름과 함께 한 번에 알린다"""
    curve_path, spread_path = paths
    _edit(curve_path, lambda df: df.drop(index=1))
    _edit(spread_path, lambda df: df.drop(columns="spread_10y_3m"))

    with pytest.raises(ValueError) as error:
        run_validation()

    curve_problem, spread_problem = str(error.value).splitlines()
    assert curve_problem.startswith("yield_curve.csv: ")
    assert spread_problem.startswith("yield_spread.csv: ")
    assert "spread_10y_3m" in spread_problem


def test_missing_file_raises_value_error(paths):
    """파일이 없어도 문제로 알린다"""
    paths[1].unlink()

    with pytest.raises(ValueError, match="yield_spread.csv"):
        run_validation()


def test_duplicate_dates_raise_value_error(paths):
    """날짜가 중복된 행이 있으면 ValueError가 난다"""
    _edit(paths[0], lambda df: pd.concat([df, df.tail(1)]))

    with pytest.raises(ValueError, match="yield_curve.csv: .*중복"):
        run_validation()


def test_stale_csv_raises_value_error(paths):
    """마지막 날짜가 7일 이상 지났으면 ValueError가 난다"""
    today = datetime.now(NY_TZ).date()
    dates = pd.date_range(end=today - timedelta(days=7), periods=3)
    _edit(paths[0], lambda df: df.assign(date=dates))

    with pytest.raises(ValueError, match="yield_curve.csv: .*7일"):
        run_validation()


def test_all_problems_in_one_file_are_reported(paths):
    """컬럼 누락, 날짜 공백, 갱신 멈춤이 겹치면 모두 알린다"""
    today = datetime.now(NY_TZ).date()
    dates = pd.date_range(end=today - timedelta(days=7), periods=3)
    _edit(
        paths[0],
        lambda df: df.assign(date=dates).drop(index=1).drop(columns="yield_1m"),
    )

    with pytest.raises(ValueError) as error:
        run_validation()

    problems = str(error.value).splitlines()
    assert len(problems) == 3
    assert all(problem.startswith("yield_curve.csv: ") for problem in problems)
    assert "yield_1m" in problems[0]
    assert "달력 날짜" in problems[1]
    assert "7일" in problems[2]


def test_invalid_dates_skip_checks_that_need_valid_dates(paths):
    """날짜가 잘못되면 컬럼 누락만 함께 알리고 공백·갱신 검사는 건너뛴다"""
    _edit(paths[0], lambda df: df.iloc[::-1].drop(columns="yield_1m"))

    with pytest.raises(ValueError) as error:
        run_validation()

    column_problem, date_problem = str(error.value).splitlines()
    assert "yield_1m" in column_problem
    assert "오름차순" in date_problem
