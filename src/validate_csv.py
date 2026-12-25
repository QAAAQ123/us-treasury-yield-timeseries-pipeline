"""저장된 Curve·Spread CSV를 수집과 분리된 일정으로 검증하는 모듈(이슈 #17).

수집이 끝난 뒤 저장된 CSV를 읽어 컬럼, 날짜, 달력 공백, 갱신 여부를 검사한다.
CSV는 수정하지 않는다. 빈 금리는 원천에 값이 없는 것이므로 검사하지 않는다.
"""

from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from constants import (
    CURVE_LABELS,
    CURVE_PATH,
    NY_TZ,
    SPREAD_DTYPES,
    SPREAD_LABELS,
    SPREAD_PATH,
    YIELD_DTYPES,
)
from logger_config import logger

# 주중에 하루라도 영업하면 일요일 기준 최대 6일, 수집이 한 번 실패하면 9일 이상이다
STALE_DAYS = 7
MAX_REPORTED_DATES = 10


def validate_csv() -> None:
    """저장된 Curve·Spread CSV를 검증하고 두 파일의 문제를 모아 알린다.

    Raises:
        ValueError: 한 파일이라도 문제가 있는 경우. 발견한 문제를 한 줄에 하나씩
            파일 이름과 함께 담는다.
    """
    today = datetime.now(NY_TZ).date()
    targets = (
        (CURVE_PATH, CURVE_LABELS, YIELD_DTYPES),
        (SPREAD_PATH, SPREAD_LABELS, SPREAD_DTYPES),
    )

    problems = []
    for path, columns, dtypes in targets:
        for problem in _find_problems(path, columns, dtypes, today):
            problems.append(f"{path.name}: {problem}")

    if problems:
        raise ValueError("\n".join(problems))

    logger.info("저장된 CSV 검증 완료")


def _find_problems(
    path: Path, columns: Iterable[str], dtypes: dict[str, str], today: date
) -> list[str]:
    """CSV 파일 하나를 검사해 발견한 문제를 모두 모은다.

    Args:
        path: 검증할 CSV 경로.
        columns: 있어야 하는 컬럼 이름.
        dtypes: 금리 컬럼의 dtype.
        today: 검증하는 날(뉴욕 기준).
    Returns:
        발견한 문제 목록. 정상이면 빈 목록.
    Notes:
        파일을 읽지 못하면 나머지 검사를 하지 않는다. 날짜가 잘못되면 첫 날짜와
        마지막 날짜를 믿을 수 없으므로 달력 공백과 갱신 여부는 검사하지 않는다.
    """
    try:
        df = _read_csv(path, dtypes)
    except (ValueError, FileNotFoundError) as error:
        return [str(error)]

    problems = []
    try:
        _check_columns(df, columns)
    except ValueError as error:
        problems.append(str(error))

    try:
        _check_dates(df)
    except ValueError as error:
        return [*problems, str(error)]

    try:
        _check_date_gaps(df)
    except ValueError as error:
        problems.append(str(error))

    try:
        _check_freshness(df, today)
    except ValueError as error:
        problems.append(str(error))

    return problems


def _read_csv(path: Path, dtypes: dict[str, str]) -> pd.DataFrame:
    """CSV를 DataFrame으로 읽는다.

    Args:
        path: 읽을 CSV 경로.
        dtypes: 금리 컬럼의 dtype.
    Returns:
        date가 datetime으로 변환된 DataFrame.
    Raises:
        ValueError: date 컬럼이 없거나, 날짜·금리 형식이 잘못되었거나,
            데이터 행이 없는 경우.
        FileNotFoundError: 파일이 없는 경우.
    """
    df = pd.read_csv(path, parse_dates=["date"], dtype=dtypes)
    if df.empty:
        raise ValueError("데이터 행이 없습니다.")

    # read_csv는 날짜로 바꿀 수 없는 값이 있어도 오류 없이 문자열로 남긴다
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d")
    return df


def _check_columns(df: pd.DataFrame, columns: Iterable[str]) -> None:
    """필수 컬럼이 모두 있는지 확인한다.

    Args:
        df: 검사할 DataFrame.
        columns: 있어야 하는 컬럼 이름.
    Raises:
        ValueError: 빠진 컬럼이 있는 경우.
    """
    if missing := set(columns) - set(df.columns):
        raise ValueError(f"필수 컬럼이 없습니다: {sorted(missing)}")


def _check_dates(df: pd.DataFrame) -> None:
    """날짜가 비어 있지 않고 중복 없이 오름차순인지 확인한다.

    Args:
        df: 검사할 DataFrame.
    Raises:
        ValueError: 날짜가 비었거나, 중복되었거나, 오름차순이 아닌 경우. 겹치면
            모두 담는다.
    """
    problems = []
    if missing_count := df["date"].isna().sum():
        problems.append(f"날짜가 비어 있는 행이 {missing_count}건 있습니다.")

    dates = df["date"].dropna()
    if dates.duplicated().any():
        duplicated = dates[dates.duplicated()].unique()
        problems.append(f"날짜가 중복되었습니다: {_format_dates(duplicated)}")
    if not dates.is_monotonic_increasing:
        problems.append("날짜가 오름차순이 아닙니다.")

    if problems:
        raise ValueError(" ".join(problems))


def _check_date_gaps(df: pd.DataFrame) -> None:
    """첫 날짜와 마지막 날짜 사이에 빠진 달력 날짜가 없는지 확인한다.

    Args:
        df: 날짜가 오름차순인 DataFrame.
    Raises:
        ValueError: 빠진 달력 날짜가 있는 경우.
    """
    dates = df["date"]
    missing = pd.date_range(dates.iloc[0], dates.iloc[-1]).difference(dates)
    if not missing.empty:
        raise ValueError(f"달력 날짜가 빠졌습니다: {_format_dates(missing)}")


def _check_freshness(df: pd.DataFrame, today: date) -> None:
    """마지막 날짜로 CSV 갱신이 멈추지 않았는지 확인한다.

    Args:
        df: 날짜가 오름차순인 DataFrame.
        today: 검증하는 날(뉴욕 기준).
    Raises:
        ValueError: 마지막 날짜가 STALE_DAYS일 이상 지난 경우.
    """
    last_date = df["date"].iloc[-1].date()
    age = (today - last_date).days
    if age >= STALE_DAYS:
        raise ValueError(
            f"마지막 날짜({last_date})가 {age}일 지났습니다(기준: {STALE_DAYS}일 이상)."
        )


def _format_dates(dates: Iterable[pd.Timestamp]) -> str:
    """날짜 건수와 앞의 일부 날짜를 오류 메시지용 문자열로 만든다."""
    days = [day.date().isoformat() for day in dates]
    suffix = " 외" if len(days) > MAX_REPORTED_DATES else ""
    return f"{len(days)}건({', '.join(days[:MAX_REPORTED_DATES])}{suffix})"
