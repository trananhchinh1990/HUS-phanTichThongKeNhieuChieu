"""Bài tập 1, Giả định 3: chu kỳ Bitcoin do lãi suất Mỹ, thanh khoản USD (dòng tiền) và hành vi của các tổ chức lớn chi phối.

Chạy:  python data/bai-tap-1/phan_tich_gd3.py      (tự gọi dung_trang.py để dựng lại index.html)
Vào:   data/nguon/coinmetrics_btc.csv, thi_truong.csv, vi_mo/*.csv, bgeometrics/*.csv
Ra:    data/bai-tap-1/ket_qua_gd3.json

Bốn phần:
 (A) Lãi suất: nghiên cứu sự kiện quanh mọi lần Fed đổi mục tiêu lãi suất (suy ra từ biên trên của mục tiêu, NY Fed).
 (B) Dòng tiền: tương quan chính tắc (CCA) giữa khối vĩ mô X (thanh khoản ròng, lợi suất, USD, Nasdaq) và khối crypto Y
     (lợi suất BTC, cung stablecoin, dòng ròng vào sàn); kiểm định Bartlett cho số cặp chính tắc có ý nghĩa.
 (C) Nhân quả Granger theo tuần cho từng biến vĩ mô / dòng tiền / tổ chức.
 (D) Dấu vết thao túng / tổ chức lớn: (D1) Tether in tiền sau khi giá giảm rồi giá tăng? (Griffin & Shams 2020);
     (D2) dòng ETF dẫn giá hay đi theo giá; (D3) funding rate cực đoan và lợi suất 7 ngày sau.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from phan_tich_gd2 import chon_p, granger, r  # noqa: E402  (dùng lại VAR / Granger của Giả định 2)

NGUON = HERE.parent / "nguon"
VM, BG = NGUON / "vi_mo", NGUON / "bgeometrics"
RNG = np.random.default_rng(20261210)
N_HV = 10000
# Dữ liệu stablecoin của DefiLlama chưa đầy đủ trước 2020 (chưa tính USDT trên Omni), nên mọi phân tích có stablecoin bắt đầu từ 2020
BAT_DAU_ST = "2020-01-01"


def csv1(path, cot=None):
    if not path.exists():
        return None
    d = pd.read_csv(path)
    idx = pd.to_datetime(d.iloc[:, 0], format="mixed")
    s = d[cot] if cot else d.iloc[:, 1]
    return pd.Series(pd.to_numeric(s, errors="coerce").to_numpy(), index=idx).dropna().sort_index()


def nap():
    cm = pd.read_csv(NGUON / "coinmetrics_btc.csv", parse_dates=["time"]).set_index("time")
    cm = cm[["PriceUSD", "FlowInExNtv", "FlowOutExNtv", "SplyCur"]].dropna()
    mk = pd.read_csv(NGUON / "thi_truong.csv", parse_dates=["date"]).set_index("date")
    idx = pd.date_range("2014-01-01", cm.index[-1], freq="D")
    df = pd.DataFrame(index=idx)
    df["gia"] = cm["PriceUSD"].reindex(idx)
    df["r"] = np.log(df["gia"]).diff() * 100
    for c, ten in (("^IXIC", "ndq"), ("DX-Y.NYB", "dxy")):
        df[ten] = mk[c].reindex(idx).ffill(limit=4)
    df["netflow"] = (cm["FlowInExNtv"] - cm["FlowOutExNtv"]).reindex(idx) / cm["SplyCur"].reindex(idx) * 1e4
    for ten in ("effr", "fed_muc_tieu_tren", "ls_2n", "ls_10n", "ls_3t"):
        s = csv1(VM / f"{ten}.csv")
        df[ten] = s.reindex(idx).ffill(limit=5) if s is not None else np.nan
    walcl, tga, rrp = csv1(VM / "fed_tong_tai_san.csv"), csv1(VM / "tga.csv"), csv1(VM / "rrp.csv")
    df["walcl"] = (walcl / 1e3).reindex(idx).ffill(limit=8)              # tỷ USD, số thứ Tư giữ cho cả tuần
    df["tga"] = tga.reindex(idx).ffill(limit=5)
    df["rrp"] = rrp.reindex(idx).ffill(limit=5).fillna(0) if rrp is not None else 0
    df["nl"] = df["walcl"] - df["tga"] - df["rrp"]                      # thanh khoản ròng, tỷ USD
    m2 = csv1(VM / "m2.csv")
    df["m2"] = m2.reindex(idx, method="ffill") if m2 is not None else np.nan
    for ten in ("stablecoin_tong", "usdt"):
        s = csv1(VM / f"{ten}.csv")
        df[ten] = s.reindex(idx) if s is not None else np.nan
    df["etf"] = csv1(BG / "etf-flow-btc.csv").reindex(idx)
    fr = csv1(BG / "funding-rate.csv", "fundingRate")
    df["funding"] = (fr.groupby(fr.index.normalize()).mean() * 3 * 365 * 100).reindex(idx)   # %/năm
    return df.loc[:df["r"].last_valid_index()]


# ---------------- (A) Fed đổi lãi suất ----------------
def su_kien_fed(df):
    tt = df["fed_muc_tieu_tren"].dropna()
    ch = tt.diff()
    ch = ch[ch.abs() > 1e-9]
    pos = {d: i for i, d in enumerate(df.index)}
    r_, rn = df["r"].to_numpy(), np.log(df["ndq"]).diff().to_numpy() * 100
    CS = {"truoc": (-5, -1), "n1": (0, 1), "n5": (0, 5), "n20": (0, 20)}
    out = []
    for d_hl, dv in ch.items():
        d0 = d_hl - pd.Timedelta(days=1)          # ngày công bố = ngày trước ngày có hiệu lực
        if d0 not in pos:
            continue
        t0 = pos[d0]
        if t0 - 180 < 0 or t0 + 20 >= len(r_):
            continue
        uoc = r_[t0 - 180:t0 - 30]
        mu, sd = np.nanmean(uoc), np.nanstd(uoc, ddof=1)
        un = rn[t0 - 180:t0 - 30]
        mun = np.nanmean(un)
        e = dict(ngay=str(d0.date()), thay_doi=r(dv * 100, 0), muc_moi=r(tt[d_hl], 2),
                 loai="tang" if dv > 0 else "giam", khan_cap=bool(d0.dayofweek >= 5 or str(d0.date()) in ("2020-03-03",)))
        for k, (u, v) in CS.items():
            L = v - u + 1
            car = np.nansum(r_[t0 + u:t0 + v + 1] - mu)
            carn = np.nansum(rn[t0 + u:t0 + v + 1] - mun)
            e[k] = dict(car=r(car, 2), t=r(car / (sd * np.sqrt(L)), 2), ndq=r(carn, 2))
        out.append(e)
    tong = {}
    for nhom in ("tang", "giam", "tat_ca"):
        sub = [e for e in out if nhom == "tat_ca" or e["loai"] == nhom]
        tong[nhom] = {"n": len(sub)}
        for k in CS:
            x = np.array([e[k]["car"] for e in sub])
            xn = np.array([e[k]["ndq"] for e in sub])
            t, p = stats.ttest_1samp(x, 0)
            tong[nhom][k] = dict(tb=r(x.mean(), 2), sd=r(x.std(ddof=1), 2), t=r(t, 2), p=r(p, 4), duong=int((x > 0).sum()),
                                 tb_ndq=r(xn.mean(), 2), p_ndq=r(stats.ttest_1samp(xn, 0)[1], 4))
    hieu = {}
    for k in CS:
        a = [e[k]["car"] for e in out if e["loai"] == "tang"]
        b = [e[k]["car"] for e in out if e["loai"] == "giam"]
        t, p = stats.ttest_ind(a, b, equal_var=False)
        hieu[k] = dict(hieu=r(np.mean(a) - np.mean(b), 2), t=r(t, 2), p=r(p, 4))
    return dict(su_kien=out, tong=tong, hieu=hieu, cua_so={k: list(v) for k, v in CS.items()})


# ---------------- (B) CCA ----------------
def cca(X, Y):
    X = (X - X.mean(0)) / X.std(0, ddof=1)
    Y = (Y - Y.mean(0)) / Y.std(0, ddof=1)
    n = len(X)
    Sxx, Syy, Sxy = X.T @ X / (n - 1), Y.T @ Y / (n - 1), X.T @ Y / (n - 1)

    def isqrt(S):
        w, V = np.linalg.eigh(S)
        return V @ np.diag(w ** -.5) @ V.T
    M = isqrt(Sxx) @ Sxy @ isqrt(Syy)
    U, s, Vt = np.linalg.svd(M, full_matrices=False)
    a = isqrt(Sxx) @ U            # hệ số chính tắc của X
    b = isqrt(Syy) @ Vt.T
    Ux, Vy = X @ a, Y @ b
    # đổi dấu để tải của biến lớn nhất trong khối Y dương (chỉ để dễ đọc)
    for j in range(len(s)):
        ly = np.corrcoef(np.c_[Y, Vy[:, j]], rowvar=False)[-1, :-1]
        if ly[np.argmax(np.abs(ly))] < 0:
            a[:, j], b[:, j], Ux[:, j], Vy[:, j] = -a[:, j], -b[:, j], -Ux[:, j], -Vy[:, j]
    p, q = X.shape[1], Y.shape[1]
    bart = []
    for k in range(len(s)):
        chi = -(n - 1 - (p + q + 1) / 2) * np.log(np.prod(1 - s[k:] ** 2))
        df_ = (p - k) * (q - k)
        bart.append(dict(k=k, chi2=r(chi, 2), df=df_, p=r(stats.chi2.sf(chi, df_), 5)))
    tai_x = [[r(np.corrcoef(X[:, i], Ux[:, j])[0, 1], 2) for j in range(len(s))] for i in range(p)]
    tai_y = [[r(np.corrcoef(Y[:, i], Vy[:, j])[0, 1], 2) for j in range(len(s))] for i in range(q)]
    return s, bart, tai_x, tai_y


def phan_cca(df):
    w = pd.DataFrame({
        "nl": df["nl"].resample("W-WED").last(),
        "ls2": df["ls_2n"].resample("W-WED").last(),
        "ls10": df["ls_10n"].resample("W-WED").last(),
        "dxy": df["dxy"].resample("W-WED").last(),
        "ndq": df["ndq"].resample("W-WED").last(),
        "gia": df["gia"].resample("W-WED").last(),
        "st": df["stablecoin_tong"].resample("W-WED").last(),
        "netflow": df["netflow"].resample("W-WED").sum(min_count=7),
    })
    w = w.iloc[:-1]
    Z = pd.DataFrame({
        "d_nl": np.log(w["nl"]).diff() * 100, "d_ls2": w["ls2"].diff() * 100, "d_ls10": w["ls10"].diff() * 100,
        "d_dxy": np.log(w["dxy"]).diff() * 100, "r_ndq": np.log(w["ndq"]).diff() * 100,
        "r_btc": np.log(w["gia"]).diff() * 100, "d_st": np.log(w["st"]).diff() * 100, "netflow": w["netflow"],
    })
    BX = [("d_nl", "Δ thanh khoản ròng của Fed (%)"), ("d_ls2", "Δ lợi suất 2 năm (điểm cơ bản)"), ("d_ls10", "Δ lợi suất 10 năm (điểm cơ bản)"),
          ("d_dxy", "Δ chỉ số USD DXY (%)"), ("r_ndq", "Lợi suất Nasdaq (%)")]
    BY = [("r_btc", "Lợi suất BTC (%)"), ("d_st", "Δ cung stablecoin (%)"), ("netflow", "Dòng BTC ròng vào sàn (phần vạn cung)")]
    kq = {}
    for ten, tre in (("cung_tuan", 0), ("dan_truoc", 1)):
        Xd = Z[[c for c, _ in BX]].shift(tre)
        sub = pd.concat([Xd, Z[[c for c, _ in BY]]], axis=1).dropna()
        sub = sub.loc[BAT_DAU_ST:]
        X, Y = sub[[c for c, _ in BX]].to_numpy(), sub[[c for c, _ in BY]].to_numpy()
        s, bart, tx, ty = cca(X, Y)
        # hoán vị theo khối 13 tuần của Y để giữ tự tương quan: phân phối của ρ1 dưới H0 "hai khối độc lập"
        n, B = len(Y), 13
        nb = n // B
        rho1 = np.empty(2000)
        for i in range(2000):
            sh = RNG.integers(1, nb)                    # dịch vòng theo khối
            Yp = np.roll(Y, sh * B, axis=0)
            rho1[i] = cca(X, Yp)[0][0]
        kq[ten] = dict(tu=str(sub.index[0].date()), den=str(sub.index[-1].date()), n=len(sub), rho=r(s, 3), bartlett=bart,
                       tai_x=tx, tai_y=ty, p_hv_rho1=r((1 + (rho1 >= s[0]).sum()) / 2001, 4),
                       R=[r(row, 2) for row in np.corrcoef(np.c_[X, Y], rowvar=False)])
    zs = Z.loc[BAT_DAU_ST:].dropna()
    chuoi = dict(ngay=[str(d.date()) for d in w.loc[BAT_DAU_ST:].index], nl=r(w["nl"].loc[BAT_DAU_ST:], 0),
                 gia=r(w["gia"].loc[BAT_DAU_ST:], 0), st=r(w["st"].loc[BAT_DAU_ST:], 1),
                 ls2=r(w["ls2"].loc[BAT_DAU_ST:], 2), ls10=r(w["ls10"].loc[BAT_DAU_ST:], 2), dxy=r(w["dxy"].loc[BAT_DAU_ST:], 2),
                 effr=r(df["effr"].resample("W-WED").last().reindex(w.index).loc[BAT_DAU_ST:], 2))
    return dict(bien_x=[dict(ma=a, ten=b) for a, b in BX], bien_y=[dict(ma=a, ten=b) for a, b in BY], ket_qua=kq), chuoi, Z


# ---------------- (C) Granger ----------------
def phan_granger(df, Z):
    w = pd.DataFrame({
        "r": df["r"].resample("W-WED").sum(min_count=7),
        "rm": np.log(df["ndq"]).diff().resample("W-WED").sum(min_count=7) * 100,
        "usdt": np.log(df["usdt"].resample("W-WED").last()).diff() * 100,
        "etf": df["etf"].resample("W-WED").sum(min_count=1) / 1e3,      # nghìn BTC
        "funding": df["funding"].resample("W-WED").mean().diff(),
        "effr": df["effr"].resample("W-WED").last().diff() * 100,
    }).iloc[:-1]
    w = w.join(Z[["d_nl", "d_ls2", "d_ls10", "d_dxy", "d_st"]])
    BIEN = [("d_nl", "Δ thanh khoản ròng của Fed", "2015-01-01"), ("effr", "Δ lãi suất Fed (EFFR)", "2015-01-01"),
            ("d_ls2", "Δ lợi suất 2 năm", "2015-01-01"), ("d_ls10", "Δ lợi suất 10 năm", "2015-01-01"),
            ("d_dxy", "Δ chỉ số USD DXY", "2015-01-01"), ("d_st", "Δ cung stablecoin (tổng)", BAT_DAU_ST),
            ("usdt", "Δ cung USDT", BAT_DAU_ST), ("etf", "Dòng BTC ròng vào ETF (nghìn BTC/tuần)", "2024-01-17"),
            ("funding", "Δ funding rate", "2022-12-14")]
    out = []
    for c, ten, tu in BIEN:
        if c not in w or w[c].notna().sum() < 60:
            continue
        sub = w[["r", c, "rm"]].loc[tu:].dropna()
        if c == "rm":
            continue
        Y = sub.to_numpy()
        p = chon_p(Y)
        F1, p1, d1, b1 = granger(Y, p, 1, 0)
        F2, p2, _, b2 = granger(Y, p, 0, 1)
        Yw = Y.copy()
        for j in range(3):
            lo, hi = np.quantile(Yw[:, j], [.025, .975])
            Yw[:, j] = np.clip(Yw[:, j], lo, hi)
        pw = granger(Yw, p, 1, 0)[1]
        pw2 = granger(Yw, p, 0, 1)[1]
        rho, prho = stats.spearmanr(Y[:-1, 1], Y[1:, 0])
        out.append(dict(ma=c, ten=ten, tu=str(sub.index[0].date()), den=str(sub.index[-1].date()), n=len(sub), p=p,
                        x_r=dict(F=r(F1, 2), p=r(p1, 4), he_so=r(b1, 4), p_winsor=r(pw, 4), rho=r(rho, 3), p_rho=r(prho, 4)),
                        r_x=dict(F=r(F2, 2), p=r(p2, 4), he_so=r(b2, 4), p_winsor=r(pw2, 4))))
    return out


# ---------------- (D) dấu vết tổ chức lớn ----------------
def phan_thao_tung(df):
    kq = {}
    r_ = df["r"]
    # D1: Tether in tiền
    if df["usdt"].notna().sum() > 500:
        u = df["usdt"].loc[BAT_DAU_ST:]
        du = u.diff()
        du = du[du.index.to_series().diff().dt.days == 1]          # chỉ lấy thay đổi giữa hai ngày liền nhau
        nguong = du.quantile(.95)
        mint = du[du >= nguong].index
        pos = {d: i for i, d in enumerate(df.index)}
        rr = r_.to_numpy()
        ok_idx = np.array([pos[d] for d in du.index if d in pos and pos[d] >= 3 and pos[d] + 7 < len(rr)])
        mint_idx = np.array([pos[d] for d in mint if d in pos and pos[d] >= 3 and pos[d] + 7 < len(rr)])

        def tk(ix):
            truoc = np.array([np.nansum(rr[i - 3:i]) for i in ix])
            sau = np.array([np.nansum(rr[i + 1:i + 8]) for i in ix])
            return truoc, sau
        tr, sa = tk(mint_idx)
        tr_all, sa_all = tk(ok_idx)
        hv_tr, hv_sa = np.empty(N_HV), np.empty(N_HV)
        for i in range(N_HV):
            pick = RNG.choice(len(ok_idx), size=len(mint_idx), replace=False)
            hv_tr[i], hv_sa[i] = tr_all[pick].mean(), sa_all[pick].mean()
        p_tr = (1 + (hv_tr <= tr.mean()).sum()) / (1 + N_HV)       # một phía: trước khi in, giá giảm?
        p_sa = (1 + (hv_sa >= sa.mean()).sum()) / (1 + N_HV)       # một phía: sau khi in, giá tăng?
        kq["tether"] = dict(tu=str(du.index[0].date()), den=str(du.index[-1].date()), n_ngay=len(ok_idx), n_in=len(mint_idx),
                            nguong=r(nguong, 3), truoc=dict(tb=r(tr.mean(), 2), tb_moi_ngay=r(tr_all.mean(), 2), p=r(p_tr, 4)),
                            sau=dict(tb=r(sa.mean(), 2), tb_moi_ngay=r(sa_all.mean(), 2), p=r(p_sa, 4)),
                            phan_bo_sau=r(np.quantile(hv_sa, [.025, .5, .975]), 2))
    # D2: ETF theo ngày giao dịch
    etf = df["etf"].dropna()
    if len(etf) > 100:
        g = df["gia"].reindex(etf.index)
        e = pd.DataFrame({"r": np.log(g).diff() * 100, "etf": etf / 1e3, "rm": np.log(df["ndq"].reindex(etf.index)).diff() * 100}).dropna()
        Y = e.to_numpy()
        p = chon_p(Y, 5)
        F1, p1, _, b1 = granger(Y, p, 1, 0)
        F2, p2, _, b2 = granger(Y, p, 0, 1)
        same = stats.pearsonr(e["etf"], e["r"])
        kq["etf"] = dict(tu=str(e.index[0].date()), den=str(e.index[-1].date()), n=len(e), p=p,
                         etf_r=dict(F=r(F1, 2), p=r(p1, 4), he_so=r(b1, 3)), r_etf=dict(F=r(F2, 2), p=r(p2, 4), he_so=r(b2, 3)),
                         cung_ngay=dict(rho=r(same[0], 3), p=r(same[1], 5)))
    # D3: funding cực đoan -> lợi suất 7 ngày sau; p bằng dịch vòng chuỗi funding (giữ tự tương quan)
    f = df["funding"].dropna()
    if len(f) > 300:
        fwd = (np.log(df["gia"]).shift(-7) - np.log(df["gia"])).reindex(f.index) * 100
        d = pd.DataFrame({"f": f, "fwd": fwd}).dropna()
        hi, lo = d["f"].quantile(.9), d["f"].quantile(.1)

        def gap(ff):
            return d["fwd"][ff >= hi].mean() - d["fwd"][ff <= lo].mean()
        g0 = gap(d["f"])
        fv = d["f"].to_numpy()
        hv = np.array([gap(pd.Series(np.roll(fv, RNG.integers(30, len(fv) - 30)), index=d.index)) for _ in range(5000)])
        kq["funding"] = dict(tu=str(d.index[0].date()), den=str(d.index[-1].date()), n=len(d), nguong_cao=r(hi, 1), nguong_thap=r(lo, 1),
                             fwd_cao=r(d["fwd"][d["f"] >= hi].mean(), 2), fwd_thap=r(d["fwd"][d["f"] <= lo].mean(), 2),
                             fwd_tb=r(d["fwd"].mean(), 2), chenh=r(g0, 2), p_hai_phia=r((1 + (np.abs(hv) >= abs(g0)).sum()) / 5001, 4))
    return kq


def main():
    df = nap()
    A = su_kien_fed(df)
    B, chuoi, Z = phan_cca(df)
    C = phan_granger(df, Z)
    D = phan_thao_tung(df)
    kq = dict(meta=dict(den=str(df.index[-1].date()), n_hv=N_HV), lai_suat=A, cca=B, granger=C, thao_tung=D, chuoi=chuoi)
    (HERE / "ket_qua_gd3.json").write_text(json.dumps(kq, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    import dung_trang
    dung_trang.main()
    print("Fed:", len(A["su_kien"]), "sự kiện;", {k: {kk: (v[kk]["tb"], v[kk]["p"]) for kk in A["cua_so"]} for k, v in A["tong"].items()})
    print("hiệu tăng-giảm:", A["hieu"])
    for k, v in B["ket_qua"].items():
        print("CCA", k, v["n"], "rho", v["rho"], "bartlett p", [b["p"] for b in v["bartlett"]], "p hv", v["p_hv_rho1"])
        print("   tải X", v["tai_x"], "\n   tải Y", v["tai_y"])
    for g in C:
        print("Granger", g["ma"], g["n"], "p", g["p"], "x→r", g["x_r"], "r→x", g["r_x"])
    print("D", json.dumps(D, ensure_ascii=False))


if __name__ == "__main__":
    main()
