"""Tải dữ liệu lãi suất Mỹ, thanh khoản USD và stablecoin từ các nguồn công khai, không cần key.

Nguồn (FRED chặn máy chủ GitHub nên lấy từ nguồn gốc hoặc nguồn trung gian):
  - NY Fed Markets API: lãi suất quỹ liên bang hiệu dụng (EFFR) kèm biên dưới/trên của mục tiêu; repo ngược qua đêm (ON RRP).
  - Bộ Tài chính Mỹ (Fiscal Data API): số dư Tài khoản Kho bạc tại Fed (TGA); đường cong lợi suất (home.treasury.gov).
  - DBnomics (bản sao dữ liệu Fed Board): tổng tài sản Fed (H.4.1), M2 (H.6). Thử ALFRED trước.
  - DefiLlama: tổng cung stablecoin, USDT, USDC.

Chạy: python tools/thu_du_lieu/vi_mo.py
Ra:   data/nguon/vi_mo/<ten>.csv (cột date + giá trị), data/nguon/vi_mo/mo_ta.md
"""
import io
import re
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).resolve().parents[2] / "data" / "nguon" / "vi_mo"
UA = {"User-Agent": "Mozilla/5.0 (HUS bai tap thong ke; github actions)"}
HOM_NAY = date.today().isoformat()
MO_TA = {}


def get(url, **kw):
    kw.setdefault("timeout", 60)
    kw.setdefault("headers", UA)
    for i in range(3):
        try:
            r = requests.get(url, **kw)
            if r.status_code == 200:
                return r
            print(f"  HTTP {r.status_code} {url[:110]}")
        except requests.RequestException as e:
            print(f"  lỗi mạng {e.__class__.__name__} {url[:110]}")
        time.sleep(4 * (i + 1))
    return None


def luu(ten, s, mo_ta):
    s = s.dropna().sort_index()
    s = s[~s.index.duplicated(keep="last")]
    s.index.name = "date"
    s.to_frame(ten).to_csv(OUT / f"{ten}.csv", float_format="%.10g")
    MO_TA[ten] = mo_ta
    print(f"{ten}: {len(s)} quan sát, {s.index.min().date()} → {s.index.max().date()}")


def nyfed_effr():
    r = get("https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json",
            params={"startDate": "2010-01-01", "endDate": HOM_NAY}, timeout=120)
    if not r:
        return
    d = pd.DataFrame(r.json()["refRates"])
    d["effectiveDate"] = pd.to_datetime(d["effectiveDate"])
    d = d.set_index("effectiveDate")
    luu("effr", pd.to_numeric(d["percentRate"]), "EFFR, %/năm (NY Fed)")
    for c, ten in (("targetRateFrom", "fed_muc_tieu_duoi"), ("targetRateTo", "fed_muc_tieu_tren")):
        if c in d:
            luu(ten, pd.to_numeric(d[c], errors="coerce"), f"Biên {'dưới' if 'duoi' in ten else 'trên'} của mục tiêu lãi suất quỹ liên bang, % (NY Fed)")


def nyfed_rrp():
    r = get("https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json",
            params={"startDate": "2014-01-01", "endDate": HOM_NAY}, timeout=120)
    if not r:
        return
    ops = r.json().get("repo", {}).get("operations", [])
    d = pd.DataFrame(ops)
    if d.empty:
        print("rrp: không có dữ liệu", list(r.json())[:5])
        return
    d["operationDate"] = pd.to_datetime(d["operationDate"])
    s = pd.to_numeric(d["totalAmtAccepted"], errors="coerce").groupby(d["operationDate"]).sum() / 1e9
    luu("rrp", s, "Repo ngược qua đêm của Fed (ON RRP) được chấp nhận, tỷ USD/ngày (NY Fed)")


def tga():
    base = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance"
    rows, page = [], 1
    while True:
        r = get(base, params={"filter": "record_date:gte:2015-01-01", "fields": "record_date,account_type,open_today_bal,close_today_bal",
                              "page[size]": 10000, "page[number]": page, "sort": "record_date"})
        if not r:
            break
        js = r.json()
        rows += js["data"]
        if page >= js["meta"]["total-pages"]:
            break
        page += 1
    if not rows:
        return
    d = pd.DataFrame(rows)
    d["record_date"] = pd.to_datetime(d["record_date"])
    at = d["account_type"].str.lower()
    so = lambda c: pd.to_numeric(d[c].replace("null", None), errors="coerce")
    d["dong"], d["mo"] = so("close_today_bal"), so("open_today_bal")
    tga_dong = at.str.contains("tga") | at.str.contains("treasury general account")
    # Ba cách ghi qua các thời kỳ (theo ghi chú của Fiscal Data):
    #  (1) trước 10/2021: "Federal Reserve Account", số ở close_today_bal;
    #  (2) 10/2021 – 04/2022: dòng "Treasury General Account (TGA)", số ở close_today_bal;
    #  (3) từ 18/04/2022: dòng "Treasury General Account (TGA) Closing Balance", số ở open_today_bal (close_today_bal bỏ trống).
    c3 = d[tga_dong & at.str.contains("closing balance")].set_index("record_date")["mo"]
    c2 = d[tga_dong & ~at.str.contains("closing balance") & ~at.str.contains("opening balance")].set_index("record_date")["dong"]
    c1 = d[at.str.startswith("federal reserve account")].set_index("record_date")["dong"]
    s = c3.dropna().groupby(level=0).first()
    for c in (c2.dropna(), c1.dropna()):
        c = c.groupby(level=0).first()
        s = s.combine_first(c)
    s = s.groupby(level=0).first()
    luu("tga", s / 1e3, "Số dư Tài khoản Kho bạc tại Fed (TGA), tỷ USD (Bộ Tài chính Mỹ, Daily Treasury Statement)")


