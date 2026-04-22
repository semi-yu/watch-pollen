---
name: watch-pollen
description: 기상청 꽃가루농도위험지수 API로 참나무·소나무·잡초류 꽃가루 위험지수를 조회하고 오늘~글피 4일치 단계를 요약한다.
---

# watch-pollen

## What this skill does

기상청 꽃가루농도위험지수 API를 `scripts/pollen_query.py`로 조회해 지역  별 꽃가루 위험지수를 요약한다.

- **발표 주기**: 일 2회 (06:00, 18:00 KST)
- **지수 단계**: 없음 / 낮음 / 보통 / 높음 / 매우높음
- **출력 범위**: 오늘 / 내일 / 모레 / 글피 (4일)

### 서비스 시기

| 종류 | 오퍼레이션 | 제공 기간 |
|---|---|---|
| 참나무 (oak) | `getOakPollenRiskIdxV3` | 3~6월 |
| 소나무 (pine) | `getPinePollenRiskIdxV3` | 3~6월 |
| 잡초류 (weed) | `getWeedsPollenRiskndxV3` | 8~10월 |

## When to use

- "경기도 오늘 참나무 꽃가루 어때?"
- "서울 꽃가루 지수 알려줘"
- "부산 내일 소나무 꽃가루 위험한가?"

## When NOT to use

**시기 외 요청 규칙**: 사용자가 서비스 기간 외 조회를 요청하면 조회하지 않고 제공 기간을 안내한다.

## Prerequisites

- 인터넷 가능
- `python3` 3.8+
- 원본 API(공공데이터포털) 접근 가능

## Installation

### 1) Resolve credential

- 여기서의 Credential은 공공 API에 접근하기 위한 serviceKey를 의미한다
- [공공데이터포털](https://www.data.go.kr/data/15085289/openapi.do) 에서 발급받을 수 있음을 안내한다

다음 절차에 따라 Credential을 확인한다
1. 환경변수에 이미 포함된 경우 그것을 사용한다
2. `~/.config/watch-pollen/secrets.env` (기본 fallback) -- plain dotenv, PERM 600
3. 없다면 유저에게 물어 2에 저장한다

- 키 명으로 `KMA_POLLEN_API_KEY` 를 사용한다

## Troubleshooting

- 참나무·소나무: 3~6월, 잡초류: 8~10월만 서비스한다
- `미발표` 출력시
  - 금일 06시 발표는 글피 예보를 포함하지 않는다
  - 금일 18시 발표는 당일 예보를 포함하지 않는다

## Converting address to areaNo

- 사용자 주소로부터 주소 정보를 추출한다
- scripts/province.py 를 활용하여 주소를 적절한 areaNo 로 변환한다
- 해당 스크립트를 활용하기 위해 province.md 를 참조할 수 있다

## Workflow

### 1) Ask location, date and time

- 지역 정보 없이 조회하지 않는다.
- 날짜가 주어지지 않으면 오늘을 기준으로 한다.
- 주어진 지역과 날짜를 요청된 꽃가루 종류의 서비스 기간인지 확인한다. 범위 외면 조회 없이 안내한다.
- 시간이 주어지지 않으면 KST 현재 시각 기준 가장 최근 발표 시각을 선택한다.
  - 06:00 이후 ~ 17:59: `YYYYMMDD06`
  - 18:00 이후: `YYYYMMDD18`
  - 06:00 이전: 전날 `YYYYMMDD18`

### 2) Convert location to `areaNo`

- 사용자 입력에서 주소를 추출하여 areaNo로 변환한다 
- 변환에 scripts/province.py 를 활용한다

### 3) Execute pollen_query.py

다음을 실행한다

```bash
python scripts/pollen_query.py \
    --type oak \
    --areaNo 4100000000
```

`--time`을 생략하면 스크립트가 현재 KST 시각을 기준으로 가장 최근 발표 시각을 자동 계산한다. 특정 시각을 지정하려면:

```bash
  --time 2026041706   # YYYYMMDDHH, HH = 06 또는 18
```

옵션:
- `--type` — `oak` / `pine` / `weed`
- `--areaNo` — 지역 10자리 코드
- `--time` — 발표시각 (생략 시 현재 시각 기준 자동 계산)
- `--numOfRows` — 기본값 10
- `--raw` — 원본 JSON 출력

### 4) Summarize output

```
[참나무 꽃가루 위험지수]
총 1개 지점

지역코드: 4100000000  발표: 2026041706
  오늘:       낮음
  내일:       보통
  모레:       보통
  글피:       미발표
```

- `미발표`: 해당 시점에 아직 예보 미제공
  - 18시에는 당일 꽃가루 정보를 제공하지 않는다
- `없음`: 예보는 있으나 농도 0 (위험 없음)
- 결과를 표로 정리. 세로축은 알러지원 Emoji와 함께 알러지원 이름을, 가로축은 날짜로 설정

## Done when

- 요청 시기가 서비스 기간 내임을 확인했다
- 사용자가 입력한 주소를 적절한 areaNo로 변환했다
- `pollen_query.py` 출력에서 오늘~글피 지수를 요약했다

## Failure modes

- 서비스 기간 외 조회 → 조회 없이 기간 안내
- `KMA_POLLEN_API_KEY` 환경변수 미설정 + `~/.config/watch-pollen/secrets.env` 없음 → 스크립트가 오류 출력 후 종료
- 공공데이터포털의 일시적 장애 → 안내하고 종료

## Notes

- API 활용신청: https://www.data.go.kr/data/15085289/openapi.do
- serviceKey는 환경변수 또는 `~/.config/watch-pollen/secrets.env`(PERM 600)로 관리한다
- 잡초류 오퍼레이션명(`getWeedsPollenRiskndxV3`)은 오타처럼 보이나 공식 명칭이다
