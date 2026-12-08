"""抓取 HKMA 隔夜 HIBOR 定盘价、当日值、最优惠利率 P 与美国联邦基金利率。

数据起点：2006-01-03（HKMA 定盘价 ir_overnight 字段最早有值日）。
所有输出写回脚本所在目录，供 build_chart.py 使用。
"""
import bisect
import csv
import json
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
HK_TODAY = datetime.now(timezone(timedelta(hours=8))).date()
START = date(2006, 1, 3)

API = ("https://api.hkma.gov.hk/public/market-data-and-statistics/"
       "monthly-statistical-bulletin/er-ir/hk-interbank-ir-daily"
       "?segment=hibor.fixing&offset=0&pagesize=10000")
DAILY_API = ("https://api.hkma.gov.hk/public/market-data-and-statistics/"
             "daily-monetary-statistics/daily-figures-interbank-liquidity"
             "?offset=0&pagesize=10000")
PRIME_API = ("https://api.hkma.gov.hk/public/market-data-and-statistics/"
             "monthly-statistical-bulletin/er-ir/hkd-ir-effdates"
             "?offset=0&pagesize=1000")
FRED_DFF = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFF&cosd=2000-01-01"


def fetch_json(url):
    with urllib.request.urlopen(url, timeout=180) as resp:
        data = json.load(resp)
    assert data["header"]["success"], data["header"]
    return data["result"]["records"]


def forward_fill(records, date_key, value_key, target_date, default=None):
    dates = [r[0] for r in records]
    i = bisect.bisect_right(dates, target_date) - 1
    return records[i][1] if i >= 0 else default


# 1. 隔夜 HIBOR 定盘价（HKAB，11:15）
rows = []
for r in fetch_json(API):
    d = date.fromisoformat(r["end_of_day"])
    v = r.get("ir_overnight")
    v1m = r.get("ir_1m")
    if d >= START and v is not None and v1m is not None:
        rows.append({"date": d.isoformat(), "hibor": round(float(v), 5),
                     "hibor_1m": round(float(v1m), 5)})
rows.sort(key=lambda x: x["date"])
assert rows, "no HIBOR fixing data"

# 2. 当日值（HKMA 每日流动性接口，非定盘口径，2002 年起）
daily_records = sorted(
    [(r["end_of_date"], round(float(r["hibor_overnight"]), 5))
     for r in fetch_json(DAILY_API)
     if r.get("hibor_overnight") is not None],
    key=lambda x: x[0],
)
for row in rows:
    row["hibor_daily"] = forward_fill(daily_records, 0, 1, row["date"])

# 3. 最优惠利率 P（汇丰所报，按生效日期）
prime_records = sorted(
    [(r["effect_date"], float(r["best_lending_rate"]))
     for r in fetch_json(PRIME_API)
     if r.get("best_lending_rate") is not None],
    key=lambda x: x[0],
)
for row in rows:
    prime = forward_fill(prime_records, 0, 1, row["date"])
    assert prime is not None, "no prime rate before " + row["date"]
    row["prime"] = prime
    row["prime_date"] = forward_fill(
        [(d, d) for d, _ in prime_records], 0, 1, row["date"]
    )
    row["spread_bp"] = round((prime - row["hibor"]) * 100, 2)

# 4. 美国联邦基金有效利率（FRED DFF）
with urllib.request.urlopen(FRED_DFF, timeout=180) as resp:
    dff_lines = resp.read().decode("utf-8-sig").splitlines()
dff_records = [(r[0], float(r[1])) for r in csv.reader(dff_lines[1:])
               if len(r) >= 2 and r[1] not in ("", ".")]
for row in rows:
    ff = forward_fill(dff_records, 0, 1, row["date"])
    assert ff is not None, "no DFF before " + row["date"]
    row["us_ff"] = ff

fields = ["date", "hibor", "hibor_1m", "hibor_daily", "prime", "prime_date", "spread_bp", "us_ff"]
with open(BASE / "hibor_overnight_20y.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)

with open(BASE / "hibor_overnight_20y.json", "w", encoding="utf-8") as f:
    json.dump({
        "source": "HKMA HIBOR fixing (overnight + 1-month) + daily figure + HSBC prime; FRED DFF",
        "api": API,
        "daily_api": DAILY_API,
        "prime_api": PRIME_API,
        "fred_api": FRED_DFF,
        "fetched_at": HK_TODAY.isoformat(),
        "start": rows[0]["date"],
        "end": rows[-1]["date"],
        "count": len(rows),
        "data": rows,
    }, f, ensure_ascii=False)

print("records:", len(rows))
print("range:", rows[0]["date"], "->", rows[-1]["date"])
print("latest:", rows[-1])
print("daily first:", next((r["date"] for r in rows if r["hibor_daily"] is not None), None))
print("max:", max(rows, key=lambda x: x["hibor"]))
print("min:", min(rows, key=lambda x: x["hibor"]))
