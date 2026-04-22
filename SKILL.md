---
name: watch-pollen
description: 기상청 꽃가루농도위험지수 API로 도·광역시 단위의 참나무·소나무(3~6월)·잡초류(8~10월) 꽃가루 위험지수를 조회하고 오늘~글피 4일치 단계를 요약한다.
---

# watch-pollen

## What this skill does

기상청 꽃가루농도위험지수 API(`HealthWthrIdxServiceV3`)를 `scripts/pollen_query.py`로 조회해 꽃가루 위험지수를 요약한다.

- **발표 주기**: 일 2회 (06:00, 18:00 KST)
- **지수 단계**: 없음 / 낮음 / 보통 / 높음 / 매우높음
- **출력 범위**: 오늘 / 내일 / 모레 / 글피 (4일)

### 서비스 시기

| 종류 | 오퍼레이션 | 제공 기간 |
|---|---|---|
| 참나무 (oak) | `getOakPollenRiskIdxV3` | 3~6월 |
| 소나무 (pine) | `getPinePollenRiskIdxV3` | 3~6월 |
| 잡초류 (weed) | `getWeedsPollenRiskndxV3` | 8~10월 |

**시기 외 요청 규칙**: 사용자가 서비스 기간 외 조회를 요청하면 조회하지 않고 제공 기간을 안내한다.

## When to use

- "경기도 오늘 참나무 꽃가루 어때?"
- "서울 꽃가루 지수 알려줘"
- "부산 내일 소나무 꽃가루 위험한가?"

## When NOT to use

- 7월, 11~2월 참나무·소나무 조회 요청 → 제공 기간(3~6월) 안내
- 11~7월 잡초류 조회 요청 → 제공 기간(8~10월) 안내

## Prerequisites

- `python3` 3.8+
- `watch-pollen` 저장소 클론 및 `.secret` 파일 설정

## Setup

```bash
git clone https://github.com/your-org/watch-pollen $WATCH_POLLEN_HOME
cp $WATCH_POLLEN_HOME/.secret.example $WATCH_POLLEN_HOME/.secret
# .secret 에 KMA_POLLEN_API_KEY 입력
chmod 600 $WATCH_POLLEN_HOME/.secret
```

환경변수 설정 (셸 프로파일에 추가):
```bash
export WATCH_POLLEN_HOME=/path/to/watch-pollen
```

`.secret` 형식 (`.secret.example` 참고):
```
KMA_POLLEN_API_KEY=<공공데이터포털 발급 API 키>
KMA_POLLEN_API_URL=https://apis.data.go.kr/1360000/HealthWthrIdxServiceV3
```

## 지역 단위 규칙

꽃가루 API는 **도 및 광역시 단위**만 지원한다.

- 사용자가 시·군·구 이하 상세 주소를 제공하면: `"꽃가루 API는 도/광역시 단위까지만 지원합니다. [도/광역시명]으로 조회합니다."` 안내 후 상위 행정단위로 변환해 조회한다.
- 예: "수원시 영통구" → 경기도(`4100000000`)로 변환

### areaNo 코드표 (도·광역시)

| 지역 | areaNo |
|---|---|
| 서울특별시 | `1100000000` |
| 부산광역시 | `2600000000` |
| 대구광역시 | `2700000000` |
| 인천광역시 | `2800000000` |
| 광주광역시 | `2900000000` |
| 대전광역시 | `3000000000` |
| 울산광역시 | `3100000000` |
| 세종특별자치시 | `3600000000` |
| 경기도 | `4100000000` |
| 강원특별자치도 | `5100000000` |
| 충청북도 | `4300000000` |
| 충청남도 | `4400000000` |
| 전북특별자치도 | `4500000000` |
| 전라남도 | `4600000000` |
| 경상북도 | `4700000000` |
| 경상남도 | `4800000000` |
| 제주특별자치도 | `5000000000` |

## Workflow

### 1. 시기 확인

오늘 날짜 기준으로 요청된 꽃가루 종류의 서비스 기간인지 확인한다. 범위 외면 조회 없이 안내한다.

### 2. 지역 변환

사용자 입력에서 도·광역시를 추출해 areaNo로 변환한다. 시군구 이하 상세 주소는 사용하지 않는다.

### 3. 발표 시각 결정

KST 현재 시각 기준 가장 최근 발표 시각(06 또는 18)을 선택한다.

- 06:00 이후 ~ 17:59: `time = YYYYMMDD06`
- 18:00 이후: `time = YYYYMMDD18`
- 06:00 이전: 전날 `YYYYMMDD18`

### 4. pollen_query.py 실행

```bash
python3 $WATCH_POLLEN_HOME/scripts/pollen_query.py \
  --type oak \
  --areaNo 4100000000 \
  --time 2026041706
```

옵션:
- `--type` — `oak` / `pine` / `weed`
- `--areaNo` — 도·광역시 10자리 코드
- `--time` — 발표시각 `YYYYMMDDHH` (HH = 06 또는 18)
- `--numOfRows` — 기본값 10
- `--raw` — 원본 JSON 출력

### 5. 출력 해석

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
- `없음`: 예보는 있으나 농도 0 (위험 없음)

## Done when

- 요청 시기가 서비스 기간 내임을 확인했다
- 도·광역시 단위 areaNo로 변환했다
- `pollen_query.py` 출력에서 오늘~글피 지수를 요약했다

## Failure modes

- 서비스 기간 외 조회 → 조회 없이 기간 안내
- `.secret` 미설정 → `KMA_POLLEN_API_KEY가 .secret 파일에 없습니다` 오류
- API 미활용신청 → HTTP 500 `Unexpected errors`
- 시군구 이하 주소 입력 → 도·광역시로 변환 후 진행

## Notes

- API 활용신청: https://www.data.go.kr/data/15085289/openapi.do
- `WATCH_POLLEN_HOME` 미설정 시 스크립트 위치 기준(`scripts/../.secret`)으로 fallback
- serviceKey는 `.secret` 파일에서만 관리하며 클라이언트에 노출하지 않는다
- 잡초류 오퍼레이션명(`getWeedsPollenRiskndxV3`)은 오타처럼 보이나 공식 명칭이다
