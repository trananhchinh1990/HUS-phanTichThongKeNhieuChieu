"""Tải giá đóng cửa đã điều chỉnh (cổ tức, chia tách) của một rổ ETF Mỹ để phân tích nhiều chiều chu kỳ chứng khoán.

Nguồn: Yahoo Finance chart API công khai, không cần key.
Chạy: python tools/thu_du_lieu/chung_khoan.py
Ra:   data/nguon/chung_khoan.csv (cột = mã, chỉ số = ngày giao dịch), data/nguon/chung_khoan_mo_ta.md
"""
import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).resolve().parents[2] / "data" / "nguon"
MA = {
    "SPY": "S&P 500 (ETF)",
    "XLB": "Ngành vật liệu", "XLE": "Ngành năng lượng", "XLF": "Ngành tài chính", "XLI": "Ngành công nghiệp",
    "XLK": "Ngành công nghệ", "XLP": "Ngành hàng tiêu dùng thiết yếu", "XLU": "Ngành điện nước",
    "XLV": "Ngành y tế", "XLY": "Ngành tiêu dùng không thiết yếu",
    "IWM": "Cổ phiếu vốn hóa nhỏ Russell 2000", "QQQ": "Nasdaq 100",
    "TLT": "Trái phiếu Mỹ dài hạn (20 năm+)", "IEF": "Trái phiếu Mỹ trung hạn (7-10 năm)",
    "GLD": "Vàng", "EFA": "Cổ phiếu phát triển ngoài Mỹ", "EEM": "Cổ phiếu thị trường mới nổi",
    "EWJ": "Nhật Bản", "EWZ": "Brazil", "FXI": "Trung Quốc (đại lục, large cap)",
    "VNM": "Việt Nam (ETF VanEck)",
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cols = []
    for ma in MA:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ma}"
        try:
            r = requests.get(url, params={"period1": 631152000, "period2": int(time.time()), "interval": "1d",
                                          "events": "div,splits"},
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
            res = r.json()["chart"]["result"][0]
            adj = res["indicators"]["adjclose"][0]["adjclose"]
        except Exception as e:  # noqa: BLE001
            print(f"{ma}: lỗi {e.__class__.__name__} {getattr(r, 'status_code', '')}")
            continue
        s = pd.Series(adj, index=pd.to_datetime(res["timestamp"], unit="s").normalize(), name=ma, dtype=float)
        s = s[~s.index.duplicated(keep="last")]
        cols.append(s)
        print(f"{ma}: {s.notna().sum()} phiên, {s.index.min().date()} → {s.index.max().date()}")
        time.sleep(1)
    if cols:
        df = pd.concat(cols, axis=1, sort=True)
        df.index.name = "date"
        df.to_csv(OUT / "chung_khoan.csv", float_format="%.6g")
        (OUT / "chung_khoan_mo_ta.md").write_text(
            "Nguồn: Yahoo Finance, giá đóng cửa đã điều chỉnh cổ tức và chia tách.\n\n| Mã | Mô tả |\n|---|---|\n"
            + "\n".join(f"| `{a}` | {b} |" for a, b in MA.items()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
