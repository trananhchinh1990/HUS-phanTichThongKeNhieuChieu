"""Tải giá (từ 1971 nếu Yahoo có) đóng cửa hằng ngày của các chỉ số thị trường làm biến kiểm soát (thay cho FRED khi FRED chặn máy GitHub).

Nguồn: Yahoo Finance chart API công khai, không cần key.
Chạy: python tools/thu_du_lieu/yahoo.py
Ra:   data/nguon/thi_truong.csv (cột = mã, chỉ số = ngày giao dịch)
"""
import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).resolve().parents[2] / "data" / "nguon"
MA = {
    "^IXIC": "Nasdaq Composite",
    "^GSPC": "S&P 500",
    "^VIX": "Chỉ số biến động VIX",
    "DX-Y.NYB": "Chỉ số đô la Mỹ DXY",
    "^TNX": "Lợi suất trái phiếu Mỹ 10 năm, %",
    "^FVX": "Lợi suất trái phiếu Mỹ 5 năm, %",
    "^IRX": "Lợi suất tín phiếu Mỹ 13 tuần, % (sát lãi suất Fed)",
    "GC=F": "Vàng kỳ hạn",
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cols = []
    for ma in MA:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ma}"
        try:
            r = requests.get(url, params={"period1": 31536000, "period2": int(time.time()), "interval": "1d"},
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
            res = r.json()["chart"]["result"][0]
        except Exception as e:  # noqa: BLE001
            print(f"{ma}: lỗi {e.__class__.__name__} {getattr(r, 'status_code', '')}")
            continue
        s = pd.Series(res["indicators"]["quote"][0]["close"],
                      index=pd.to_datetime(res["timestamp"], unit="s").normalize(), name=ma, dtype=float)
        s = s[~s.index.duplicated(keep="last")]
        cols.append(s)
        print(f"{ma}: {s.notna().sum()} phiên, {s.index.min().date()} → {s.index.max().date()}")
        time.sleep(1)
    if cols:
        df = pd.concat(cols, axis=1, sort=True)
        df.index.name = "date"
        df.to_csv(OUT / "thi_truong.csv", float_format="%.6g")
        (OUT / "thi_truong_mo_ta.md").write_text("Nguồn: Yahoo Finance (giá đóng cửa ngày).\n\n| Mã | Mô tả |\n|---|---|\n"
                                                 + "\n".join(f"| `{a}` | {b} |" for a, b in MA.items()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
