"""Tải chỉ số on-chain về ví lớn và cú sốc cung từ BGeometrics (bitcoin-data.com), gói miễn phí, không cần key.

Giới hạn gói miễn phí: 10 request/giờ, 15 request/ngày, chỉ trả về 4 năm gần nhất.
Vì vậy mỗi lần chạy chỉ gọi tối đa 10 endpoint, và GỘP với file đã có (giữ ngày cũ, cập nhật ngày mới),
nên chạy đều hằng tuần thì lịch sử sẽ dài dần ra quá 4 năm.

Chạy: python tools/thu_du_lieu/bgeometrics.py
Ra:   data/nguon/bgeometrics/<endpoint>.csv (cột d = ngày, các cột số giữ nguyên tên gốc của API)
"""
import sys
import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).resolve().parents[2] / "data" / "nguon" / "bgeometrics"
BASE = "https://bitcoin-data.com/v1/"
ENDPOINT = {
    "coins-addr-10K-BTC": "Tổng BTC trong các địa chỉ giữ > 10.000 BTC",
    "coins-addr-10K-1K-BTC": "Tổng BTC trong các địa chỉ giữ 1.000–10.000 BTC",
    "coins-addr-1K-100-BTC": "Tổng BTC trong các địa chỉ giữ 100–1.000 BTC",
    "balance-addr-10K-BTC": "Số địa chỉ giữ > 10.000 BTC",
    "balance-addr-10K-1K-BTC": "Số địa chỉ giữ 1.000–10.000 BTC",
    "cdd": "Coin Days Destroyed: tổng (số BTC × số ngày nằm im) của các coin được tiêu trong ngày",
    "hodl-waves-supply": "Tỷ trọng cung theo tuổi UTXO (HODL waves)",
    "etf-flow-btc": "Dòng BTC ròng vào/ra các ETF Bitcoin giao ngay",
    "btc-liquidations-1d": "Giá trị thanh lý hợp đồng phái sinh BTC trong ngày",
    "sopr": "SOPR: tỷ số giá bán / giá mua của coin được tiêu trong ngày",
    "funding-rate": "Funding rate hợp đồng vĩnh cửu BTC (đòn bẩy phe mua / phe bán)",
    "open-interest-futures": "Open interest hợp đồng tương lai BTC",
    "etf-btc-total": "Tổng BTC do các ETF Bitcoin giao ngay nắm giữ",
}
MOI_NGAY = 5   # bỏ qua endpoint đã có số liệu trong 5 ngày gần đây, để dành lượt gọi miễn phí cho endpoint khác


def lay(ep):
    for i in range(3):
        try:
            r = requests.get(BASE + ep, timeout=60, headers={"User-Agent": "HUS-bai-tap-thong-ke/1.0"})
        except requests.RequestException as e:
            print(f"{ep}: lỗi mạng {e.__class__.__name__}")
            time.sleep(10)
            continue
        if r.status_code == 200:
            return r.json()
        print(f"{ep}: HTTP {r.status_code} {r.text[:120]!r}")
        if r.status_code == 429:
            return "het_luot"
        time.sleep(10)
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    goi = 0
    for ep, mota in ENDPOINT.items():
        f = OUT / f"{ep}.csv"
        if f.exists():
            cuoi = pd.read_csv(f, usecols=["d"])["d"].max()
            if pd.Timestamp(cuoi) >= pd.Timestamp.today().normalize() - pd.Timedelta(days=MOI_NGAY):
                print(f"{ep}: đã có đến {cuoi}, bỏ qua lần này")
                continue
        if goi >= 9:
            print("Đã dùng 9 lượt trong lần chạy này (giới hạn miễn phí 10/giờ), các endpoint còn lại để lần sau.")
            break
        goi += 1
        js = lay(ep)
        if js == "het_luot":
            print("Hết lượt gọi miễn phí, dừng; lần chạy sau sẽ tiếp tục.")
            break
        if not js:
            continue
        moi = pd.json_normalize(js)
        if "d" not in moi.columns:
            print(f"{ep}: không có cột d, các cột = {list(moi.columns)[:10]}")
            continue
        moi = moi.drop(columns=[c for c in ("unixTs",) if c in moi.columns])
        if f.exists():
            cu = pd.read_csv(f, dtype={"d": str})
            moi = pd.concat([cu, moi]).drop_duplicates("d", keep="last")
        moi = moi.sort_values("d")
        moi.to_csv(f, index=False)
        print(f"{ep}: {len(moi)} ngày, {moi['d'].iloc[0]} → {moi['d'].iloc[-1]}, cột = {[c for c in moi.columns if c != 'd'][:8]}")
        time.sleep(3)
    (OUT / "mo_ta.md").write_text(
        "Nguồn: BGeometrics, https://bitcoin-data.com/v1/ (gói miễn phí).\n\n| File | Ý nghĩa |\n|---|---|\n"
        + "\n".join(f"| `{a}.csv` | {b} |" for a, b in ENDPOINT.items()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
