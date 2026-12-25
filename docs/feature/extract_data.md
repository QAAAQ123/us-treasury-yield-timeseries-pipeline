# Treasury 원천 데이터와 추출 방법(extract.py)

- 최초 작성일: 2026-10-21
- 최종 수정일: 2026-12-25

대상은 미국 재무부의 Daily Treasury Par Yield Curve Rates이며, XML 원본(View the XML Feed)을 사용한다.

## 1. 제공 형식과 URL

Base URL: `https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives`

| 종류 | 파일명 | 기간 |
|---|---|---|
| 아카이브 | `par-yield-curve-rates-{start}-{end}.xml` | 1990-1999, 2000-2009, 2010-2019, 2020-2023, 1990-2023 |
| 연도별 | `par-yield-curve-rates-{year}.xml` | 2024년 ~ 올해. 2023년 이전은 404 |

- 올해 파일에는 당월 데이터까지 들어 있다. 따로 제공되는 당월 파일(`current-month.xml`)은 사용하지 않는다.
- URL 변경 이력과 2027년 연도 전환 대응은 [README 트러블슈팅](../../README.md#트러블슈팅)에 있다.

## 2. 시계열 변화

| 대상 | 내용 |
|---|---|
| 1.5개월물 | 2025-02-18 시작. 6주 만기 단기국채가 기준 국채로 처음 발행된 날 |
| 2개월물 | 2018-10-16 시작. 8주 만기 단기국채가 처음 발행된 날 |
| 4개월물 | 2022-10-19 시작. 17주 만기 단기국채가 기준 국채로 처음 발행된 날 |
| 20년물 | 1987-01-01 ~ 1993-09-30 없음. 1993-10-01 재개 |
| 30년물 | 2002-02-18 ~ 2006-02-08 중단. 이 기간에는 재무부가 [대체 지표](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology)를 발표했다 |
| 산출 방법 | 2021-12-06부터 준 3차 에르미트 스플라인 대신 단조 볼록 스플라인을 사용한다. 이전 금리도 공식 금리로 인정된다([안내서](https://home.treasury.gov/policy-issues/financing-the-government/yield-curve-methodology-change-information-sheet)) |

## 3. XML 형식

`feed` 아래에 하루치 `entry`가 반복된다. 다음은 2026년 `entry`에서 필요한 부분만 남긴 것이다.

```xml
<entry>
  <content type="application/xml">
    <m:properties>
      <d:Id m:type="Edm.Int32">140</d:Id>
      <d:NEW_DATE m:type="Edm.DateTime">2026-01-02T00:00:00</d:NEW_DATE>
      <d:BC_1MONTH m:type="Edm.Double">3.72</d:BC_1MONTH>
      <d:BC_1_5MONTH m:type="Edm.Double">3.71</d:BC_1_5MONTH>
      <d:BC_2MONTH m:type="Edm.Double">3.66</d:BC_2MONTH>
      <d:BC_3MONTH m:type="Edm.Double">3.65</d:BC_3MONTH>
      <d:BC_4MONTH m:type="Edm.Double">3.62</d:BC_4MONTH>
      <d:BC_6MONTH m:type="Edm.Double">3.58</d:BC_6MONTH>
      <d:BC_1YEAR m:type="Edm.Double">3.47</d:BC_1YEAR>
      <d:BC_2YEAR m:type="Edm.Double">3.47</d:BC_2YEAR>
      <d:BC_3YEAR m:type="Edm.Double">3.55</d:BC_3YEAR>
      <d:BC_5YEAR m:type="Edm.Double">3.74</d:BC_5YEAR>
      <d:BC_7YEAR m:type="Edm.Double">3.95</d:BC_7YEAR>
      <d:BC_10YEAR m:type="Edm.Double">4.19</d:BC_10YEAR>
      <d:BC_20YEAR m:type="Edm.Double">4.81</d:BC_20YEAR>
      <d:BC_30YEAR m:type="Edm.Double">4.86</d:BC_30YEAR>
      <d:BC_30YEARDISPLAY m:type="Edm.Double">4.86</d:BC_30YEARDISPLAY>
    </m:properties>
  </content>
</entry>
```

1990년 `entry`도 형식은 같다. 다만 당시 제공되지 않은 만기(1M, 1.5M, 2M, 4M, 20Y)는 필드 자체가 없다.

## 4. 추출 함수

| 함수 | 책임 |
|---|---|
| `fetch_yield_curve_archive_xml(start_year, end_year)` | 아카이브 XML 요청 |
| `fetch_yield_curve_xml(year)` | 연도별 XML 요청 |
| `_get_response(url)` | GET 요청(timeout 30초) |
| `_validate_archive_args(start_year, end_year)` | 1장의 구간인지 검증(`SUPPORTED_ARCHIVE_RANGES`) |
| `_validate_args(year)` | 1장의 기간인지 검증 |

- 응답 본문(`bytes`)을 그대로 반환하고, 비어 있으면 `None`을 반환한다. 파싱은 하지 않는다.
- 상태 코드가 200이 아니면 404를 포함해 모두 `requests.HTTPError`를 발생시킨다. URL 변경 같은 원천의 변화를 실패로 드러내기 위해서다.
