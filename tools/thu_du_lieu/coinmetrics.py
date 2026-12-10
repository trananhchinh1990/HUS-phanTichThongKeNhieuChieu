"""Tải mọi chỉ số Coin Metrics Community (miễn phí, không cần key) cho các tài sản, tần suất ngày.

Chạy: python tools/thu_du_lieu/coinmetrics.py btc eth
Ra:   data/nguon/coinmetrics_<asset>.csv, data/nguon/coinmetrics_<asset>_danh_muc.json
"""
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

API = "https://community-api.coinmetrics.io/v4"
OUT = Path(__file__).resolve().parents[2] / "data" / "nguon"
S = requests.Session()
S.headers["User-Agent"] = "HUS-phanTichThongKeNhieuChieu (bai tap thong ke)"


def get(url, params=None, tries=5):
    for i in range(tries):
        r = S.get(url, params=params, timeout=120)
        if r.status_code == 429:
            time.sleep(10 * (i + 1))
            continue
        time.sleep(0.7)  # giới hạn community: ~10 yêu cầu / 6 giây
        return r
    return r


def catalog(asset):
    r = get(f"{API}/catalog-v2/asset-metrics", {"assets": asset, "page_size": 10000})
    r.raise_for_status()
    ms = []
    for row in r.json().get("data", []):
        for m in row.get("metrics", []):
            if any(f.get("frequency") == "1d" for f in m.get("frequencies", [])):
                ms.append(m["metric"])
    return sorted(set(ms))


def fetch(asset, metrics):
    """Tải một nhóm chỉ số; trả về (DataFrame, danh sách chỉ số bị từ chối)."""
    params = {"assets": asset, "metrics": ",".join(metrics), "frequency": "1d",
              "page_size": 10000, "start_time": "2009-01-01", "ignore_forbidden_errors": "true",
              "ignore_unsupported_errors": "true"}
    rows, url = [], f"{API}/timeseries/asset-metrics"
    r = get(url, params)
    if r.status_code != 200:
        if len(metrics) == 1:
            return None, metrics
        h = len(metrics) // 2
        a, ba = fetch(asset, metrics[:h])
        b, bb = fetch(asset, metrics[h:])
        dfs = [d for d in (a, b) if d is not None]
        return (pd.concat(dfs, axis=1) if dfs else None), ba + bb
    j = r.json()
    rows += j.get("data", [])
    while j.get("next_page_url"):
        r = get(j["next_page_url"])
        if r.status_code != 200:
            break
        j = r.json()
        rows += j.get("data", [])
    if not rows:
        return None, []
    df = pd.DataFrame(rows).drop(columns=["asset"], errors="ignore")
    df["time"] = pd.to_datetime(df["time"]).dt.tz_localize(None).dt.normalize()
    df = df.set_index("time").apply(pd.to_numeric, errors="coerce")
    return df, []


def main(assets):
    OUT.mkdir(parents=True, exist_ok=True)
    for asset in assets:
        ms = catalog(asset)
        print(f"{asset}: danh mục community có {len(ms)} chỉ số tần suất ngày", flush=True)
        parts, bad = [], []
        for i in range(0, len(ms), 20):
            df, b = fetch(asset, ms[i:i + 20])
            bad += b
            if df is not None:
                parts.append(df)
            print(f"  nhóm {i // 20 + 1}: {0 if df is None else df.shape[1]} cột", flush=True)
        full = pd.concat(parts, axis=1)
        full = full.loc[:, ~full.columns.duplicated()].sort_index()
        full = full.dropna(axis=1, how="all")
        full.index.name = "time"
        full.to_csv(OUT / f"coinmetrics_{asset}.csv", float_format="%.10g")
        (OUT / f"coinmetrics_{asset}_danh_muc.json").write_text(json.dumps(
            {"chi_so_trong_danh_muc": ms, "da_tai": list(full.columns), "bi_tu_choi": bad,
             "tu": str(full.index.min().date()), "den": str(full.index.max().date())},
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{asset}: {full.shape[0]} ngày × {full.shape[1]} chỉ số, {full.index.min().date()} → {full.index.max().date()}; từ chối {len(bad)}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["btc"])
