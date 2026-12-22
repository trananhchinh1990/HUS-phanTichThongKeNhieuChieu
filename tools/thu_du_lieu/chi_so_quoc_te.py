"""VN-Index và chỉ số chứng khoán chính của các nước (nội tệ) cho mô hình thời gian về đỉnh cũ.

VN-Index: thử lần lượt nhiều nguồn công khai, ghi MỌI nguồn lấy được để đối chiếu chéo.
Các nước khác: Yahoo Finance chart API.
Ra: data/nguon/vnindex.csv (cột = nguồn), data/nguon/chi_so_quoc_te.csv, chi_so_quoc_te_mo_ta.md
"""
import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).resolve().parents[2] / "data" / "nguon"
UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
NAY = int(time.time()) + 86400
CS = {
    "^GSPC": ("US", "Mỹ"), "^GSPTSE": ("CA", "Canada"), "^FTSE": ("GB", "Anh"), "^GDAXI": ("DE", "Đức (gồm cổ tức)"),
    "^FCHI": ("FR", "Pháp"), "^SSMI": ("CH", "Thụy Sĩ"), "^AEX": ("NL", "Hà Lan"), "^BFX": ("BE", "Bỉ"),
    "^ATX": ("AT", "Áo"), "^IBEX": ("ES", "Tây Ban Nha"), "FTSEMIB.MI": ("IT", "Ý"), "PSI20.LS": ("PT", "Bồ Đào Nha"),
    "^OMX": ("SE", "Thụy Điển"), "^OMXC25": ("DK", "Đan Mạch"), "^OMXH25": ("FI", "Phần Lan"), "OSEBX.OL": ("NO", "Na Uy"),
    "^ISEQ": ("IE", "Ireland"), "^N225": ("JP", "Nhật Bản"), "^HSI": ("HK", "Hồng Kông"), "^STI": ("SG", "Singapore"),
    "^AXJO": ("AU", "Úc"), "^AORD": ("AU2", "Úc (All Ordinaries)"), "^NZ50": ("NZ", "New Zealand (gồm cổ tức)"),
    "^TA125.TA": ("IL", "Israel"),
    "^KS11": ("KR", "Hàn Quốc"), "^TWII": ("TW", "Đài Loan"), "000001.SS": ("CN", "Trung Quốc (Thượng Hải)"),
    "399001.SZ": ("CN2", "Trung Quốc (Thâm Quyến)"), "^BSESN": ("IN", "Ấn Độ"), "^JKSE": ("ID", "Indonesia"),
    "^KLSE": ("MY", "Malaysia"), "^SET.BK": ("TH", "Thái Lan"), "PSEI.PS": ("PH", "Philippines"),
    "^BVSP": ("BR", "Brazil"), "^MXX": ("MX", "Mexico"), "^IPSA": ("CL", "Chile"), "^SPBLPGPT": ("PE", "Peru"),
    "^MERV": ("AR", "Argentina"), "^J203.JO": ("ZA", "Nam Phi"), "XU100.IS": ("TR", "Thổ Nhĩ Kỳ"),
    "WIG20.WA": ("PL", "Ba Lan"), "^BUX.BD": ("HU", "Hungary"), "GD.AT": ("GR", "Hy Lạp"), "^CASE30": ("EG", "Ai Cập"),
    "^TASI.SR": ("SA", "Ả Rập Xê Út"), "IMOEX.ME": ("RU", "Nga"), "^KSE": ("PK", "Pakistan"), "^CSE": ("LK", "Sri Lanka"),
}


def yahoo(ma):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{ma}", timeout=60, headers=UA,
                     params={"period1": -315619200, "period2": NAY, "interval": "1d"})
    res = r.json()["chart"]["result"][0]
    off = res["meta"].get("gmtoffset", 0)
    s = pd.Series(res["indicators"]["quote"][0]["close"],
                  index=pd.to_datetime([t + off for t in res["timestamp"]], unit="s").normalize(), dtype=float)
    return s.dropna()


def udf(url, params):
    j = requests.get(url, params=params, headers=UA, timeout=60).json()
    j = j.get("data", j) if isinstance(j, dict) else j
    return pd.Series(j["c"], index=pd.to_datetime([int(t) for t in j["t"]], unit="s").normalize(), dtype=float)


def vps_nam(url, sym, res="1D"):
    """Tải theo từng khối 4 năm vì nhiều API giới hạn số phiên mỗi lần gọi."""
    ph = []
    for y in range(2000, 2028, 4):
        a, b = int(pd.Timestamp(y, 1, 1).timestamp()), min(NAY, int(pd.Timestamp(y + 4, 1, 1).timestamp()))
        if a > NAY:
            break
        try:
            ph.append(udf(url, {"symbol": sym, "resolution": res, "from": a, "to": b}))
        except Exception as e:  # noqa: BLE001
            print(f"   {y}: {e.__class__.__name__} {str(e)[:80]}")
        time.sleep(0.5)
    return pd.concat(ph)


VN = {
    "vndirect": lambda: vps_nam("https://dchart-api.vndirect.com.vn/dchart/history", "VNINDEX", "D"),
    "ssi": lambda: vps_nam("https://iboard-api.ssi.com.vn/statistics/charts/history", "VNINDEX", "1D"),
    "dnse": lambda: vps_nam("https://services.entrade.com.vn/chart-api/v2/ohlcs/index", "VNINDEX", "1D"),
    "vps": lambda: vps_nam("https://histdatafeed.vps.com.vn/tradingview/history", "VNINDEX", "1D"),
    "yahoo": lambda: yahoo("^VNINDEX.VN"),
}


def gon(s, ten):
    s = s[s > 0]
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s.name = ten
    print(f"{ten}: {len(s)} phiên, {s.index[0].date()} → {s.index[-1].date()}, cuối {s.iloc[-1]:.2f}, cao nhất {s.max():.2f} ({s.idxmax().date()})")
    return s


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v = []
    for ten, ham in VN.items():
        try:
            v.append(gon(ham(), ten))
        except Exception as e:  # noqa: BLE001
            print(f"VN-Index {ten}: lỗi {e.__class__.__name__} {str(e)[:120]}")
    if v:
        df = pd.concat(v, axis=1, sort=True)
        df.index.name = "date"
        df.to_csv(OUT / "vnindex.csv", float_format="%.6g")
    q, mt = [], []
    for ma, (nc, ten) in CS.items():
        try:
            q.append(gon(yahoo(ma), nc))
            mt.append(f"| `{nc}` | {ten} | `{ma}` | {q[-1].index[0].date()} |")
        except Exception as e:  # noqa: BLE001
            print(f"{nc} {ma}: lỗi {e.__class__.__name__} {str(e)[:80]}")
        time.sleep(0.7)
    if q:
        df = pd.concat(q, axis=1, sort=True)
        df.index.name = "date"
        df.to_csv(OUT / "chi_so_quoc_te.csv", float_format="%.6g")
        (OUT / "chi_so_quoc_te_mo_ta.md").write_text(
            "Chỉ số chứng khoán chính, nội tệ, giá đóng cửa ngày (Yahoo Finance). Phần lớn là chỉ số giá, không gồm cổ tức.\n\n"
            "| Cột | Nước | Mã Yahoo | Từ ngày |\n|---|---|---|---|\n" + "\n".join(mt)
            + "\n\n`vnindex.csv`: VN-Index, mỗi cột là một nguồn (VNDirect, SSI, DNSE, VPS, Yahoo) để đối chiếu chéo.\n", encoding="utf-8")


if __name__ == "__main__":
    main()
