"""Chuẩn bị dữ liệu Bitcoin (Coin Metrics Community) cho bài tập thống kê nhiều chiều.

Chạy:  python data/prepare_btc.py
Vào:   data/raw/btc_coinmetrics.csv   (bản gốc tải từ github.com/coinmetrics/data)
Ra:    data/btc_daily.csv, data/btc_weekly.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "btc_coinmetrics.csv"

COLS = [
    "PriceUSD", "CapMrktCurUSD", "CapMVRVCur",
    "AdrActCnt", "AdrBalCnt", "TxCnt", "TxTfrCnt",
    "HashRate", "BlkCnt", "IssTotNtv", "FeeTotNtv", "SplyCur",
    "FlowInExNtv", "FlowOutExNtv", "SplyExNtv",
]
# Các lần halving (ngày đào được block halving)
HALVINGS = pd.to_datetime(["2012-11-28", "2016-07-09", "2020-05-11", "2024-04-20"])

# Cột cộng dồn khi gộp tuần; còn lại lấy trung bình, riêng giá/vốn hoá/cung lấy giá trị cuối tuần
SUM_COLS = ["TxCnt", "TxTfrCnt", "BlkCnt", "IssTotNtv", "FeeTotNtv", "FlowInExNtv", "FlowOutExNtv"]
LAST_COLS = ["PriceUSD", "CapMrktCurUSD", "CapMVRVCur", "SplyCur", "SplyExNtv", "AdrBalCnt"]
MEAN_COLS = ["AdrActCnt", "HashRate"]


def add_cycle(df: pd.DataFrame) -> pd.DataFrame:
    idx = np.searchsorted(HALVINGS.values, df.index.values, side="right")
    df["chu_ky"] = idx  # 0: trước halving 1; k: sau halving thứ k
    last = pd.Series([HALVINGS[i - 1] if i > 0 else pd.NaT for i in idx], index=df.index)
    df["ngay_sau_halving"] = (df.index.to_series() - last).dt.days
    return df


def main() -> None:
    raw = pd.read_csv(RAW, parse_dates=["time"]).set_index("time")
    d = raw[COLS].copy()
    # Giữ giai đoạn mọi cột đều có số liệu
    d = d.dropna(how="any")
    d["NetFlowExNtv"] = d["FlowInExNtv"] - d["FlowOutExNtv"]
    d["log_return"] = np.log(d["PriceUSD"]).diff()
    d = add_cycle(d)
    d.index.name = "date"
    d.to_csv(HERE / "btc_daily.csv", float_format="%.8g")

    agg = {c: "sum" for c in SUM_COLS} | {c: "last" for c in LAST_COLS} | {c: "mean" for c in MEAN_COLS}
    w = d[list(agg)].resample("W-SUN").agg(agg)
    # bỏ tuần đầu/cuối không đủ 7 ngày
    n = d["PriceUSD"].resample("W-SUN").count()
    w = w[n == 7]
    w["NetFlowExNtv"] = w["FlowInExNtv"] - w["FlowOutExNtv"]
    w["log_return"] = np.log(w["PriceUSD"]).diff()
    w = add_cycle(w)
    w.index.name = "week_end"
    w.to_csv(HERE / "btc_weekly.csv", float_format="%.8g")

    print(f"daily : {len(d)} dòng, {d.index.min().date()} → {d.index.max().date()}")
    print(f"weekly: {len(w)} dòng, {w.index.min().date()} → {w.index.max().date()}")


if __name__ == "__main__":
    main()
