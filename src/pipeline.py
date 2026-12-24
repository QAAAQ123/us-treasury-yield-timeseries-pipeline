"""
미국 국채 Yield Curve 및 Yield Spread 데이터 파이프라인

Treasury XML 원본 데이터를 수집하고 정제하여 CSV에 초기 및 증분 적재한다.
적재된 CSV 데이터를 기반으로 Yield Curve 및 Yield Spread 시각화 HTML을 생성한다.

주요 기능:
- 초기 데이터 수집 및 CSV 적재
- 전년도·올해 데이터 수집 및 CSV 증분 적재
- 최신 CSV 데이터를 활용한 시각화 HTML 생성
"""

from datetime import date, datetime

import pandas as pd

from constants import CURVE_PATH, NY_TZ, SPREAD_DTYPES, SPREAD_PATH, YIELD_DTYPES
from extract import fetch_yield_curve_archive_xml, fetch_yield_curve_xml
from load_csv import initialize_csv, update_csv
from logger_config import logger
from missing_data import handle_missing_data
from transform import create_yield_curve_dataframe, parse_yield_curve_records
from validate_records import validate_records
from visualize import (
    create_curve_chart_html,
    create_spread_chart_html,
)

TODAY = datetime.now(NY_TZ).date()


def run_initial_pipeline() -> None:
    """전체 데이터를 수집하여 초기 CSV를 적재한다."""
    archive_curve_records: list[dict[str, date | str | None]] = (
        parse_yield_curve_records(fetch_yield_curve_archive_xml(1990, 2023))
    )

    current_year = TODAY.year
    years_to_fetch = list(range(2024, current_year + 1))
    yearly_curve_records: list[dict[str, date | str | None]] = []

    for year in years_to_fetch:
        year_records = parse_yield_curve_records(fetch_yield_curve_xml(year))
        yearly_curve_records.extend(year_records)

    initial_records = archive_curve_records + yearly_curve_records
    logger.info("초기 데이터 레코드 생성 완료: %s건", len(initial_records))

    validate_records(initial_records)
    initial_records = handle_missing_data(initial_records)

    initial_dataframe = create_yield_curve_dataframe(initial_records)
    logger.info("초기 데이터 DataFrame 생성 완료: %s행", len(initial_dataframe))

    initialize_csv(initial_dataframe)


def run_incremental_pipeline() -> None:
    """전년도와 올해 데이터를 수집하여 CSV를 증분 적재한다.

    실행할 때마다 2개년을 다시 받아 월·연도 경계의 휴장일 레코드를 채우고,
    장애나 공개 지연으로 빠진 영업일을 다음 실행에서 복구한다(이슈 #12).
    """
    curve_records: list[dict[str, date | str | None]] = []

    # handle_missing_data는 날짜 오름차순 입력을 요구하므로 전년도부터 합친다.
    for year in (TODAY.year - 1, TODAY.year):
        year_records = parse_yield_curve_records(fetch_yield_curve_xml(year))
        logger.info("%s년 데이터 레코드: %s건", year, len(year_records))
        curve_records.extend(year_records)

    if not curve_records:
        logger.info("신규 데이터가 없어 증분 적재를 건너뜁니다.")
        return
    logger.info("신규 데이터 레코드 생성 완료: %s건", len(curve_records))

    validate_records(curve_records)
    upsert_records = handle_missing_data(curve_records)

    upsert_dataframe = create_yield_curve_dataframe(upsert_records)
    logger.info("신규 데이터 DataFrame 생성 완료: %s행", len(upsert_dataframe))

    update_csv(upsert_dataframe)


def generate_visualizations() -> tuple[str, str]:
    """최신 CSV 데이터를 기반으로 Yield Curve 및 Spread HTML을 생성한다."""

    curve_df = pd.read_csv(CURVE_PATH, parse_dates=["date"], dtype=YIELD_DTYPES)
    spread_df = pd.read_csv(
        SPREAD_PATH,
        parse_dates=["date"],
        dtype=SPREAD_DTYPES,
    )
    logger.info(
        "시각화용 DataFrame 생성 완료: Curve %s행, Spread %s행",
        len(curve_df),
        len(spread_df),
    )

    curve_chart_html = create_curve_chart_html(curve_df)
    spread_chart_html = create_spread_chart_html(spread_df)

    logger.info("Yield Curve/Spread HTML 생성 완료")

    return curve_chart_html, spread_chart_html