def lai_suat_tpcp():
    phan = []
    for y in range(2010, date.today().year + 1):
        url = (f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all"
               f"?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
        r = get(url)
        if not r:
            continue
        phan.append(pd.read_csv(io.StringIO(r.text)))
        time.sleep(0.5)
    if not phan:
        return
    d = pd.concat(phan)
    d["Date"] = pd.to_datetime(d["Date"])
    d = d.set_index("Date")
    for c, ten in (("3 Mo", "ls_3t"), ("2 Yr", "ls_2n"), ("10 Yr", "ls_10n")):
        if c in d:
            luu(ten, pd.to_numeric(d[c], errors="coerce"), f"Lợi suất trái phiếu Chính phủ Mỹ kỳ hạn {c}, % (Bộ Tài chính Mỹ)")


def tu_fred_hoac_dbnomics(ma_fred, ten, mo_ta, dbn_dataset, mau_ten):
    for url in (f"https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={ma_fred}",
                f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={ma_fred}"):
        try:
            r = requests.get(url, headers=UA, timeout=25)
            if r.status_code == 200 and r.text[:40].lower().startswith(("observation_date", "date")):
                s = pd.read_csv(io.StringIO(r.text), na_values=["."])
                s = s.set_index(pd.to_datetime(s.iloc[:, 0])).iloc[:, -1]
                luu(ten, pd.to_numeric(s, errors="coerce"), mo_ta + f" (FRED {ma_fred})")
                return
            print(f"  {url[:60]}: HTTP {r.status_code}")
        except requests.RequestException as e:
            print(f"  {url[:60]}: {e.__class__.__name__}")
    # DBnomics: tìm series theo tên trong bộ dữ liệu của Fed
    r = get(f"https://api.db.nomics.world/v22/series/FED/{dbn_dataset}", params={"q": mau_ten[0], "observations": 1, "limit": 200, "format": "json"})
    if not r:
        return
    docs = r.json().get("series", {}).get("docs", [])
    ung_vien = [x for x in docs if all(re.search(p, x.get("series_name", ""), re.I) for p in mau_ten[1])]
    for x in docs[:40]:
        print("   dbnomics:", x.get("series_code"), "|", x.get("series_name", "")[:150])
    if not ung_vien:
        print(f"{ten}: DBnomics không có series khớp {mau_ten}")
        return
    x = ung_vien[0]
    print(f"{ten}: chọn DBnomics {x['series_code']} | {x['series_name'][:150]}")
    s = pd.Series(pd.to_numeric(x["value"], errors="coerce"), index=pd.to_datetime(x["period_start_day"]))
    luu(ten, s, mo_ta + f" (DBnomics FED/{dbn_dataset}/{x['series_code']})")


# Chuỗi dài lấy thẳng từ ALFRED (kho lưu bản của FRED; FRED chặn máy GitHub nhưng ALFRED thì không)
ALFRED = {
    "ECBASSETSW": ("ecb_tong_tai_san", "Tổng tài sản Eurosystem (ECB), triệu EUR, tuần"),
    "JPNASSETS": ("boj_tong_tai_san", "Tổng tài sản Ngân hàng Trung ương Nhật (BOJ), trăm triệu yên, tháng"),
    "DEXUSEU": ("usd_moi_eur", "Tỷ giá USD/EUR, ngày"),
    "DEXJPUS": ("jpy_moi_usd", "Tỷ giá JPY/USD, ngày"),
    "FEDFUNDS": ("lai_suat_fed_thang", "Lãi suất quỹ liên bang hiệu dụng, %, trung bình tháng (từ 1954)"),
    "GS2": ("ls_2n_thang", "Lợi suất trái phiếu Mỹ 2 năm, %, trung bình tháng (từ 1976)"),
    "GS10": ("ls_10n_thang", "Lợi suất trái phiếu Mỹ 10 năm, %, trung bình tháng (từ 1953)"),
    "CPIAUCSL": ("cpi", "Chỉ số giá tiêu dùng CPI Mỹ, tháng, đã điều chỉnh mùa vụ (từ 1947)"),
    "UNRATE": ("that_nghiep", "Tỷ lệ thất nghiệp Mỹ, %, tháng (từ 1948)"),
    "INDPRO": ("san_xuat_cong_nghiep", "Chỉ số sản xuất công nghiệp Mỹ, tháng (từ 1919)"),
    "BAA": ("ls_baa", "Lợi suất trái phiếu doanh nghiệp Moody's Baa, %, tháng (từ 1919)"),
    "AAA": ("ls_aaa", "Lợi suất trái phiếu doanh nghiệp Moody's Aaa, %, tháng (từ 1919)"),
    "WTISPLC": ("dau_wti_thang", "Giá dầu WTI giao ngay, USD/thùng, tháng (từ 1946)"),
    "USREC": ("suy_thoai_nber", "Chỉ báo suy thoái NBER (1 = suy thoái), tháng (từ 1854)"),
    "GDPC1": ("gdp_thuc_quy", "GDP thực Mỹ, tỷ USD chuỗi 2017, quý (từ 1947)"),
    "GDP": ("gdp_danh_nghia_quy", "GDP danh nghĩa Mỹ, tỷ USD, quý, quy năm (từ 1947)"),
    "CP": ("loi_nhuan_dn_quy", "Lợi nhuận doanh nghiệp Mỹ sau thuế, tỷ USD, quý, quy năm (từ 1947)"),
    "BCNSDODNS": ("no_dn_phi_tc", "Nợ (trái phiếu và vay) của doanh nghiệp phi tài chính Mỹ, triệu USD, quý (từ 1945)"),
    "TDSP": ("ganh_nang_no_ho_gia_dinh", "Tỷ lệ trả nợ trên thu nhập khả dụng của hộ gia đình Mỹ, %, quý (từ 1980)"),
    "DRTSCILM": ("ngan_hang_siet_cho_vay_dn", "Tỷ lệ ròng ngân hàng Mỹ siết tiêu chuẩn cho vay doanh nghiệp lớn, %, quý (từ 1990)"),
    "NFCI": ("chi_so_dieu_kien_tai_chinh", "Chỉ số điều kiện tài chính quốc gia Chicago Fed, tuần (từ 1971); dương = căng hơn trung bình"),
    "BUSLOANS": ("cho_vay_cong_thuong", "Dư nợ cho vay công thương của ngân hàng Mỹ, tỷ USD, tháng (từ 1947)"),
}


def alfred(ma, ten, mo_ta):
    r = requests.get(f"https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={ma}", headers=UA, timeout=60)
    if r.status_code != 200 or not r.text[:40].lower().startswith(("observation_date", "date")):
        print(f"{ten}: ALFRED {ma} HTTP {r.status_code}")
        return
    s = pd.read_csv(io.StringIO(r.text), na_values=["."])
    s = s.set_index(pd.to_datetime(s.iloc[:, 0])).iloc[:, -1]
    luu(ten, pd.to_numeric(s, errors="coerce"), mo_ta + f" (ALFRED {ma})")


def defillama():
    for sid, ten, mo_ta in ((None, "stablecoin_tong", "Tổng cung stablecoin neo USD, tỷ USD"),
                            (1, "usdt", "Cung USDT (Tether), tỷ USD"), (2, "usdc", "Cung USDC, tỷ USD")):
        r = get("https://stablecoins.llama.fi/stablecoincharts/all", params={"stablecoin": sid} if sid else None)
        if not r:
            continue
        d = pd.DataFrame(r.json())
        s = d["totalCirculating"].apply(lambda v: (v or {}).get("peggedUSD"))
        s.index = pd.DatetimeIndex(pd.to_datetime(pd.to_numeric(d["date"]), unit="s")).normalize()
        luu(ten, pd.to_numeric(s, errors="coerce") / 1e9, mo_ta + " (DefiLlama)")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (nyfed_effr, nyfed_rrp, tga, lai_suat_tpcp, defillama):
        try:
            f()
        except Exception as e:  # noqa: BLE001 — một nguồn hỏng không được làm hỏng các nguồn khác
            print(f"{f.__name__}: lỗi {e.__class__.__name__}: {e}")
    for args in (("WALCL", "fed_tong_tai_san", "Tổng tài sản của Fed (thứ Tư), triệu USD", "H41", ("total assets", [r"total assets", r"wednesday"])),
                 ("M2SL", "m2", "Cung tiền M2 Mỹ, tỷ USD, đã điều chỉnh mùa vụ", "H6", ("M2", [r"\bM2\b", r"seasonally adjusted"]))):
        try:
            tu_fred_hoac_dbnomics(*args)
        except Exception as e:  # noqa: BLE001
            print(f"{args[1]}: lỗi {e.__class__.__name__}: {e}")
    for ma, (ten, mo_ta) in ALFRED.items():
        try:
            alfred(ma, ten, mo_ta)
        except Exception as e:  # noqa: BLE001
            print(f"{ten}: lỗi {e.__class__.__name__}: {e}")
    cu = {}
    f = OUT / "mo_ta.md"
    if f.exists():
        for dong in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\| `(\w+)\.csv` \| (.*) \|$", dong)
            if m:
                cu[m.group(1)] = m.group(2)
    cu.update(MO_TA)
    f.write_text("| File | Ý nghĩa |\n|---|---|\n" + "\n".join(f"| `{a}.csv` | {b} |" for a, b in sorted(cu.items())) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
