"""Tải chuỗi vĩ mô từ FRED (Fed St. Louis), dạng CSV công khai, không cần key.

Chạy: python tools/thu_du_lieu/fred.py
Ra:   data/nguon/fred.csv (cột = mã chuỗi, chỉ số = ngày quan sát; tần suất gốc giữ nguyên, ô trống khi chưa có số)
"""
import io
import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).resolve().parents[2] / "data" / "nguon"
CHUOI = {
    "M2SL": "Cung tiền M2 Mỹ, tỷ USD, tháng, đã điều chỉnh mùa vụ",
    "WALCL": "Tổng tài sản của Fed, triệu USD, tuần",
    "FEDFUNDS": "Lãi suất quỹ liên bang hiệu dụng, %, tháng",
    "DGS10": "Lợi suất trái phiếu Mỹ 10 năm, %, ngày",
    "DTWEXBGS": "Chỉ số USD danh nghĩa rộng, ngày",
    "NASDAQCOM": "Chỉ số Nasdaq Composite, ngày",
    "VIXCLS": "Chỉ số biến động VIX, ngày",
    "RRPONTSYD": "Repo ngược qua đêm của Fed, tỷ USD, ngày",
    "WTREGEN": "Số dư tài khoản Kho bạc tại Fed (TGA), tỷ USD, tuần",
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cols = []
    for sid in CHUOI:
        r = None
        for i in range(2):
            try:
                r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": sid}, timeout=30,
                                 headers={"User-Agent": "Mozilla/5.0 (HUS bai tap thong ke)"})
            except requests.RequestException as e:
                print(f"{sid}: lỗi mạng {e.__class__.__name__}")
                r = None
            if r is not None and r.status_code == 200 and r.text[:20].lower().startswith(("observation_date", "date")):
                break
            time.sleep(5)
        else:
            print(f"{sid}: không tải được")
            if not cols and sid == list(CHUOI)[1]:
                print("Hai chuỗi đầu đều hỏng: FRED đang chặn máy GitHub, bỏ qua FRED lần này.")
                return
            continue
        s = pd.read_csv(io.StringIO(r.text), na_values=["."])
        s = s.set_index(s.columns[0])[sid]
        s.index = pd.to_datetime(s.index)
        cols.append(s)
        print(f"{sid}: {s.notna().sum()} quan sát, {s.dropna().index.min().date()} → {s.dropna().index.max().date()}")
        time.sleep(1)
    if not cols:
        return
    df = pd.concat(cols, axis=1).sort_index()
    df.index.name = "date"
    df.to_csv(OUT / "fred.csv", float_format="%.10g")
    (OUT / "fred_mo_ta.md").write_text("| Mã | Mô tả |\n|---|---|\n" + "\n".join(f"| `{a}` | {b} |" for a, b in CHUOI.items()) + "\n",
                                       encoding="utf-8")


if __name__ == "__main__":
    main()
