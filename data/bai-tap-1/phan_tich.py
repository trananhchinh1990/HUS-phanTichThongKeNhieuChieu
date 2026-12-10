"""Bài tập 1: nhận diện pha chu kỳ Bitcoin từ dữ liệu on-chain.

Chạy:  python data/bai-tap-1/phan_tich.py
Vào:   data/btc_weekly.csv (tạo bởi data/prepare_btc.py)
Ra:    data/bai-tap-1/ket_qua.json   (mọi con số của bài)
       data/bai-tap-1/index.html     (giao diện, nhúng sẵn ket_qua.json, mở trực tiếp bằng trình duyệt)

Các bước theo nội dung Buổi 1:
 (i)   vectơ X = (X_1..X_k)^T, ước lượng mu, Sigma, R
 (ii)  kiểm tra X ~ N_k: khoảng cách Mahalanobis so với chi^2_k, kiểm định Mardia
 (iii) PCA trên R: trị riêng, vết, chọn m; so sánh PCA giữa các chu kỳ halving
 (iv)  phân tích nhân tố (varimax)
 (v)   chia D_học (chu kỳ 1-3) / D_thử (chu kỳ 4), so phân phối hai tập
 (vi)  hồi quy logistic (K=2) và logistic đa thức (K=3) trên các thành phần chính
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.decomposition import FactorAnalysis
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "btc_weekly.csv"
H = 13                      # chân trời dự báo (tuần)
NGUONG = np.log(1.2)        # +-20% cho K = 3
HALVING_4 = pd.Timestamp("2024-04-20")

BIEN = [  # (mã, tên, giải thích)
    ("mvrv", "log MVRV", "log(vốn hoá thị trường / vốn hoá thực hiện): mức định giá so với giá vốn trung bình"),
    ("mom52", "Lợi suất 52 tuần", "log(P_t / P_{t-52}): đà tăng giá một năm qua"),
    ("g_adr", "Tăng trưởng địa chỉ hoạt động", "thay đổi 52 tuần của log số địa chỉ hoạt động"),
    ("g_tx", "Tăng trưởng số giao dịch", "thay đổi 52 tuần của log số giao dịch"),
    ("g_hash", "Tăng trưởng hashrate", "thay đổi 52 tuần của log hashrate"),
    ("g_fee", "Tăng trưởng phí (USD)", "thay đổi 52 tuần của log tổng phí tính bằng USD"),
    ("d_ex", "Thay đổi tỷ lệ BTC trên sàn", "thay đổi 52 tuần của (BTC trên sàn / tổng cung), điểm %"),
    ("netflow", "Dòng tiền ròng vào sàn 13 tuần", "tổng (vào sàn − ra sàn) 13 tuần / tổng cung, phần nghìn"),
]
KEYS = [b[0] for b in BIEN]
k = len(KEYS)


def r(x, d=4):
    """Làm tròn cho JSON (giữ None)."""
    if isinstance(x, (list, tuple, np.ndarray, pd.Series)):
        return [r(v, d) for v in (x.tolist() if isinstance(x, (np.ndarray, pd.Series)) else x)]
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    return round(float(x), d)


def pca(Z):
    """PCA trên ma trận tương quan của Z (đã chuẩn hoá). Trả về trị riêng giảm dần, vectơ riêng (cột)."""
    R = np.corrcoef(Z, rowvar=False)
    lam, E = np.linalg.eigh(R)
    o = np.argsort(lam)[::-1]
    lam, E = lam[o], E[:, o]
    # quy ước dấu: thành phần có trọng số lớn nhất (trị tuyệt đối) mang dấu dương
    for j in range(E.shape[1]):
        if E[np.argmax(np.abs(E[:, j])), j] < 0:
            E[:, j] *= -1
    return R, lam, E


def mardia(X):
    n, p = X.shape
    Xc = X - X.mean(0)
    S = np.cov(X, rowvar=False, bias=True)
    G = Xc @ np.linalg.inv(S) @ Xc.T
    b1 = (G ** 3).sum() / n ** 2
    b2 = (np.diag(G) ** 2).mean()
    df = p * (p + 1) * (p + 2) / 6
    s1 = n * b1 / 6
    z2 = (b2 - p * (p + 2)) / np.sqrt(8 * p * (p + 2) / n)
    return dict(b1=b1, chi2=s1, df=df, p_skew=stats.chi2.sf(s1, df),
                b2=b2, b2_ky_vong=p * (p + 2), z=z2, p_kurt=2 * stats.norm.sf(abs(z2)))


def main() -> None:
    w = pd.read_csv(SRC, parse_dates=["week_end"], index_col="week_end")
    lp = np.log(w["PriceUSD"])
    f = pd.DataFrame(index=w.index)
    f["mvrv"] = np.log(w["CapMVRVCur"])
    f["mom52"] = lp.diff(52)
    f["g_adr"] = np.log(w["AdrActCnt"]).diff(52)
    f["g_tx"] = np.log(w["TxCnt"]).diff(52)
    f["g_hash"] = np.log(w["HashRate"]).diff(52)
    f["g_fee"] = np.log(w["FeeTotNtv"] * w["PriceUSD"]).diff(52)
    f["d_ex"] = (w["SplyExNtv"] / w["SplyCur"] * 100).diff(52)
    f["netflow"] = w["NetFlowExNtv"].rolling(13).sum() / w["SplyCur"] * 1000
    fwd = lp.shift(-H) - lp
    d = f.join(w[["PriceUSD", "CapMVRVCur", "chu_ky"]]).assign(fwd=fwd).dropna(subset=KEYS)
    d["y2"] = np.where(d["fwd"].isna(), np.nan, (d["fwd"] > 0).astype(float))
    d["y3"] = np.where(d["fwd"].isna(), np.nan,
                       np.where(d["fwd"] < -NGUONG, 0, np.where(d["fwd"] > NGUONG, 2, 1)))
    X = d[KEYS].to_numpy()
    n = len(d)

    # ---------- (i) đặc trưng ----------
    mu, sd = X.mean(0), X.std(0, ddof=1)
    Z = (X - mu) / sd
    R, lam, E = pca(Z)
    S = np.cov(X, rowvar=False)

    # ---------- (ii) chuẩn nhiều chiều ----------
    Xc = X - mu
    d2 = np.einsum("ij,jk,ik->i", Xc, np.linalg.inv(S), Xc)
    d2s = np.sort(d2)
    q = stats.chi2.ppf((np.arange(1, n + 1) - 0.5) / n, k)
    md = mardia(X)
    ty_le_ngoai = float((d2 > stats.chi2.ppf(0.975, k)).mean() * 100)
    uni = [dict(ma=b[0], skew=r(stats.skew(X[:, j])), kurt=r(stats.kurtosis(X[:, j])),
                p_sw=r(stats.shapiro(X[:, j]).pvalue, 6)) for j, b in enumerate(BIEN)]

    # ---------- (iii) PCA ----------
    expl = lam / lam.sum() * 100
    cum = np.cumsum(expl)
    m = int(np.searchsorted(cum, 80) + 1)
    kaiser = int((lam > 1).sum())
    scores = Z @ E[:, :m]

    chu_ky = []
    for c in [1, 2, 3, 4]:
        idx = (d["chu_ky"] == c).to_numpy()
        Zc = (X[idx] - X[idx].mean(0)) / X[idx].std(0, ddof=1)
        _, lc, Ec = pca(Zc)
        cos = [abs(float(Ec[:, j] @ E[:, j])) for j in range(3)]
        chu_ky.append(dict(chu_ky=c, so_tuan=int(idx.sum()), tu=str(d.index[idx][0].date()),
                           den=str(d.index[idx][-1].date()), giai_thich=r(lc / lc.sum() * 100, 1),
                           cos=r(cos, 3), tai=r(Ec[:, :2].T, 3)))

    # ---------- (iv) phân tích nhân tố ----------
    l = max(2, kaiser)
    fa = FactorAnalysis(n_components=l, rotation="varimax", random_state=0).fit(Z)
    L = fa.components_.T
    for j in range(l):
        if L[np.argmax(np.abs(L[:, j])), j] < 0:
            L[:, j] *= -1
    h2 = (L ** 2).sum(1)

    # ---------- (v) D_học / D_thử ----------
    lab = d["fwd"].notna().to_numpy()
    hoc = lab & (d.index + pd.Timedelta(weeks=H) < HALVING_4)   # nhãn của D_học không chạm sang D_thử
    thu = lab & (d.index >= HALVING_4)
    mu_h, sd_h = X[hoc].mean(0), X[hoc].std(0, ddof=1)
    Zh, Zt = (X[hoc] - mu_h) / sd_h, (X[thu] - mu_h) / sd_h
    _, lam_h, E_h = pca(Zh)
    Ph, Pt = Zh @ E_h[:, :m], Zt @ E_h[:, :m]
    so_sanh = [dict(ma=b[0], tb_hoc=r(X[hoc, j].mean()), tb_thu=r(X[thu, j].mean()),
                    sd_hoc=r(X[hoc, j].std(ddof=1)), sd_thu=r(X[thu, j].std(ddof=1)),
                    p_ks=r(stats.ks_2samp(X[hoc, j], X[thu, j]).pvalue, 6))
               for j, b in enumerate(BIEN)]

    # ---------- (vi) logistic ----------
    def mo_hinh(K):
        y = d[f"y{K}"].to_numpy()
        yh, yt = y[hoc].astype(int), y[thu].astype(int)
        lop = list(range(K))
        out = {}
        for ten, A, B in [("pc", Ph, Pt), ("tat_ca", Zh, Zt)]:
            clf = LogisticRegression(max_iter=2000).fit(A, yh)
            pr = clf.predict(B)
            cm = [[int(((yt == a) & (pr == b)).sum()) for b in lop] for a in lop]
            out[ten] = dict(acc_hoc=r((clf.predict(A) == yh).mean() * 100, 1),
                            acc_thu=r((pr == yt).mean() * 100, 1), nham_lan=cm,
                            he_so=r(np.atleast_2d(clf.coef_), 3), chan=r(np.atleast_1d(clf.intercept_), 3),
                            xs_thu=r(clf.predict_proba(B), 3) if ten == "pc" else None)
            if ten == "pc":
                # nhận định tuần mới nhất: mô hình học trên D_học, áp vào tuần cuối có số liệu
                zlast = (X[-1] - mu_h) / sd_h
                out["tuan_cuoi"] = r(clf.predict_proba((zlast @ E_h[:, :m])[None, :])[0], 3)
        da_so = int(np.bincount(yh).argmax())
        out["co_so"] = dict(lop=da_so, acc_thu=r((yt == da_so).mean() * 100, 1))
        out["tan_suat_hoc"] = r(np.bincount(yh, minlength=K) / len(yh) * 100, 1)
        out["tan_suat_thu"] = r(np.bincount(yt, minlength=K) / len(yt) * 100, 1)
        return out

    m2, m3 = mo_hinh(2), mo_hinh(3)

    # ---------- xuất ----------
    pc_cuoi = (X[-1] - mu_h) / sd_h @ E_h[:, :m]
    kq = dict(
        meta=dict(nguon="Coin Metrics Community (github.com/coinmetrics/data), bản tải 10/12/2026",
                  tu=str(d.index[0].date()), den=str(d.index[-1].date()), n=n, k=k, H=H,
                  nguong_pct=20, halving=["2012-11-28", "2016-07-09", "2020-05-11", "2024-04-20"]),
        bien=[dict(ma=a, ten=b, mo_ta=c) for a, b, c in BIEN],
        dac_trung=dict(mu=r(mu), sd=r(sd), R=r(R, 3), det_R=r(np.linalg.det(R), 6),
                       hang=int(np.linalg.matrix_rank(S)), tr_S=r(np.trace(S)), tr_R=r(np.trace(R), 3)),
        chuan=dict(d2=r(d2s[:: max(1, n // 300)], 3), q=r(q[:: max(1, n // 300)], 3), mardia=r_dict(md),
                   ngoai_975=r(ty_le_ngoai, 1), don_bien=uni),
        pca=dict(lam=r(lam), expl=r(expl, 2), cum=r(cum, 2), m=m, kaiser=kaiser, tai=r(E[:, :4].T, 3),
                 corr_pc_bien=r((E[:, :m] * np.sqrt(lam[:m])).T, 3), chu_ky=chu_ky),
        fa=dict(l=l, tai=r(L.T, 3), h2=r(h2, 3), psi=r(fa.noise_variance_, 3)),
        phan_lop=dict(n_hoc=int(hoc.sum()), n_thu=int(thu.sum()),
                      hoc_tu=str(d.index[hoc][0].date()), hoc_den=str(d.index[hoc][-1].date()),
                      thu_tu=str(d.index[thu][0].date()), thu_den=str(d.index[thu][-1].date()),
                      lam_hoc=r(lam_h / lam_h.sum() * 100, 2), so_sanh=so_sanh, k2=m2, k3=m3,
                      ngay_thu=[str(t.date()) for t in d.index[thu]]),
        tuan_cuoi=dict(ngay=str(d.index[-1].date()), gia=r(d["PriceUSD"].iloc[-1], 0),
                       mvrv=r(d["CapMVRVCur"].iloc[-1], 3), pc=r(pc_cuoi, 3),
                       x=r(X[-1]), pct=r([stats.percentileofscore(X[:, j], X[-1, j]) for j in range(k)], 0)),
        chuoi=dict(ngay=[str(t.date()) for t in d.index], gia=r(d["PriceUSD"], 2), chu_ky=d["chu_ky"].astype(int).tolist(),
                   x=r(X.T), pc=r(scores.T, 3), fwd=r(d["fwd"], 4),
                   y3=[None if np.isnan(v) else int(v) for v in d["y3"]]),
    )
    (HERE / "ket_qua.json").write_text(json.dumps(kq, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tpl = (HERE / "giao_dien.html").read_text(encoding="utf-8")
    (HERE / "index.html").write_text(tpl.replace("/*__KET_QUA__*/null", json.dumps(kq, ensure_ascii=False, separators=(",", ":"))),
                                     encoding="utf-8")

    print(f"n={n} tuần ({kq['meta']['tu']} → {kq['meta']['den']}), k={k}")
    print("trị riêng:", r(lam, 3), "| giải thích tích luỹ %:", r(cum, 1), "| m =", m, "| Kaiser =", kaiser)
    print("Mardia: p_skew=%.2e p_kurt=%.2e | ngoài chi2_0.975: %.1f%%" % (md["p_skew"], md["p_kurt"], ty_le_ngoai))
    print("PC1 tải:", dict(zip(KEYS, r(E[:, 0], 2))))
    print("PC2 tải:", dict(zip(KEYS, r(E[:, 1], 2))))
    for c in chu_ky:
        print("chu kỳ", c["chu_ky"], c["so_tuan"], "tuần, giải thích", c["giai_thich"][:3], "cos", c["cos"])
    print("FA l=%d, tải:" % l, r(L, 2))
    print("D_học", hoc.sum(), "D_thử", thu.sum())
    for K, mm in [(2, m2), (3, m3)]:
        print(f"K={K}: PC acc học {mm['pc']['acc_hoc']} thử {mm['pc']['acc_thu']} | 8 biến thử {mm['tat_ca']['acc_thu']} | cơ sở {mm['co_so']} | tần suất học {mm['tan_suat_hoc']} thử {mm['tan_suat_thu']}")
    print("tuần cuối:", kq["tuan_cuoi"])
    print("K3 tuần cuối xs:", m3["tuan_cuoi"], "K2:", m2["tuan_cuoi"])


def r_dict(dct):
    return {a: r(b, 6) for a, b in dct.items()}


if __name__ == "__main__":
    main()
