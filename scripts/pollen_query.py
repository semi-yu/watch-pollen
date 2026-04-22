#!/usr/bin/env python3
"""
기상청 꽃가루농도위험지수 조회 스크립트
사용법: python3 pollen_query.py --type oak --areaNo 4100000000 --time 2026041706
"""

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

KST = timezone(timedelta(hours=9))


def latest_announcement_time() -> str:
    now = datetime.now(KST)
    if now.hour >= 18:
        return now.strftime("%Y%m%d18")
    elif now.hour >= 6:
        return now.strftime("%Y%m%d06")
    else:
        yesterday = now - timedelta(days=1)
        return yesterday.strftime("%Y%m%d18")

BASE_URL = "https://apis.data.go.kr/1360000/HealthWthrIdxServiceV3"

OPERATIONS = {
    "oak":  "getOakPollenRiskIdxV3",
    "pine": "getPinePollenRiskIdxV3",
    "weed": "getWeedsPollenRiskndxV3",
}

GRADE = {"0": "없음", "1": "낮음", "2": "보통", "3": "높음", "4": "매우높음"}
TYPE_KO = {"oak": "참나무", "pine": "소나무", "weed": "잡초류"}


def load_secret(secret_path: Path) -> dict:
    result = {}
    if not secret_path.exists():
        return result
    for line in secret_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        idx = line.find("=")
        if idx == -1:
            continue
        result[line[:idx].strip()] = line[idx + 1:].strip()
    return result


def fetch_pollen(operation: str, service_key: str, area_no: str, time: str,
                 num_of_rows: int = 10, page_no: int = 1,
                 data_type: str = "JSON") -> dict:
    params = urllib.parse.urlencode({
        "serviceKey": service_key,
        "numOfRows": num_of_rows,
        "pageNo": page_no,
        "dataType": data_type,
        "areaNo": area_no,
        "time": time,
    })
    url = f"{BASE_URL}/{operation}?{params}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body)


def grade_label(value: str) -> str:
    if value == "" or value is None:
        return "미발표"
    return GRADE.get(str(value), str(value))


def format_response(raw: dict, pollen_type: str) -> str:
    try:
        header = raw["response"]["header"]
        if header["resultCode"] != "00":
            return f"오류: [{header['resultCode']}] {header['resultMsg']}"

        body = raw["response"]["body"]
        items = body["items"]["item"]
        if not isinstance(items, list):
            items = [items]

        type_ko = TYPE_KO.get(pollen_type, pollen_type)
        lines = [f"[{type_ko} 꽃가루 위험지수]"]
        lines.append(f"총 {body['totalCount']}개 지점")
        lines.append("")

        for item in items:
            area = item.get("areaNo", "-")
            date = item.get("date", "-")
            today     = grade_label(item.get("today", ""))
            tomorrow  = grade_label(item.get("tomorrow", ""))
            day2      = grade_label(item.get("dayaftertomorrow", ""))
            day3      = grade_label(item.get("twodaysaftertomorrow", ""))
            lines.append(f"지역코드: {area}  발표: {date}")
            lines.append(f"  오늘:       {today}")
            lines.append(f"  내일:       {tomorrow}")
            lines.append(f"  모레:       {day2}")
            lines.append(f"  글피:       {day3}")

        return "\n".join(lines)

    except (KeyError, TypeError) as e:
        return f"응답 파싱 실패: {e}\n원본: {json.dumps(raw, ensure_ascii=False, indent=2)}"


def main():
    parser = argparse.ArgumentParser(description="기상청 꽃가루농도위험지수 조회")
    parser.add_argument("--type", choices=["oak", "pine", "weed"], default="oak",
                        help="꽃가루 종류: oak(참나무) / pine(소나무) / weed(잡초류)")
    parser.add_argument("--areaNo", default="", help="행정구역코드 10자리 (빈값: 전체)")
    parser.add_argument("--time", default=None, help="발표시각 YYYYMMDDHH (예: 2026041706), 생략 시 현재 시각 기준 자동 계산")
    parser.add_argument("--numOfRows", type=int, default=10)
    parser.add_argument("--pageNo", type=int, default=1)
    parser.add_argument("--raw", action="store_true", help="원본 JSON 출력")
    args = parser.parse_args()

    time = args.time or latest_announcement_time()

    service_key = os.environ.get("KMA_POLLEN_API_KEY", "")
    if not service_key:
        secrets_env = Path.home() / ".config" / "watch-pollen" / "secrets.env"
        service_key = load_secret(secrets_env).get("KMA_POLLEN_API_KEY", "")

    if not service_key:
        print("오류: KMA_POLLEN_API_KEY가 환경변수 또는 ~/.config/watch-pollen/secrets.env에 없습니다.", file=sys.stderr)
        sys.exit(1)

    operation = OPERATIONS[args.type]

    print(f"요청: {BASE_URL}/{operation}")
    print(f"  areaNo={args.areaNo or '(전체)'}  time={time}  type={args.type}")
    print()

    try:
        raw = fetch_pollen(
            operation=operation,
            service_key=service_key,
            area_no=args.areaNo,
            time=time,
            num_of_rows=args.numOfRows,
            page_no=args.pageNo,
        )
    except Exception as e:
        print(f"요청 실패: {e}", file=sys.stderr)
        sys.exit(1)

    if args.raw:
        print(json.dumps(raw, ensure_ascii=False, indent=2))
    else:
        print(format_response(raw, args.type))


if __name__ == "__main__":
    main()
