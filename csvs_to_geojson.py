#!/usr/bin/env python3
import csv, json, sys, glob, os

# 사용법:
# python csvs_to_geojson.py data/csv data/data.json
# (인자 생략 시 위 경로 기본값 사용)

indir = sys.argv[1] if len(sys.argv) > 1 else "data/csv"
out_json = sys.argv[2] if len(sys.argv) > 2 else "data/data.json"

def to_float(x):
    try:
        return float(x)
    except:
        return None

features = []
seen = set()  # 중복 제거(대략적인) 키

# indir 안의 모든 CSV 순회
for path in glob.glob(os.path.join(indir, "*.csv")):
    label = os.path.splitext(os.path.basename(path))[0]  # src 라벨로 사용
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            lat = to_float(row.get("lat") or row.get("latitude"))
            lng = to_float(row.get("lng") or row.get("lon") or row.get("long") or row.get("longitude"))
            if lat is None or lng is None:
                continue

            # 좌표/주소 기반 중복 제거(느슨하게)
            lat_r = round(lat, 5)
            lng_r = round(lng, 5)
            addr = (row.get("address") or "").strip()
            dedup_key = (lat_r, lng_r, addr)
            if dedup_key in seen:
                continue
            seen.add(dedup_key)

            eta_raw = row.get("eta_minutes") or row.get("eta")
            eta = to_float(eta_raw) if (eta_raw not in (None, "")) else None

            features.append({
                "type": "Feature",
                "geometry": { "type": "Point", "coordinates": [ round(lng, 6), round(lat, 6) ] },
                "properties": {
                    "name": row.get("name", "") or "",
                    "address": addr,
                    "usage": row.get("usage", "") or "",
                    "eta": eta,
                    "src": label  # 이 포인트가 어느 CSV에서 왔는지 표시
                }
            })

fc = { "type": "FeatureCollection", "features": features }
os.makedirs(os.path.dirname(out_json), exist_ok=True)
with open(out_json, "w", encoding="utf-8") as out:
    json.dump(fc, out, ensure_ascii=False, separators=(",", ":"))

print(f"Combined {len(features)} features -> {out_json}")
