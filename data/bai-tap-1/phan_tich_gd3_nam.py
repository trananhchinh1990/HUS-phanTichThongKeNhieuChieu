"""Bài tập 1, Giả định 3, mục (E): kiểm định vĩ mô ở tần suất năm, bao trọn các chu kỳ giá Bitcoin.

Chạy:  python data/bai-tap-1/phan_tich_gd3_nam.py    (tự gọi dung_trang.py)
Vào:   data/nguon/coinmetrics_btc.csv, thi_truong.csv, vi_mo/*.csv
Ra:    data/bai-tap-1/ket_qua_gd3_nam.json

Vấn đề: theo năm BTC chỉ có ~15 quan sát và 3 chu kỳ trọn (đáy → đáy). Cách làm:
 (E1) Mẫu cắt từ đáy đến đáy (2 và 3 chu kỳ) cùng toàn bộ mẫu.
 (E2) Hồi quy lợi suất 52 tuần tới (và cùng 52 tuần) theo thay đổi 12 tháng của biến vĩ mô, dữ liệu tuần chồng lấn.
      Sai số chuẩn Newey–West (trễ 52); p bằng dịch vòng biến vĩ mô so với BTC (dịch ≥ 104 tuần). Phép dịch giữ nguyên
      tự tương quan của cả hai chuỗi, nên kiểm soát được hồi quy giả và độ chệch Stambaugh do biến giải thích bền vững.
 (E3) So sánh điều kiện vĩ mô giữa các pha tăng và pha giảm; hoán vị chính xác nhãn pha. Tương quan chéo có trễ
      (biến vĩ mô dẫn trước BTC bao nhiêu tuần), dải tin cậy bằng dịch vòng, có hiệu chỉnh cho việc dò nhiều độ trễ.
 (E4) Wavelet coherence (Morlet, ω0 = 6) giữa giá BTC đã bỏ xu hướng luỹ thừa và thanh khoản toàn cầu / lợi suất 2 năm;
      ngưỡng 95% bằng mô phỏng AR(1) (Torrence & Compo 1998; Grinsted và cộng sự 2004).
 (E5) Mượn chu kỳ của Nasdaq từ 1971: cùng hồi quy 12 tháng trên dữ liệu tháng.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from phan_tich_gd2 import r  # noqa: E402
from phan_tich_gd3 import csv1  # noqa: E402

NGUON = HERE.parent / "nguon"
VM = NGUON / "vi_mo"
RNG = np.random.default_rng(20261211)
N_MC = 300

# Cửa sổ tìm đỉnh / đáy (giá cao nhất / thấp nhất trong cửa sổ)
DAY_CS = [("2011-06-09", "2012-03-01"), ("2014-06-01", "2015-12-31"), ("2018-06-01", "2019-03-31"), ("2022-06-01", "2023-01-31")]
DINH_CS = [("2013-06-01", "2014-01-31"), ("2017-06-01", "2018-01-31"), ("2021-01-01", "2021-12-31"), ("2024-06-01", "2026-12-31")]
HALVING = ["2012-11-28", "2016-07-09", "2020-05-11", "2024-04-20"]


# ---------------- dữ liệu ----------------
def nap_tuan():
    cm = pd.read_csv(NGUON / "coinmetrics_btc.csv", parse_dates=["time"]).set_index("time")["PriceUSD"].dropna()
    cm = cm[cm > 0]
    mk = pd.read_csv(NGUON / "thi_truong.csv", parse_dates=["date"]).set_index("date")
    idx = pd.date_range("2002-12-18", cm.index[-1], freq="D")
    d = pd.DataFrame(index=idx)
    d["gia"] = cm.reindex(idx)
    d["ndq"] = mk["^IXIC"].reindex(idx).ffill(limit=5)
    d["dxy"] = mk["DX-Y.NYB"].reindex(idx).ffill(limit=5)
    fed = csv1(VM / "fed_tong_tai_san.csv") / 1e3                                     # tỷ USD
    d["fed"] = fed.reindex(idx).ffill(limit=10)
    ecb, eur = csv1(VM / "ecb_tong_tai_san.csv"), csv1(VM / "usd_moi_eur.csv")
    boj, jpy = csv1(VM / "boj_tong_tai_san.csv"), csv1(VM / "jpy_moi_usd.csv")
    if ecb is not None and boj is not None:
        e = ecb.reindex(idx).ffill(limit=10) * eur.reindex(idx).ffill(limit=10) / 1e3   # tỷ USD
        b = boj.reindex(idx).ffill(limit=40) * 0.1 / jpy.reindex(idx).ffill(limit=10)   # trăm triệu yên → tỷ USD
        d["gl"] = d["fed"] + e + b
    else:
        d["gl"] = np.nan
    tga, rrp = csv1(VM / "tga.csv"), csv1(VM / "rrp.csv")
    d["nl"] = d["fed"] - tga.reindex(idx).ffill(limit=5) - rrp.reindex(idx).ffill(limit=5).fillna(0)
    d["m2"] = csv1(VM / "m2.csv").reindex(idx, method="ffill")
    for ten in ("effr", "ls_2n"):
        d[ten] = csv1(VM / f"{ten}.csv").reindex(idx).ffill(limit=6)
    w = d.resample("W-WED").last()
    w.loc[w.index < "2015-01-01", "nl"] = np.nan           # TGA chỉ có từ 2015
    return w


def bien(w):
    """Biến 12 tháng (52 tuần) của BTC và vĩ mô, đơn vị %, điểm % hoặc log %."""
    L = lambda s: np.log(s) * 100
    X = pd.DataFrame(index=w.index)
    X["gl"] = L(w["gl"]).diff(52)
    X["fed"] = L(w["fed"]).diff(52)
    X["nl"] = L(w["nl"]).diff(52)
    X["m2"] = L(w["m2"]).diff(52)
    X["effr"] = w["effr"].diff(52)
    X["ls2"] = w["ls_2n"].diff(52)
    X["dxy"] = L(w["dxy"]).diff(52)
    X["ndq"] = L(w["ndq"]).diff(52)
    y_cung = L(w["gia"]).diff(52)
    y_toi = L(w["gia"]).shift(-52) - L(w["gia"])
    return X, y_cung, y_toi


TEN_X = {"gl": "Thanh khoản toàn cầu (Fed + ECB + BOJ, USD)", "fed": "Tổng tài sản Fed", "nl": "Thanh khoản ròng Mỹ (Fed − TGA − repo ngược)",
         "m2": "M2 Mỹ", "effr": "Lãi suất Fed (điểm %)", "ls2": "Lợi suất 2 năm (điểm %)", "dxy": "Chỉ số USD DXY", "ndq": "Nasdaq"}


# ---------------- đỉnh đáy, pha ----------------
def dinh_day(gia_ngay):
    day = [gia_ngay[a:b].idxmin() for a, b in DAY_CS]
    dinh = [gia_ngay[a:b].idxmax() for a, b in DINH_CS]
    return day, dinh


# ---------------- hồi quy có sai số Newey–West ----------------
def ols_nw(y, x, lag):
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    u = y - X @ b
    Xu = X * u[:, None]
    S = Xu.T @ Xu
    for l in range(1, lag + 1):
        G = Xu[l:].T @ Xu[:-l]
        S += (1 - l / (lag + 1)) * (G + G.T)
    XXi = np.linalg.inv(X.T @ X)
    V = XXi @ S @ XXi
    r2 = 1 - u.var() / y.var()
    return b[1], b[1] / np.sqrt(V[1, 1]), r2


def hoi_quy(y, x, lag, min_dich):
    """β theo 1 độ lệch chuẩn của x; t Newey–West; p dịch vòng (x dịch so với y, giữ tự tương quan)."""
    m = y.notna() & x.notna()
    yy, xx = y[m].to_numpy(), x[m].to_numpy()
    n = len(yy)
    if n < 3 * min_dich:
        return None
    xs = (xx - xx.mean()) / xx.std()
    b, t, r2 = ols_nw(yy, xs, lag)
    rho = np.corrcoef(yy, xs)[0, 1]
    dich = np.array([np.corrcoef(yy, np.roll(xs, k))[0, 1] for k in range(min_dich, n - min_dich + 1)])
    p = float((np.abs(dich) >= abs(rho) - 1e-12).mean())
    from scipy import stats
    p_nw = 2 * stats.norm.sf(abs(t))
    rs = stats.spearmanr(yy, xs)[0]
    return dict(n=n, tu=str(y[m].index[0].date()), den=str(y[m].index[-1].date()), beta=r(b, 2), t_nw=r(t, 2),
                p_nw=r(p_nw, 4), p_dich=r(p, 4), n_dich=len(dich), rho=r(rho, 3), spearman=r(rs, 3), r2=r(r2, 3))


def phan_hoi_quy(X, y_cung, y_toi, mau):
    out = {}
    for ten_mau, (a, b) in mau.items():
        out[ten_mau] = {}
        for k in TEN_X:
            x = X[k][a:b]
            # dự báo: x tại t, lợi suất t → t+52 phải kết thúc trong mẫu
            b52 = pd.Timestamp(b) - pd.Timedelta(weeks=52)
            out[ten_mau][k] = dict(toi=hoi_quy(y_toi[a:b52], X[k][a:b52], 52, 104),
                                   cung=hoi_quy(y_cung[a:b], x, 52, 104))
    return out


# ---------------- (E3) pha ----------------
def phan_pha(w, day, dinh):
    """Pha tăng: đáy → đỉnh; pha giảm: đỉnh → đáy kế tiếp (pha cuối có thể chưa xong)."""
    moc = sorted([(d, "day") for d in day] + [(d, "dinh") for d in dinh])
    pha = []
    for (a, ka), (b, kb) in zip(moc, moc[1:] + [(w.index[-1], "nay")]):
        pha.append(dict(tu=a, den=b, loai="tang" if ka == "day" else "giam", do_dang=kb == "nay"))
    gt = lambda s, t: s[:t].dropna().iloc[-1] if s[:t].notna().any() else np.nan
    rows = []
    for p in pha:
        a, b = p["tu"], p["den"]
        nam = (b - a).days / 365.25
        e = dict(tu=str(a.date()), den=str(b.date()), loai=p["loai"], do_dang=p["do_dang"], thang=r(nam * 12, 1),
                 btc=r((gt(w["gia"], b) / gt(w["gia"], a) - 1) * 100, 1))
        for k, s in (("gl", w["gl"]), ("fed", w["fed"]), ("m2", w["m2"]), ("ndq", w["ndq"])):
            e[k] = r(np.log(gt(s, b) / gt(s, a)) / nam * 100, 2)                 # %/năm (log)
        for k, s in (("effr", w["effr"]), ("ls2", w["ls_2n"])):
            e[k] = r(gt(s, b) - gt(s, a), 2)                                     # điểm %
        e["dxy"] = r(np.log(gt(w["dxy"], b) / gt(w["dxy"], a)) / nam * 100, 2)
        e["halving"] = [h for h in HALVING if a <= pd.Timestamp(h) < b]
        rows.append(e)
    # hoán vị chính xác: 4 pha tăng và 4 pha giảm có đủ thanh khoản toàn cầu (bỏ pha giảm 2011 vì quá ngắn và trước mẫu vĩ mô)
    from itertools import combinations
    dung = [e for e in rows if e["gl"] is not None and e["tu"] >= "2011-11-01"]
    lab = np.array([e["loai"] == "tang" for e in dung])
    kiem = {}
    for k in ("gl", "fed", "m2", "effr", "ls2", "dxy", "ndq"):
        v = np.array([e[k] for e in dung], dtype=float)
        obs = v[lab].mean() - v[~lab].mean()
        n1 = lab.sum()
        ds = [v[list(c)].mean() - np.delete(v, list(c)).mean() for c in combinations(range(len(v)), n1)]
        ds = np.array(ds)
        kiem[k] = dict(tb_tang=r(v[lab].mean(), 2), tb_giam=r(v[~lab].mean(), 2), hieu=r(obs, 2),
                       p=r((np.abs(ds) >= abs(obs) - 1e-9).mean(), 4), so_hv=len(ds), p_min=r(2 / len(ds), 4))
    return dict(pha=rows, kiem=kiem, n_tang=int(lab.sum()), n_giam=int((~lab).sum()))


def tuong_quan_tre(X, y_cung, a, b, kmax=52, min_dich=104):
    """corr(y_t, x_{t−L}), L > 0: vĩ mô đi trước BTC L tuần."""
    out = {}
    for k in ("gl", "fed", "m2", "ls2", "effr", "dxy"):
        d = pd.concat([y_cung, X[k]], axis=1).loc[a:b].dropna()
        if len(d) < 300:
            continue
        y, x = d.iloc[:, 0].to_numpy(), d.iloc[:, 1].to_numpy()
        n = len(y)

        def ccf(xx):
            o = []
            for L in range(-kmax, kmax + 1):
                if L >= 0:
                    o.append(np.corrcoef(y[L:], xx[:n - L])[0, 1])
                else:
                    o.append(np.corrcoef(y[:n + L], xx[-L:])[0, 1])
            return np.array(o)
        c = ccf(x)
        dich = np.array([ccf(np.roll(x, s)) for s in range(min_dich, n - min_dich + 1, 2)])
        bien = np.quantile(np.abs(dich), 0.95, axis=0)                     # dải 95% theo từng độ trễ
        mx = np.abs(dich).max(axis=1)                                      # cực đại trên mọi độ trễ: hiệu chỉnh dò nhiều trễ
        i = int(np.argmax(np.abs(c)))
        out[k] = dict(tu=str(d.index[0].date()), den=str(d.index[-1].date()), n=n, ccf=r(c, 3), bien=r(bien, 3),
                      tre_max=i - kmax, c_max=r(c[i], 3), p_max=r((mx >= abs(c[i])).mean(), 4), c0=r(c[kmax], 3),
                      p0=r((np.abs(dich[:, kmax]) >= abs(c[kmax])).mean(), 4))
    return out


# ---------------- (E4) wavelet coherence ----------------
W0 = 6.0
FOURIER = 4 * np.pi / (W0 + np.sqrt(2 + W0 ** 2))          # chu kỳ = FOURIER × thang


def cwt(x, scales):
    n = len(x)
    npad = int(2 ** np.ceil(np.log2(n) + 1))
    xf = np.fft.fft(np.r_[x - x.mean(), np.zeros(npad - n)])
    om = 2 * np.pi * np.fft.fftfreq(npad)
    W = np.empty((len(scales), n), complex)
    for j, s in enumerate(scales):
        psi = np.sqrt(2 * np.pi * s) * np.pi ** -0.25 * np.exp(-((s * om - W0) ** 2) / 2) * (om > 0)
        W[j] = np.fft.ifft(xf * psi)[:n]
    return W


def lam_tron(W, scales, dj):
    n = W.shape[1]
    npad = int(2 ** np.ceil(np.log2(n) + 1))
    om = 2 * np.pi * np.fft.fftfreq(npad)
    T = np.empty(W.shape, complex)
    for j, s in enumerate(scales):
        f = np.fft.fft(np.r_[W[j], np.zeros(npad - n)])
        T[j] = np.fft.ifft(f * np.exp(-0.5 * (s * om) ** 2))[:n]
    k = max(1, int(round(0.6 / dj)))                   # hộp 0,6 theo thang (Torrence & Webster 1999)
    ker = np.ones(k) / k
    S = np.empty_like(T)
    for t in range(n):
        S[:, t] = np.convolve(T[:, t].real, ker, "same") + 1j * np.convolve(T[:, t].imag, ker, "same")
    return S


def coherence(x, y, scales, dj):
    Wx, Wy = cwt(x, scales), cwt(y, scales)
    s = scales[:, None]
    Sx = lam_tron(np.abs(Wx) ** 2 / s, scales, dj).real
    Sy = lam_tron(np.abs(Wy) ** 2 / s, scales, dj).real
    Sxy = lam_tron(Wx * np.conj(Wy) / s, scales, dj)
    return np.abs(Sxy) ** 2 / (Sx * Sy), np.angle(Sxy)


def ar1(x):
    x = x - x.mean()
    return np.corrcoef(x[:-1], x[1:])[0, 1]


def mo_phong_ar1(phi, n):
    e = RNG.standard_normal(n + 200)
    z = np.empty_like(e)
    z[0] = e[0]
    for i in range(1, len(e)):
        z[i] = phi * z[i - 1] + e[i]
    return z[200:]


def vung_sig(S, ph, chu_ky, ngay):
    """Tóm tắt các ô vượt ngưỡng trong dải 2–4 năm: thời gian, chu kỳ, độ lệch pha (tuần, quy theo chu kỳ của từng ô)."""
    if not S.any():
        return dict(sig_tu=None, sig_den=None, sig_ck=None, sig_dan_tuan=None)
    j, t = np.nonzero(S)
    lead = np.angle(np.mean(np.exp(1j * ph[S]))) / (2 * np.pi) * np.median(chu_ky[j])
    return dict(sig_tu=str(ngay[t.min()].date()), sig_den=str(ngay[t.max()].date()),
                sig_ck=[r(chu_ky[j].min() / 52, 1), r(chu_ky[j].max() / 52, 1)], sig_dan_tuan=r(lead, 1),
                sig_pha_do=r(np.degrees(np.angle(np.mean(np.exp(1j * ph[S])))), 0))


def phan_wavelet(w):
    gia = w["gia"].dropna()
    t0 = pd.Timestamp("2009-01-03")
    ngay = (gia.index - t0).days.to_numpy()
    lg = np.log10(gia.to_numpy())
    A = np.column_stack([np.ones(len(lg)), np.log10(ngay)])
    hs = np.linalg.lstsq(A, lg, rcond=None)[0]
    btc_dt = pd.Series(lg - A @ hs, index=gia.index)                  # độ lệch khỏi xu hướng luỹ thừa (log10)
    cap = {}
    gl = np.log(w["gl"])
    for ten, s in (("gl", gl), ("ls2", w["ls_2n"])):
        d = pd.concat([btc_dt, s], axis=1, sort=True).dropna()
        d = d["2011-01-01":]
        t = np.arange(len(d))
        y2 = d.iloc[:, 1].to_numpy()
        if ten == "gl":
            y2 = y2 - np.polyval(np.polyfit(t, y2, 1), t)              # bỏ xu hướng tuyến tính của log thanh khoản
        x1 = d.iloc[:, 0].to_numpy()
        x1, y2 = (x1 - x1.mean()) / x1.std(), (y2 - y2.mean()) / y2.std()
        n, dj = len(x1), 1 / 8
        chu_ky = 2 ** np.arange(np.log2(26), np.log2(0.9 * FOURIER / np.sqrt(2) * n / 2) + 1e-9, dj)    # tuần; trần = chu kỳ còn trong vùng tin cậy ở giữa mẫu
        scales = chu_ky / FOURIER
        R2, ph = coherence(x1, y2, scales, dj)
        coi = FOURIER / np.sqrt(2) * np.minimum(np.arange(n) + 1, n - np.arange(n))   # chu kỳ lớn nhất ngoài vùng biên
        trong = chu_ky[:, None] <= coi[None, :]
        p1, p2 = ar1(x1), ar1(y2)
        mc = np.empty((N_MC, len(scales), n))
        for i in range(N_MC):
            Rm, _ = coherence(mo_phong_ar1(p1, n), mo_phong_ar1(p2, n), scales, dj)
            mc[i] = np.where(trong, Rm, np.nan)
        # ngưỡng 95% cho từng thang: gộp mọi điểm thời gian (trong vùng tin cậy) của mọi mô phỏng AR(1)
        nguong = np.array([np.nanpercentile(mc[:, j, :], 95) for j in range(len(scales))])
        sig = R2 >= nguong[:, None]
        # tóm tắt dải 2–4 năm trong vùng tin cậy
        bang = (chu_ky >= 104) & (chu_ky <= 208)
        m = trong & bang[:, None]
        buoc = 4
        cap[ten] = dict(tu=str(d.index[0].date()), den=str(d.index[-1].date()), n=n, ar1=[r(p1, 3), r(p2, 3)],
                        chu_ky=r(chu_ky, 1), ngay=[str(x.date()) for x in d.index[::buoc]],
                        R2=[r(row[::buoc], 2) for row in R2], pha=[r(row[::buoc], 2) for row in ph],
                        sig=[[int(v) for v in row[::buoc]] for row in sig], coi=r(coi[::buoc], 1), nguong=r(nguong, 3),
                        dai_2_4=dict(R2_tb=r(R2[m].mean(), 3), ty_le_sig=r(sig[m].mean(), 3),
                                     dan_tuan_tb=r(np.angle(np.mean(np.exp(1j * ph[m]))) / (2 * np.pi) * 156, 1),  # dương: BTC đi trước (tính ở chu kỳ 3 năm),
                                     ty_le_sig_ngau_nhien=0.05, **vung_sig(sig & m, ph, chu_ky, d.index)),
                        cap_x="btc_lech_xu_huong", cap_y=ten)
    return dict(cap=cap, xu_huong=dict(a=r(hs[0], 4), b=r(hs[1], 4)), btc_dt=dict(ngay=[str(x.date()) for x in btc_dt.index[::4]], v=r(btc_dt.to_numpy()[::4], 3)))


# ---------------- (E5) Nasdaq từ 1971, dữ liệu tháng ----------------
def phan_nasdaq():
    mk = pd.read_csv(NGUON / "thi_truong.csv", parse_dates=["date"]).set_index("date")
    m = pd.DataFrame({"ndq": mk["^IXIC"].resample("ME").last(), "dxy": mk["DX-Y.NYB"].resample("ME").last()})
    for ten, f in (("ff", "lai_suat_fed_thang"), ("gs2", "ls_2n_thang"), ("m2", "m2"), ("fed", "fed_tong_tai_san")):
        s = csv1(VM / f"{f}.csv")
        m[ten] = s.resample("ME").last() if s is not None else np.nan
    cm = pd.read_csv(NGUON / "coinmetrics_btc.csv", parse_dates=["time"]).set_index("time")["PriceUSD"]
    m["btc"] = cm[cm > 0].resample("ME").last()
    L = lambda s: np.log(s) * 100
    X = pd.DataFrame({"effr": m["ff"].diff(12), "ls2": m["gs2"].diff(12), "m2": L(m["m2"]).diff(12),
                      "dxy": L(m["dxy"]).diff(12), "fed": L(m["fed"]).diff(12)})
    out = {}
    for tai_san, mau in (("ndq", {"dai": ("1971-01-01", "2026-12-31"), "btc_ky": ("2011-11-01", "2026-12-31")}),
                         ("btc", {"dai": ("2011-11-01", "2026-12-31")})):
        y_toi = L(m[tai_san]).shift(-12) - L(m[tai_san])
        y_cung = L(m[tai_san]).diff(12)
        out[tai_san] = {}
        for ten_mau, (a, b) in mau.items():
            out[tai_san][ten_mau] = {k: dict(toi=hoi_quy(y_toi[a:b], X[k][a:b], 12, 24), cung=hoi_quy(y_cung[a:b], X[k][a:b], 12, 24))
                                     for k in X}
    # số chu kỳ thắt / nới của Fed trong mẫu dài: số lần đổi chiều của lãi suất (theo thay đổi 12 tháng)
    ff = m["ff"].dropna()
    d12 = np.sign(ff.diff(12).dropna().rolling(6).mean().dropna())
    doi = int((d12.diff().abs() > 0).sum())
    # liên kết BTC – Nasdaq cùng 12 tháng
    yb, yn = L(m["btc"]).diff(12), L(m["ndq"]).diff(12)
    lk = hoi_quy(yb["2011-11-01":], yn["2011-11-01":], 12, 24)
    return dict(kq=out, so_lan_doi_chieu=doi, ndq_tu=str(m["ndq"].first_valid_index().date()), lien_ket=lk)


def main():
    w = nap_tuan()
    gia_ngay = pd.read_csv(NGUON / "coinmetrics_btc.csv", parse_dates=["time"]).set_index("time")["PriceUSD"].dropna()
    day, dinh = dinh_day(gia_ngay)
    X, y_cung, y_toi = bien(w)
    cuoi = str(w.index[-1].date())
    mau = {"ba_chu_ky": (str(day[0].date()), str(day[3].date())), "hai_chu_ky": (str(day[1].date()), str(day[3].date())),
           "toan_bo": (str(day[0].date()), cuoi)}
    kq = dict(meta=dict(den=cuoi, day=[str(d.date()) for d in day], dinh=[str(d.date()) for d in dinh], halving=HALVING,
                        mau=mau, ten_x=TEN_X, n_mc=N_MC),
              hoi_quy=phan_hoi_quy(X, y_cung, y_toi, mau),
              pha=phan_pha(w, day, dinh),
              tre=tuong_quan_tre(X, y_cung, mau["toan_bo"][0], cuoi),
              wavelet=phan_wavelet(w),
              nasdaq=phan_nasdaq())
    s = w[["gia", "gl", "fed", "m2"]]["2010-07-01":].iloc[::2]
    kq["chuoi"] = dict(ngay=[str(x.date()) for x in s.index], gia=r(s["gia"], 2), gl=r(s["gl"], 0),
                       gl_yoy=r(X["gl"].reindex(s.index), 2), fed_yoy=r(X["fed"].reindex(s.index), 2), m2_yoy=r(X["m2"].reindex(s.index), 2),
                       btc_yoy=r(y_cung.reindex(s.index), 1))
    (HERE / "ket_qua_gd3_nam.json").write_text(json.dumps(kq, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    import dung_trang
    dung_trang.main()
    for k, v in kq["hoi_quy"].items():
        for b, z in v.items():
            print(k, b, "tới:", z["toi"] and {q: z["toi"][q] for q in ("n", "beta", "t_nw", "p_nw", "p_dich", "rho")},
                  "| cùng:", z["cung"] and {q: z["cung"][q] for q in ("beta", "p_nw", "p_dich", "rho")})
    print("pha", json.dumps(kq["pha"]["kiem"], ensure_ascii=False))
    for e in kq["pha"]["pha"]:
        print(e)
    for k, v in kq["tre"].items():
        print("trễ", k, v["tu"], v["n"], "max", v["tre_max"], v["c_max"], v["p_max"], "L0", v["c0"], v["p0"])
    for k, v in kq["wavelet"]["cap"].items():
        print("wavelet", k, v["n"], v["ar1"], v["dai_2_4"], "ngưỡng", v["nguong"][::8])
    nd = kq["nasdaq"]
    print("nasdaq", nd["ndq_tu"], nd["so_lan_doi_chieu"], "liên kết", nd["lien_ket"])
    for ts, v in nd["kq"].items():
        for mm, z in v.items():
            for k, q in z.items():
                print(ts, mm, k, "tới", q["toi"] and (q["toi"]["n"], q["toi"]["beta"], q["toi"]["p_nw"], q["toi"]["p_dich"]),
                      "cùng", q["cung"] and (q["cung"]["beta"], q["cung"]["p_nw"], q["cung"]["p_dich"]))


if __name__ == "__main__":
    main()
