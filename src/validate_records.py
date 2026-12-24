"""수집한 금리 레코드를 결측 처리 전에 검증하는 모듈(이슈 #16).

handle_missing_data가 날짜 공백을 채우기 전에 실행한다. 레코드 구조와 날짜
순서가 잘못되면 적재를 중단하고, SIFMA 영업일이 빠진 경우에는 경고만 남긴다.
"""

from datetime import date
from itertools import pairwise

import pandas_market_calendars as mcal

from logger_config import logger

BUSINESS_DAY_CALENDAR = "SIFMA_US"


def validate_records(records: list[dict[str, float | date | None]]) -> None:
    """수집한 레코드의 날짜를 검증하고 영업일 누락을 경고한다.

    Args:
        records: parse_yield_curve_records가 반환한 레코드 목록.
    Raises:
        ValueError: date 필드가 없는 레코드가 있거나, 날짜가 중복되었거나
            오름차순이 아닌 경우.
    Notes:
        영업일 누락과 달력 조회 실패는 예외 없이 경고만 남긴다.
    """
    if not records:
        return

    _validate_dates(records)

    try:
        missing_days = _find_missing_business_days(records)
    # 달력을 쓸 수 없으면 원인과 관계없이 영업일 검사만 건너뛴다(이슈 #16)
    except Exception as error:  # noqa: BLE001
        logger.warning("달력을 쓸 수 없어 영업일 검사를 건너뜁니다: %s", error)
    else:
        if missing_days:
            logger.warning(
                "영업일 누락 %d건: %s",
                len(missing_days),
                [day.isoformat() for day in missing_days],
            )

    logger.info(
        "수집 검증 완료: %d건 (%s ~ %s)",
        len(records),
        records[0]["date"],
        records[-1]["date"],
    )


def _validate_dates(records: list[dict[str, float | date | None]]) -> None:
    """모든 레코드에 날짜가 있고, 날짜가 중복 없이 오름차순인지 확인한다.

    Args:
        records: 검증할 레코드 목록.
    Raises:
        ValueError: date 필드가 없는 레코드가 있거나, 날짜가 직전 레코드보다
            늦지 않은 경우.
    """
    if any("date" not in record for record in records):
        raise ValueError("date 필드가 없는 레코드가 있습니다.")

    dates = [record["date"] for record in records]
    for previous, current in pairwise(dates):
        if current <= previous:
            raise ValueError(f"날짜가 중복되었거나 오름차순이 아닙니다: {current}")


def _find_missing_business_days(
    records: list[dict[str, float | date | None]],
) -> list[date]:
    """첫 관측일과 마지막 관측일 사이에서 원본에 없는 SIFMA 영업일을 찾는다.

    Args:
        records: date 필드를 가진 레코드 목록.
    Returns:
        수집한 원본에 없는 영업일 목록(오름차순). 휴장일인데 원본에 있는 날짜는
        누락이 아니므로 포함하지 않는다.
    """
    observed = {record["date"] for record in records}
    calendar = mcal.get_calendar(BUSINESS_DAY_CALENDAR)
    business_days = calendar.valid_days(
        start_date=min(observed), end_date=max(observed)
    )
    expected = {day.date() for day in business_days}
    return sorted(expected - observed)
