"""Dữ liệu S&P 500 của Robert Shiller (từ 1871): giá, cổ tức, LỢI NHUẬN, CPI, CAPE.
Lợi nhuận doanh nghiệp là 'nền móng' để so với giá. Tải file ie_data.xls từ shillerdata.com."""
import io, re, sys
import pandas as pd, requests

UA = {"User-Agent": "Mozilla/5.0"}
URLS = ["https://img1.wsimg.com/blobby/go/e5e77e0b-59d1-44d9-ab25-4763ac982e53/downloads/0d0587e6-7cac-4f90-aca1-314aab25f4ae/ie_data.xls?ver=1796408277969",
        "http://www.econ.yale.edu/~shiller/data/ie_data.xls"]
DICH = {1: "gia_SP500", 2: "co_tuc", 3: "loi_nhuan", 4: "CPI", 6: "ls_10n", 7: "gia_thuc", 8: "co_tuc_thuc", 10: "loi_nhuan_thuc", 12: "CAPE"}

def main():
    raw = None
    for u in URLS:
        try:
            r = requests.get(u, headers=UA, timeout=120)
            print("tải", u[:80], "->", r.status_code, len(r.content))
            if r.status_code == 200 and len(r.content) > 50000:
                raw = r.content; break
        except Exception as e:
            print("lỗi", u[:60], e)
    if raw is None:
        sys.exit("Không tải được file Shiller")
    x = pd.read_excel(io.BytesIO(raw), sheet_name="Data", header=None)
    for i in range(6, 10):
        print("hàng tiêu đề", i, [str(v)[:22] for v in x.iloc[i, :14].tolist()])
    d = x.iloc[:, :13].copy()
    d = d[pd.to_numeric(d.iloc[:, 0], errors="coerce").between(1800, 2100)]
    f = pd.to_numeric(d.iloc[:, 0])
    yr = f.astype(int); mo = ((f - yr) * 100).round().astype(int)
    d.index = pd.to_datetime(dict(year=yr, month=mo.clip(1, 12), day=1)) + pd.offsets.MonthEnd(0)
    out = pd.DataFrame({v: pd.to_numeric(d.iloc[:, k], errors="coerce") for k, v in DICH.items()})
    out.index.name = "date"
    out.to_csv("data/nguon/shiller.csv")
    open("data/nguon/shiller_mo_ta.md", "w", encoding="utf-8").write(
        "# S&P 500 (Shiller)\n\nNguồn: shillerdata.com (ie_data.xls). Tháng, từ 1871. Cột: giá, cổ tức, **lợi nhuận** (danh nghĩa), CPI, lãi suất 10 năm, giá/cổ tức/lợi nhuận quy ra giá thực, CAPE (P/E 10 năm điều chỉnh lạm phát).\n"
        f"\nKhoảng thời gian: {out.index[0].date()} → {out.index[-1].date()}; {len(out)} dòng.\n")
    print("đã ghi shiller.csv", out.index[0].date(), out.index[-1].date(), len(out))
    print(out.dropna().tail(3).round(2).to_string())

main()
