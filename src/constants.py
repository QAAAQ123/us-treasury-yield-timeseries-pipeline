"""여러 모듈이 함께 쓰는 상수 모듈.

만기 정보는 MATURITIES 한 곳에만 정의하고, 필드명 매핑·dtype·차트 라벨은
여기서 만들어 쓴다. 한 모듈에서만 쓰는 상수는 해당 모듈에 둔다.
"""

from pathlib import Path
from zoneinfo import ZoneInfo

NY_TZ = ZoneInfo("America/New_York")

# (XML 원본 필드, 프로젝트 열 이름, 차트 라벨). 순서가 CSV 열 순서다.
MATURITIES = (
    ("BC_1MONTH", "yield_1m", "1M"),
    ("BC_1_5MONTH", "yield_1_5m", "1.5M"),
    ("BC_2MONTH", "yield_2m", "2M"),
    ("BC_3MONTH", "yield_3m", "3M"),
    ("BC_4MONTH", "yield_4m", "4M"),
    ("BC_6MONTH", "yield_6m", "6M"),
    ("BC_1YEAR", "yield_1y", "1Y"),
    ("BC_2YEAR", "yield_2y", "2Y"),
    ("BC_3YEAR", "yield_3y", "3Y"),
    ("BC_5YEAR", "yield_5y", "5Y"),
    ("BC_7YEAR", "yield_7y", "7Y"),
    ("BC_10YEAR", "yield_10y", "10Y"),
    ("BC_20YEAR", "yield_20y", "20Y"),
    ("BC_30YEAR", "yield_30y", "30Y"),
)

RECORD_KEY_MAP = {
    "NEW_DATE": "date",
    **{source_key: column for source_key, column, _ in MATURITIES},
}

YIELD_DTYPES = {column: "float64" for _, column, _ in MATURITIES}

CURVE_DTYPE_MAP = {"date": "datetime64[ns]", **YIELD_DTYPES}

CURVE_LABELS = {"date": "Date", **{column: label for _, column, label in MATURITIES}}

SPREAD_LABELS = {
    "date": "Date",
    "spread_10y_2y": "T10Y2Y",
    "spread_10y_3m": "T10Y3M",
    "spread_30y_5y": "T30Y5Y(5s30s)",
    "spread_2y_3m": "T2Y3M",
}

SPREAD_DTYPES = {column: "float64" for column in SPREAD_LABELS if column != "date"}

MART_DIR = Path(__file__).resolve().parents[1] / "data" / "mart"
CURVE_PATH = MART_DIR / "yield_curve" / "yield_curve.csv"
SPREAD_PATH = MART_DIR / "yield_spread" / "yield_spread.csv"
