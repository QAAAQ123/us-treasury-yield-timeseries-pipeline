# 결측 및 비정상 데이터 처리 정책

- 최초 작성일: 2026-10-29
- 최종 수정일: 2026-12-25

초기 적재와 증분 적재에 똑같이 적용한다.

## 1. 정상 결측

### 1.1. 주말 및 휴장일
- 조건: 달력 공백이 있다.
- 처리: 빠진 날짜마다 직전 관측 레코드의 만기별 금리를 복제한다(`missing_data.handle_missing_data`).
  - 직전 관측 레코드의 값이 `None`이면 `None`을 그대로 복제하고, 더 이전 날짜를 찾지 않는다.
  - 첫 관측일 이전의 날짜는 만들지 않는다.
- 한계: 빠진 날짜가 영업일이어도 똑같이 채운다. 영업일 누락은 채우기 전의 [수집 검증](../feature/data_csv_loading_strategy.md#4-검증-단계)에서 찾는다.

### 1.2. 만기별 제공 기간
- 조건: 최초 제공일 이전이거나 제공이 중단된 기간이다. 기간의 근거는 [추출 문서 2장](../feature/extract_data.md#2-시계열-변화)에 있다.
- 처리: 값이 있더라도 해당 만기만 `None`으로 바꾼다(`missing_data._apply_treasury_note_policy`).

### 1.3. 원천에 없는 값
- 조건: XML에 만기 필드가 없거나 값이 비어 있다.
- 처리: `None`으로 둔다(`missing_data._fill_missing_maturities`, `transform._convert_record_types`).

## 2. 비정상 데이터

파이프라인을 중단하며, 기존 CSV는 바뀌지 않는다. 재시도하지 않는다.

- 날짜나 비어 있지 않은 금리를 변환할 수 없음: `ValueError`(`transform._convert_record_types`)
- XML 형식이 잘못됨: `ET.ParseError`(`transform._parse_xml_records`)
- 날짜 누락·중복·순서 오류: 수집 검증에서 중단
