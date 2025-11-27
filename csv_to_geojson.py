#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Project layout:
.
├─ csv_to_geojson.py       ← 이 파일
└─ data/
   ├─ csv/                 ← 여기에 *.csv (복수 파일 가능)
   └─ data.json            ← 출력 GeoJSON

고정 스키마(헤더):
name,address,usage,area,rent,lat,lng,ride,w1,t1,w2,board,drop,interval,price_per_py_m,exp_time,efficiency
"""

import argparse, csv, json, os, sys, glob
from typing import Dict, List, Optional

REQUIRED = [
    "name","address","usage","area","rent","lat","lng","ride","w1","t1","w2",
    "board","drop","interval","price_per_py_m","exp_time","efficiency",
]

def to_float(x: Optional[str]) -> Optional[float]:
    if x is None: return None
    if isinstance(x, str):
        x = x.strip().replace(",", "")
        if x == "": return None
    try:
        return float(x)
    except:
        return None

def read_csv_rows(path: str, encoding: str = "utf-8-sig"):
    try:
        f = open(path, newline="", encoding=encoding)
    except UnicodeDecodeError:
        f = open(path, newline="", encoding="utf-8")
    with f:
        r = csv.DictReader(f)
        if not r.fieldnames:
            return
        for row in r:
            yield { (k.strip() if isinstance(k,str) else k): (v.strip() if isinstance(v,str) else v)
                    for k, v in row.items() }

def build_feature(row: Dict[str,str], coord_prec: int) -> Optional[Dict]:
    lat = to_float(row.get("lat"))
    lng = to_float(row.get("lng"))
    if lat is None or lng is None:
        return None
    props = {
        "name": row.get("name",""),
        "address": row.get("address",""),
        "usage": row.get("usage",""),
        "area": to_float(row.get("area")),
        "rent": row.get("rent",""),
        "ride": row.get("ride",""),
        "w1": to_float(row.get("w1")),
        "t1": to_float(row.get("t1")),
        "w2": to_float(row.get("w2")),
        "board": row.get("board",""),
        "drop": row.get("drop",""),
        "interval": to_float(row.get("interval")),
        "price_per_py_m": to_float(row.get("price_per_py_m")),
        "exp_time": to_float(row.get("exp_time")),
        "efficiency": to_float(row.get("efficiency")),
    }
    return {
        "type": "Feature",
        "geometry": { "type": "Point",
            "coordinates": [round(lng, coord_prec), round(lat, coord_prec)] },
        "properties": props,
    }

def collect_csv_files(input_dir: str, recursive: bool) -> List[str]:
    if os.path.isfile(input_dir):
        return [input_dir]
    pattern = "**/*.csv" if recursive else "*.csv"
    return sorted(glob.glob(os.path.join(input_dir, pattern), recursive=recursive))

def main():
    parser = argparse.ArgumentParser(description="CSV(s) → data/data.json 변환기")
    parser.add_argument("--input-dir", default="data/csv", help="CSV 폴더 또는 단일 CSV (기본: data/csv)")
    parser.add_argument("--output", default="data/data.json", help="출력 GeoJSON 경로 (기본: data/data.json)")
    parser.add_argument("--encoding", default="utf-8-sig", help="CSV 인코딩(기본: utf-8-sig)")
    parser.add_argument("--precision", type=int, default=6, help="좌표 반올림 자릿수(기본 6)")
    parser.add_argument("--dedupe", action="store_true", help="좌표+주소 기반 중복 제거")
    parser.add_argument("--recursive", action="store_true", help="하위 폴더까지 *.csv 재귀 탐색")
    
    # HTML 관련 인자(--title, --no-html)는 삭제되었습니다.
    args = parser.parse_args()

    csv_files = collect_csv_files(args.input_dir, args.recursive)
    if not csv_files:
        print(f"[error] CSV를 찾지 못했습니다: {args.input_dir}", file=sys.stderr)
        sys.exit(2)

    features: List[Dict] = []
    seen = set()  # (lat5, lng5, address)

    total_rows = 0
    skipped_no_coord = 0
    schema_checked = False

    for path in csv_files:
        for row in read_csv_rows(path, args.encoding):
            if not schema_checked:
                missing = [c for c in REQUIRED if c not in row.keys()]
                if missing:
                    print(f"[warn] 스키마 누락 컬럼: {missing} (처리는 계속합니다)", file=sys.stderr)
                schema_checked = True

            total_rows += 1
            f = build_feature(row, args.precision)
            if f is None:
                skipped_no_coord += 1
                continue

            if args.dedupe:
                lat = f["geometry"]["coordinates"][1]
                lng = f["geometry"]["coordinates"][0]
                addr = f["properties"].get("address","")
                key = (round(lat,5), round(lng,5), addr)
                if key in seen:
                    continue
                seen.add(key)

            features.append(f)

    geo = {"type": "FeatureCollection", "features": features}
    
    # 출력 경로의 디렉토리가 없으면 생성
    os.makedirs(os.path.dirname(os.path.abspath(args.output)) or ".", exist_ok=True)
    
    with open(args.output, "w", encoding="utf-8") as out:
        json.dump(geo, out, ensure_ascii=False, separators=(",",":"))

    print(f"[done] files: {len(csv_files)}  rows: {total_rows}  features: {len(features)}  skipped(no coords): {skipped_no_coord}")
    print(f"[out]  {os.path.abspath(args.output)}")

if __name__ == "__main__":
    main()