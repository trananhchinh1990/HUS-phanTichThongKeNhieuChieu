"""Bài tập 1, Giả định 2: giá Bitcoin bị dẫn dắt bởi cú sốc cung ngoại sinh và việc coin lâu năm / ví lớn dịch chuyển,
chứ không phải bởi "pha" đọc được từ đường giá.

Chạy:  python data/bai-tap-1/phan_tich_gd2.py      (tự gọi dung_trang.py để dựng lại index.html)
Vào:   data/nguon/coinmetrics_btc.csv, data/nguon/thi_truong.csv, data/nguon/bgeometrics/*.csv, data/su_kien/su_kien.csv
Ra:    data/bai-tap-1/ket_qua_gd2.json

Ba kiểm định:
 (A) Nghiên cứu sự kiện: mô hình thị trường r_BTC = a + b r_Nasdaq + e ước lượng trên cửa sổ [-180, -31] ngày,
     lợi suất bất thường AR = r - (a + b r_Nasdaq), CAR trên các cửa sổ sau sự kiện, kiểm định t.
 (B) Hotelling T² hai mẫu: vectơ trạng thái hằng ngày X = (AR, CDD chuẩn hoá, dòng ròng vào sàn, thay đổi BTC của ví >= 1.000 BTC)
     trong 21 ngày sau sự kiện so với mọi ngày khác; p theo phân phối F (giả định độc lập) và p hoán vị
     (đặt ngẫu nhiên cửa sổ 21 ngày liên tiếp, giữ nguyên tự tương quan).
 (C) Nhân quả Granger theo tuần trong mô hình VAR(p), p chọn theo BIC: biến on-chain -> lợi suất và ngược lại.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
DATA = HERE.parent
NGUON = DATA / "nguon"
BG = NGUON / "bgeometrics"
RNG = np.random.default_rng(20261210)
N_HOAN_VI = 5000
UOC_LUONG = (-180, -31)        # cửa sổ ước lượng mô hình thị trường (ngày)
CUA_SO = {"truoc": (-10, -1), "n5": (0, 5), "n20": (0, 20), "n60": (0, 60)}
DUONG = (-30, 60)              # khoảng vẽ đường CAR và đường on-chain
L_T2 = 21                      # độ dài cửa sổ sự kiện cho Hotelling (ngày 0..20)

SU_KIEN = [  # (mã trong su_kien.csv, nhóm, nhãn ngắn)
    ("LFG22", "khac", "LFG bán BTC giữ giá UST"),
    ("USSR23", "ban", "Mỹ bán BTC Silk Road"),
    ("H4", "doi_chung", "Halving 4"),
    ("DE24", "ban", "Đức bán BTC Movie2k"),
    ("MTGOX24", "ban", "Mt.Gox trả nợ"),
    ("LIQ25", "khac", "Thanh lý 19 tỷ USD"),
]
NHOM = {"ban": "Bán cung ngoại sinh (lịch do toà án / luật)", "doi_chung": "Đối chứng: biết trước ngày", "khac": "Khác (ngoại sinh thấp hoặc cú sốc đòn bẩy)"}
BIEN_X = [  # (mã, tên, mô tả)
    ("ar", "Lợi suất bất thường AR", "r_BTC − b̂·r_Nasdaq, %/ngày"),
    ("zcdd", "Coin Days Destroyed (chuẩn hoá)", "(ln CDD − trung bình) / độ lệch chuẩn trên mẫu 2022-12 → nay"),
    ("netflow", "Dòng BTC ròng vào sàn", "(vào sàn − ra sàn) / tổng cung, phần vạn mỗi ngày"),
    ("dwhale", "Thay đổi BTC của ví ≥ 1.000 BTC", "Δ(BTC trong địa chỉ >10k và 1k–10k) / tổng cung, phần vạn mỗi ngày"),
]


def r(x, d=4):
    if isinstance(x, (pd.Series, np.ndarray, list, tuple)):
        return [r(v, d) for v in (x.tolist() if hasattr(x, "tolist") else x)]
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    return round(float(x), d)


def doc_bg(ten):
    d = pd.read_csv(BG / f"{ten}.csv", parse_dates=["d"]).set_index("d")
    return d


def nap():
    cm = pd.read_csv(NGUON / "coinmetrics_btc.csv", parse_dates=["time"]).set_index("time")
    cm = cm[["PriceUSD", "FlowInExNtv", "FlowOutExNtv", "SplyCur"]].dropna()
    mk = pd.read_csv(NGUON / "thi_truong.csv", parse_dates=["date"]).set_index("date")["^IXIC"].dropna()
    idx = pd.date_range("2010-07-18", cm.index[-1], freq="D")
    df = pd.DataFrame(index=idx)
    df["gia"] = cm["PriceUSD"].reindex(idx)
    df["r"] = np.log(df["gia"]).diff() * 100
    ndq = mk.reindex(idx).ffill(limit=4)            # cuối tuần / ngày nghỉ: giữ giá đóng cửa trước, lợi suất = 0
    df["rm"] = np.log(ndq).diff() * 100
    sp = cm["SplyCur"].reindex(idx)
    df["netflow"] = (cm["FlowInExNtv"] - cm["FlowOutExNtv"]).reindex(idx) / sp * 1e4
    whale = (doc_bg("coins-addr-10K-BTC").iloc[:, 0] + doc_bg("coins-addr-10K-1K-BTC").iloc[:, 0]).reindex(idx)
    df["whale"] = whale
    df["dwhale"] = whale.diff() / sp * 1e4          # NaN khi thiếu ngày trước đó: không nội suy
    cdd = doc_bg("cdd").iloc[:, 0].reindex(idx)
    lc = np.log(cdd.where(cdd > 0))
    df["cdd"] = cdd
    df["zcdd"] = (lc - lc.mean()) / lc.std()
    hw = doc_bg("hodl-waves-supply").reindex(idx)
    gia = [c for c in hw.columns if c.startswith("age_") and not any(c.startswith(p) for p in
           ("age_0d", "age_1d", "age_1w", "age_1m", "age_3m", "age_6m"))]
    df["old"] = hw[gia].sum(axis=1, min_count=len(gia)) / hw.sum(axis=1, min_count=len(hw.columns)) * 100
    df["sp"] = sp
    return df.loc[:df["r"].last_valid_index()], gia


def bang_su_kien():
    sk = pd.read_csv(DATA / "su_kien" / "su_kien.csv", dtype=str).set_index("ma")
    out = []
    for ma, nhom, nhan in SU_KIEN:
        row = sk.loc[ma]
        out.append(dict(ma=ma, nhom=nhom, nhan=nhan, ten=row["su_kien"], ngay=row["ngay_bat_dau"], den=row["ngay_ket_thuc"],
                        luong=row["luong_btc"] if isinstance(row["luong_btc"], str) else None,
                        ngoai_sinh=row["muc_ngoai_sinh"], nguon=row["nguon"] if isinstance(row["nguon"], str) else ""))
    return out


# ---------------- (A) nghiên cứu sự kiện ----------------
def nghien_cuu_su_kien(df, evs):
    pos = {d: i for i, d in enumerate(df.index)}
    r_, rm = df["r"].to_numpy(), df["rm"].to_numpy()
    kq = []
    for e in evs:
        t0 = pos[pd.Timestamp(e["ngay"])]
        a, b = t0 + UOC_LUONG[0], t0 + UOC_LUONG[1] + 1
        y, x = r_[a:b], rm[a:b]
        ok = np.isfinite(y) & np.isfinite(x)
        X = np.c_[np.ones(ok.sum()), x[ok]]
        coef, *_ = np.linalg.lstsq(X, y[ok], rcond=None)
        res = y[ok] - X @ coef
        sig = res.std(ddof=2)
        ar = r_ - coef[0] - coef[1] * rm
        cs = {}
        for k, (u, v) in CUA_SO.items():
            seg = ar[t0 + u:t0 + v + 1]
            L = len(seg)
            car = float(np.nansum(seg))
            t = car / (sig * np.sqrt(L))
            cs[k] = dict(car=r(car, 2), t=r(t, 2), p=r(2 * stats.t.sf(abs(t), ok.sum() - 2), 4), L=L)
        dd = np.arange(DUONG[0], DUONG[1] + 1)
        path = np.nancumsum(ar[t0 + DUONG[0]:t0 + DUONG[1] + 1])
        # đường giá thô (log, % so với ngày -1) để so với CAR
        g = df["gia"].to_numpy()
        raw = (np.log(g[t0 + DUONG[0]:t0 + DUONG[1] + 1]) - np.log(g[t0 - 1])) * 100
        seg = df.iloc[t0 + DUONG[0]:t0 + DUONG[1] + 1]
        dw = seg["dwhale"]
        onc = dict(
            zcdd=r(seg["zcdd"], 2),
            netflow_cum=r(seg["netflow"].cumsum() if seg["netflow"].notna().all() else seg["netflow"].fillna(0).cumsum(), 2),
            whale_cum=r(dw.fillna(0).cumsum().where(dw.notna().cumsum() > 0), 1) if dw.notna().any() else None,
            co_onchain=bool(seg["zcdd"].notna().sum() > 30),
        )
        kq.append(dict(**e, alpha=r(coef[0], 3), beta=r(coef[1], 3), sigma=r(sig, 3), n_uoc=int(ok.sum()),
                       car=cs, ngay_rel=dd.tolist(), car_path=r(path, 2), gia_path=r(raw, 2), onchain=onc))
    # gộp nhóm "bán" (giả định các sự kiện độc lập; DE24 và MTGOX24 cách nhau 16 ngày nên thực tế chồng lấn)
    ban = [k for k in kq if k["nhom"] == "ban"]
    gop = {}
    for k_, (u, v) in CUA_SO.items():
        L = v - u + 1
        tb = np.mean([k["car"][k_]["car"] for k in ban])
        se = np.sqrt(sum(k["sigma"] ** 2 * L for k in ban)) / len(ban)
        t = tb / se
        gop[k_] = dict(car=r(tb, 2), t=r(t, 2), p=r(2 * stats.norm.sf(abs(t)), 4))
    tb_path = np.mean([k["car_path"] for k in ban], axis=0)
    return kq, dict(nhom="ban", n=len(ban), car=gop, car_path=r(tb_path, 2))


# ---------------- (B) Hotelling T² ----------------
def hotelling(A, B):
    n1, n2, p = len(A), len(B), A.shape[1]
    d = A.mean(0) - B.mean(0)
    S = ((n1 - 1) * np.cov(A, rowvar=False) + (n2 - 1) * np.cov(B, rowvar=False)) / (n1 + n2 - 2)
    T2 = n1 * n2 / (n1 + n2) * d @ np.linalg.solve(S, d)
    F = (n1 + n2 - p - 1) / (p * (n1 + n2 - 2)) * T2
    return T2, F, stats.f.sf(F, p, n1 + n2 - p - 1), d, S


def kiem_dinh_T2(df, evs):
    cols = [c for c, *_ in BIEN_X]
    m = df.dropna(subset=["r", "rm", "zcdd", "netflow", "dwhale"]).copy()
    # AR toàn mẫu: hồi quy trên mọi ngày của giai đoạn có dữ liệu on-chain
    b = np.polyfit(m["rm"], m["r"], 1)
    m["ar"] = m["r"] - np.polyval(b, m["rm"])
    X = m[cols].to_numpy()
    dates = m.index
    full = pd.date_range(dates[0], dates[-1], freq="D")
    co = np.isin(full, dates)                         # ngày có đủ số liệu
    rowpos = np.cumsum(co) - 1

    def cua_so_mask(starts):
        mk = np.zeros(len(full), bool)
        for s in starts:
            mk[s:s + L_T2] = True
        return mk[co]

    pos_full = {d: i for i, d in enumerate(full)}
    nhom_kq = []
    def chay(ten, ma_list):
        starts = [pos_full[pd.Timestamp(e["ngay"])] for e in evs if e["ma"] in ma_list and pd.Timestamp(e["ngay"]) in pos_full]
        if not starts:
            return None
        mk = cua_so_mask(starts)
        A, B_ = X[mk], X[~mk]
        T2, F, pF, d, S = hotelling(A, B_)
        # hoán vị: đặt ngẫu nhiên cùng số cửa sổ 21 ngày liên tiếp
        hi = len(full) - L_T2
        cnt = 0
        T2s = np.empty(N_HOAN_VI)
        for i in range(N_HOAN_VI):
            st = RNG.integers(0, hi, size=len(starts))
            mm = cua_so_mask(st)
            if mm.sum() < X.shape[1] + 2:
                T2s[i] = 0
                continue
            T2s[i] = hotelling(X[mm], X[~mm])[0]
        p_perm = (1 + (T2s >= T2).sum()) / (1 + N_HOAN_VI)
        n1, n2, p = len(A), len(B_), X.shape[1]
        c2 = p * (n1 + n2 - 2) / (n1 + n2 - p - 1) * stats.f.ppf(0.95, p, n1 + n2 - p - 1)
        # khoảng tin cậy đồng thời T² cho từng hiệu trung bình; thêm t riêng lẻ và p hoán vị từng biến
        don = []
        for j, (c, ten_b, _) in enumerate(BIEN_X):
            se = np.sqrt(S[j, j] * (1 / n1 + 1 / n2))
            don.append(dict(ma=c, tb_sk=r(A[:, j].mean(), 3), tb_khac=r(B_[:, j].mean(), 3), hieu=r(d[j], 3),
                            ci=[r(d[j] - np.sqrt(c2) * se, 3), r(d[j] + np.sqrt(c2) * se, 3)], t=r(d[j] / se, 2)))
        return dict(ten=ten, ma=ma_list, n_sk=int(n1), n_khac=int(n2), T2=r(T2, 2), F=r(F, 3), df=[p, n1 + n2 - p - 1],
                    p_F=r(pF, 5), p_perm=r(p_perm, 4), T2_perm_q95=r(np.quantile(T2s, .95), 2), don=don)

    nhom_kq.append(chay("Gộp 3 đợt bán cung ngoại sinh", [e["ma"] for e in evs if e["nhom"] == "ban"]))
    for e in evs:
        z = chay(e["nhan"], [e["ma"]])
        if z:
            nhom_kq.append(z)
    R_ = np.corrcoef(X, rowvar=False)
    return dict(tu=str(dates[0].date()), den=str(dates[-1].date()), n=int(len(X)), beta_ndq=r(b[0], 3),
                mu=r(X.mean(0), 3), sd=r(X.std(0, ddof=1), 3), R=[r(row, 2) for row in R_],
                ket_qua=[k for k in nhom_kq if k])


# ---------------- (C) Granger theo tuần ----------------
def var_ols(Y, p):
    """Y: T x k. Trả về hệ số, phần dư, ma trận thiết kế."""
    T, k = Y.shape
    X = np.ones((T - p, 1 + k * p))
    for l in range(1, p + 1):
        X[:, 1 + (l - 1) * k:1 + l * k] = Y[p - l:T - l]
    Yt = Y[p:]
    B, *_ = np.linalg.lstsq(X, Yt, rcond=None)
    return B, Yt - X @ B, X, Yt


def chon_p(Y, pmax=4):
    best = None
    for p in range(1, pmax + 1):
        Yc = Y[pmax - p:]                            # cùng số quan sát hiệu dụng cho mọi p
        _, E, X, _ = var_ols(Yc, p)
        T = len(E)
        bic = np.log(np.linalg.det(E.T @ E / T)) + np.log(T) / T * X.shape[1] * Y.shape[1]
        if best is None or bic < best[1]:
            best = (p, bic)
    return best[0]


def granger(Y, p, nguyen, ket):
    """F kiểm định: các trễ của cột `nguyen` không giúp dự báo cột `ket`."""
    Bc, E, X, Yt = var_ols(Y, p)
    k = Y.shape[1]
    y = Yt[:, ket]
    rss_u = (E[:, ket] ** 2).sum()
    drop = [1 + (l - 1) * k + nguyen for l in range(1, p + 1)]
    Xr = np.delete(X, drop, axis=1)
    br, *_ = np.linalg.lstsq(Xr, y, rcond=None)
    rss_r = ((y - Xr @ br) ** 2).sum()
    dfn, dfd = p, len(y) - X.shape[1]
    F = (rss_r - rss_u) / dfn / (rss_u / dfd)
    return F, stats.f.sf(F, dfn, dfd), dfd, Bc[drop, ket].sum()


def kiem_dinh_granger(df):
    w = pd.DataFrame({
        "r": df["r"].resample("W-SUN").sum(min_count=7),
        "rm": df["rm"].resample("W-SUN").sum(min_count=7),
        "netflow": df["netflow"].resample("W-SUN").sum(min_count=7),
        "cdd": np.log(df["cdd"].resample("W-SUN").sum(min_count=6)),
        "whale": df["whale"].ffill(limit=3).resample("W-SUN").last(),
        "old": df["old"].ffill(limit=3).resample("W-SUN").last(),
        "sp": df["sp"].resample("W-SUN").last(),
        "gia": df["gia"].resample("W-SUN").last(),
    })
    w["dwhale"] = w["whale"].diff() / w["sp"] * 1e4
    w["dold"] = w["old"].diff()
    w["zcdd"] = (w["cdd"] - w["cdd"].mean()) / w["cdd"].std()
    w = w.iloc[:-1] if df.index[-1].dayofweek != 6 else w  # bỏ tuần chưa đủ
    BIEN_G = [("zcdd", "CDD tuần (chuẩn hoá)"), ("netflow", "Dòng ròng vào sàn"), ("dwhale", "Δ BTC ví ≥ 1.000 BTC"),
              ("dold", "Δ tỷ trọng cung ≥ 1 năm tuổi (điểm %)")]
    out = []
    for c, ten in BIEN_G:
        sub = w[["r", c, "rm"]].loc["2022-12-11":].dropna()
        Y = sub.to_numpy()
        p = chon_p(Y)
        F1, p1, d1, b1 = granger(Y, p, 1, 0)
        F2, p2, _, b2 = granger(Y, p, 0, 1)
        # độ vững: (1) winsorize cả hai biến ở phân vị 2,5% / 97,5% rồi làm lại; (2) tương quan hạng Spearman giữa x_{t-1} và r_t
        Yw = Y.copy()
        for j in range(Yw.shape[1]):
            lo, hi = np.quantile(Yw[:, j], [.025, .975])
            Yw[:, j] = np.clip(Yw[:, j], lo, hi)
        Fw, pw, _, _ = granger(Yw, p, 1, 0)
        rho, prho = stats.spearmanr(Y[:-1, 1], Y[1:, 0])
        out.append(dict(ma=c, ten=ten, tu=str(sub.index[0].date()), den=str(sub.index[-1].date()), n=len(sub), p=p,
                        x_r=dict(F=r(F1, 2), p=r(p1, 4), he_so=r(b1, 3), p_winsor=r(pw, 4), rho=r(rho, 3), p_rho=r(prho, 4)),
                        r_x=dict(F=r(F2, 2), p=r(p2, 4), he_so=r(b2, 4)), dfd=d1))
    # kiểm tra độ vững: dòng ròng vào sàn trên toàn lịch sử (Coin Metrics, từ 2013)
    sub = w[["r", "netflow", "rm"]].loc["2013-01-01":].dropna()
    Y = sub.to_numpy()
    p = chon_p(Y)
    F1, p1, d1, b1 = granger(Y, p, 1, 0)
    F2, p2, _, b2 = granger(Y, p, 0, 1)
    Yw = Y.copy()
    for j in range(Yw.shape[1]):
        lo, hi = np.quantile(Yw[:, j], [.025, .975])
        Yw[:, j] = np.clip(Yw[:, j], lo, hi)
    pw = granger(Yw, p, 1, 0)[1]
    rho, prho = stats.spearmanr(Y[:-1, 1], Y[1:, 0])
    out.append(dict(ma="netflow_dai", ten="Dòng ròng vào sàn (toàn lịch sử, từ 2013)", tu=str(sub.index[0].date()), den=str(sub.index[-1].date()),
                    n=len(sub), p=p, x_r=dict(F=r(F1, 2), p=r(p1, 4), he_so=r(b1, 3), p_winsor=r(pw, 4), rho=r(rho, 3), p_rho=r(prho, 4)), r_x=dict(F=r(F2, 2), p=r(p2, 4), he_so=r(b2, 4)), dfd=d1))
    ws = w.loc["2022-12-11":]
    chuoi = dict(ngay=[str(d.date()) for d in ws.index], gia=r(ws["gia"], 2), r=r(ws["r"], 2), zcdd=r(ws["zcdd"], 2), netflow=r(ws["netflow"], 2),
                 dwhale=r(ws["dwhale"], 2), old=r(ws["old"], 2))
    return out, chuoi


def main():
    df, gia = nap()
    evs = bang_su_kien()
    sk, gop = nghien_cuu_su_kien(df, evs)
    t2 = kiem_dinh_T2(df, evs)
    gr, chuoi = kiem_dinh_granger(df)
    d0 = df.dropna(subset=["zcdd"]).index
    kq = dict(meta=dict(tu_onchain=str(d0[0].date()), den=str(df.index[-1].date()), uoc_luong=list(UOC_LUONG),
                        cua_so={k: list(v) for k, v in CUA_SO.items()}, L_T2=L_T2, n_hoan_vi=N_HOAN_VI, nhom=NHOM,
                        bien_x=[dict(ma=a, ten=b, mo_ta=c) for a, b, c in BIEN_X], tuoi_cu=gia),
              su_kien=sk, gop=gop, t2=t2, granger=gr, chuoi=chuoi)
    (HERE / "ket_qua_gd2.json").write_text(json.dumps(kq, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    import sys
    sys.path.insert(0, str(HERE))
    import dung_trang
    dung_trang.main()
    for e in sk:
        print(e["ma"], "β", e["beta"], "σ", e["sigma"], {k: (v["car"], v["p"]) for k, v in e["car"].items()})
    print("gộp bán:", gop["car"])
    for k in t2["ket_qua"]:
        print("T2", k["ten"], k["n_sk"], "T2", k["T2"], "pF", k["p_F"], "pperm", k["p_perm"], [(d["ma"], d["hieu"], d["t"]) for d in k["don"]])
    for g in gr:
        print("Granger", g["ma"], g["tu"], g["n"], "p", g["p"], "x→r", g["x_r"], "r→x", g["r_x"])


if __name__ == "__main__":
    main()
