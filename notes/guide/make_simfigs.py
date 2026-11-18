r"""
make_simfigs.py —— 把本系列自己的粒子／流體模擬結果放進 pam_導讀.tex：PNG 圖與數字巨集 \PS…

（本檔的相對路徑以 C:\mypython\manim\projects\pulsating_am 為基準。）
在 notes\guide\ 裡執行（先跑這支，再跑 make_figs.py，再 xelatex）：
    python make_simfigs.py
讀的數據（只讀，不改）：
    codes\data\prod\*.npz      p03_sync、p03_plane、p06_plane／spiral／target／turb／band、hyst_rho1.30／0.80、p08_hydro
    codes\data\p05\scan.txt、scan_cls.txt、rho<ρ0>_eps<ε>.npz      72 點相圖掃描
    codes\data\why\why.json、T1a.npz、T4_Dth*.npz                 「為什麼和論文不同」的小測試
做三件事：
  1. 從數據重算講義要用的每一個數字，盡量用第二種方法核對（⟨ν⟩ 對 √(1−K²)、缺陷正負各數一次、兩種粗粒化格寬、
     流體缺陷數由場重算、平均流對粒子轉速、分類點數與 notes\plan.md §10 的表），不合就 assert 失敗；
  2. 畫 PNG 到 notes\guide\simfigs\（繪圖區用動畫的深色背景 #12151C，和 figs.tex 的 pgfplots 圖同一套顏色；
     存檔後量化成 256 色調色盤 PNG，每張 ≤ 400 KB）；
  3. 寫 simfigs.tex：數字巨集 \PS<名字>（只用字母；和 figs.tex 的 \PN… 不衝突）。make_figs.py 會檢查講義用到的 \PS 巨集都存在。
參數全是本系列自訂（codes\utils\pam.py 的 Params、Hydro 預設值）。matplotlib 中文用 Microsoft YaHei（正黑體缺負號）。
全部約 1–2 分鐘（大部分花在讀 npz 與畫 16000 顆粒子）。
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CODES = ROOT / "codes"
DATA = CODES / "data"
FIG = HERE / "simfigs"
OUT = HERE / "simfigs.tex"
sys.path.insert(0, str(CODES))
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.gridspec import GridSpec  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.signal import find_peaks  # noqa: E402

from utils import pam as P  # noqa: E402
from utils import pam_draw as PD  # noqa: E402
from utils import pam_raster as PR  # noqa: E402

TAU = 2 * np.pi
DPI = 170
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Microsoft YaHei"], "axes.unicode_minus": True,
    "mathtext.fontset": "dejavusans", "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 6.5,
    "axes.facecolor": PD.BG, "axes.edgecolor": PD.NOISE, "xtick.color": "#333333", "ytick.color": "#333333",
    "axes.grid": True, "grid.color": "#2A303B", "grid.linewidth": 0.5,
    "legend.facecolor": PD.BG, "legend.edgecolor": PD.NOISE, "legend.labelcolor": PD.HYDRO, "legend.framealpha": 1.0,
    "savefig.facecolor": "white",
})

S = {}           # 巨集名 → 字串
NCHK = [0]
FIGS = {}        # 檔名 → KB
BAD = []         # 和預期（plan.md §10、場景）不合的巨集


def put(name, x, d, expect=None):
    r"""登記巨集 \PS<name>（取 d 位小數；d = 0 時取整數）；有 expect 就 assert 等於它（字串）。"""
    s = f"{float(x):.{d}f}" if d > 0 else f"{int(round(float(x)))}"
    if expect is not None and s != expect:
        BAD.append((name, s, expect))
    assert re.fullmatch(r"[A-Za-z]+", name) and name not in S, name
    S[name] = s
    NCHK[0] += 1
    return s


def ok(cond, msg):
    assert cond, msg
    NCHK[0] += 1


def near(a, b, tol, msg=""):
    ok(abs(float(a) - float(b)) <= tol, f"{msg} {a} vs {b}")


def frame_at(d, period):
    return int(np.argmin(abs(d["t_frame"] / TAU - period)))


def snap(name, frame, size=360, crop=None, defects=False):
    d = PD._npz(name)
    L = float(d["L"])
    x, y, th = (d[k][frame].astype(float) for k in ("x", "y", "theta"))
    img = PR.particles(x, y, th, L, P.sigma(th, P.Params()), size=size, ss=2, crop=crop)
    if defects:
        img = PD._defect_marks(img, x, y, th, L, size, crop)
    return np.asarray(img.convert("RGB"))


def show(ax, img, title=None):
    ax.imshow(img, interpolation="lanczos")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_color(PD.NOISE)
    if title:
        ax.set_title(title, pad=3)


def save(fig, name):
    path = FIG / name
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    im = Image.open(path).convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    im.save(path, optimize=True)
    kb = path.stat().st_size / 1024
    assert kb <= 400, (name, kb)
    FIGS[name] = kb


def wheel(ax):
    ax.imshow(np.asarray(PR.color_wheel(160)))
    ax.axis("off")
    ax.set_title("相位色環", pad=2, fontsize=7)


# =============================================================================
# 參數（本系列自訂）
# =============================================================================
def sec_params():
    p, h = P.Params(), P.Hydro()
    put("sigZero", p.sigma0, 2, "0.45")
    put("lam", p.lam, 2, "0.05")
    put("mu", p.mu, 1, "0.1")
    put("muth", p.mu_th, 1, "0.7")
    put("Dpos", p.D, 2, "0.05")
    put("Dth", p.D_th, 1, "0.1")
    put("omega", p.omega, 0, "1")
    put("Uzero", p.U0, 0, "1")
    ok(P.params(1.6).dt == 2e-3 and P.params(1.7).dt == 1e-3, "dt 規則")
    put("hDth", h.D_th, 0, "1")
    put("hOmega", h.omega, 0, "2")
    put("hLam", h.lam, 2, "0.05")
    put("hD", h.D, 0, "10")
    put("hCzero", h.c0, 4, "0.0025")
    put("hN", h.n, 0, "20")
    put("hNoise", h.noise, 1, "0.3")


# =============================================================================
# P01／P03：同步態與平面波（同一個 ρ0、ε）
# =============================================================================
def stats(name):
    """和 codes\\scenes\\p03_quadrature.py 同一套量法：後半段；基頻擬合 φ、ν；振幅 = √2 × 標準差。"""
    d = PD._npz(name)
    t, phi, nu = (d[k].astype(float) for k in ("t", "phi", "nu"))
    m = t > t[-1] / 2
    ts, ph, nv = t[m], phi[m], nu[m]
    F = np.fft.rfft((ph - ph.mean()) * np.hanning(len(ph)))
    w0 = TAU * (np.argmax(np.abs(F[1:])) + 1) / (ts[-1] - ts[0] + 0.05)
    best = None
    for w in np.linspace(0.9 * w0, 1.1 * w0, 801):
        A = np.c_[np.cos(w * ts), np.sin(w * ts), np.ones_like(ts)]
        c, res, *_ = np.linalg.lstsq(A, ph, rcond=None)
        r = float(((A @ c - ph) ** 2).sum())
        if best is None or r < best[0]:
            best = (r, w, c)
    _, w, c = best
    A = np.c_[np.cos(w * ts), np.sin(w * ts), np.ones_like(ts)]
    cv = np.linalg.lstsq(A, nv, rcond=None)[0]
    pf, pv = math.atan2(c[1], c[0]), math.atan2(cv[1], cv[0])
    lag = ((pf - pv - math.pi) % TAU) / TAU
    lo, hi = np.percentile(ph, [1, 99])
    nlo, nhi = np.percentile(nv, [1, 99])
    return dict(d=d, t=t, phi=phi, nu=nu, w=w, pf=pf, pv=pv, lag=lag, Kfun=float(np.hypot(cv[0], cv[1])),
                r=float(d["r"][m].mean()), nu_bar=float(nv.mean()), phi_bar=float(ph.mean()),
                amp_phi=float(np.sqrt(2) * ph.std() / ph.mean()), amp_nu=float(np.sqrt(2) * nv.std()),
                pct_phi=float((hi - lo) / 2 / ph.mean()), pct_nu=float((nhi - nlo) / 2), K=float((nhi - nlo) / 2),
                rho=float(d["rho0"]), N=int(d["N"]), eps=int(d["eps"]), L=float(d["L"]))


def sec_p03():
    s, p = stats("p03_sync"), stats("p03_plane")
    ok(s["rho"] == p["rho"] == 1.4 and s["eps"] == p["eps"] == 10 and s["N"] == p["N"] == 4000, "p03 設定")
    put("Nbox", s["N"], 0, "4000")
    put("syncR", s["r"], 3, "0.989")
    put("syncNu", s["nu_bar"], 3, "0.919")
    put("planeR", p["r"], 2, "0.13")
    put("planeNu", p["nu_bar"], 3, "0.931")
    put("lag", s["lag"], 3, "0.229")
    put("lagDeg", 360 * s["lag"], 0, "82")
    put("lagPlane", p["lag"], 2)
    put("ampPhiSync", 100 * s["amp_phi"], 1, "9.6")
    put("ampPhiPlane", 100 * p["amp_phi"], 2, "0.14")
    put("pctPhiSync", 100 * s["pct_phi"], 1)
    put("pctPhiPlane", 100 * p["pct_phi"], 1)
    put("ampNuSync", s["amp_nu"], 2, "0.33")
    put("ampNuPlane", p["amp_nu"], 3, "0.009")
    put("phiBarSync", s["phi_bar"], 3)
    put("phiMaxSync", s["phi"].max(), 3, "0.890")
    # 和完全同步的公式比：φ 振幅 ≈ 2λ/(1+λ²/2)（make_figs.py 的 \PNphiRelMin、\PNphiRelMax）
    lam = P.Params().lam
    near(s["amp_phi"], 2 * lam / (1 + lam ** 2 / 2), 0.006, "φ 振幅對 2λ")
    # 平均堆積分率：ρ0 π ⟨σ²⟩（相位在時間上近乎均勻）
    sig0 = P.Params().sigma0
    near(s["phi_bar"], s["rho"] * np.pi * sig0 ** 2 * (1 + lam ** 2 / 2) / (1 + lam) ** 2, 0.003, "⟨φ⟩ 對公式")
    near(p["phi_bar"], s["phi_bar"], 0.002, "兩態 ⟨φ⟩ 相同")
    # 單顆搓衣板：ν 的基頻振幅 K → ⟨ν⟩ ≈ √(1−K²)、週期 2π/√(1−K²)
    put("Kfit", s["K"], 2, "0.35")
    put("adler", math.sqrt(1 - s["K"] ** 2), 3, "0.936")
    T = TAU / s["w"]
    put("period", T, 2, "6.79")
    put("periodNu", TAU / s["nu_bar"], 2, "6.84")
    near(T, TAU / s["nu_bar"], 0.06, "擬合週期 = 2π/⟨ν⟩")
    near(s["nu_bar"], math.sqrt(1 - s["K"] ** 2), 0.025, "⟨ν⟩ 對 √(1−K²)")
    # 單顆搓衣板的 ν 最低 → φ 最高（θ 由 0 到 π/2 的時間 / 週期），K 用量到的值
    K = s["K"]
    tq = 2 / math.sqrt(1 - K ** 2) * math.atan(math.sqrt((1 + K) / (1 - K)) * math.tan(math.pi / 4))
    from scipy import integrate
    tq2 = integrate.quad(lambda th: 1 / (1 - K * math.cos(th)), 0, math.pi / 2)[0]
    near(tq, tq2, 1e-9, "四分之一拍的積分")
    put("lagWash", tq / (TAU / math.sqrt(1 - K ** 2)), 3)
    w = PD.why()["T3"]
    near(w["nu_base"], s["nu_bar"], 1e-3, "why.json T3 對 p03_sync")
    near(w["K_base"], s["K"], 2e-3, "why.json K")

    # ---- 圖：左兩張快照（同步、平面波），右兩條曲線
    fig = plt.figure(figsize=(6.5, 3.55))
    gs = GridSpec(2, 2, figure=fig, left=0.01, right=0.37, top=0.92, bottom=0.04, wspace=0.08, hspace=0.2)
    gr = GridSpec(2, 1, figure=fig, left=0.46, right=0.985, top=0.92, bottom=0.12, hspace=0.12)
    show(fig.add_subplot(gs[0, 0]), snap("p03_sync", -1, 300), "同步轉動")
    show(fig.add_subplot(gs[1, 0]), snap("p03_plane", -1, 300), "平面波（兩個波長）")
    show(fig.add_subplot(gs[0, 1]), snap("p03_sync", -1, 300, crop=(10.0, 10.0, 8.0)), "同步：放大")
    wheel(fig.add_subplot(gs[1, 1]))
    a1, a2 = fig.add_subplot(gr[0]), fig.add_subplot(gr[1])
    t0 = s["t"][-1] - 4 * T
    for st, col, lab in ((s, PD.HYDRO, "同步"), (p, PD.WAVE, "平面波")):
        m = st["t"] >= t0
        tt = st["t"][m] / TAU
        a1.plot(tt, st["phi"][m] / st["phi_bar"], color=col, lw=0.9, label=lab)
    for st, col, lab in ((s, PD.DRIVE, "同步"), (p, PD.WAVE, "平面波")):
        m = st["t"] >= t0
        a2.plot(st["t"][m] / TAU, st["nu"][m], color=col, lw=0.9, label=lab)
    # 擬合的基頻：ν 最低與其後 φ 最高
    w_ = s["w"]
    tn = ((s["pv"] + math.pi) / w_) % T
    tn += T * math.ceil((t0 - tn) / T)
    tp = tn + s["lag"] * T
    for ax in (a1, a2):
        for tv, c in ((tn, PD.DRIVE), (tp, PD.HYDRO)):
            ax.axvline(tv / TAU, color=c, ls=":", lw=0.9)
    a2.annotate("", xy=(tp / TAU, 1.3), xytext=(tn / TAU, 1.3),
                arrowprops=dict(arrowstyle="<->", color=PD.GOOD, lw=0.9))
    a2.text(tn / TAU - 0.03, 1.3, f"{s['lag']:.3f} 圈", color=PD.GOOD, ha="right", va="center", fontsize=7)
    a1.set_ylabel(r"$\varphi/\langle\varphi\rangle$")
    a2.set_ylabel(r"$\nu$")
    a2.set_xlabel(r"$t\ /\ (2\pi/\omega)$")
    a1.set_ylim(0.87, 1.17)
    a2.set_ylim(0.55, 1.62)
    a1.legend(loc="upper right", ncol=2)
    a2.legend(loc="upper right", ncol=2)
    for ax in (a1, a2):
        ax.set_xlim(t0 / TAU, s["t"][-1] / TAU)
    a1.tick_params(labelbottom=False)
    save(fig, "p03_sync_plane.png")
    return s, p


# =============================================================================
# P04：卡住背景裡的波帶（p06_band）
# =============================================================================
def rot_frac(d, a, b):
    """第 a 圈到第 b 圈之間，每顆粒子平均轉速（以 ω 為單位）> 0.5 的比例，以及平均轉速。"""
    tf = d["t_frame"] / TAU
    i, j = int(np.argmin(abs(tf - a))), int(np.argmin(abs(tf - b)))
    v = (d["theta"][j].astype(float) - d["theta"][i]) / (TAU * (tf[j] - tf[i]))
    return float((v > 0.5).mean()), float(v.mean()), tf[i], tf[j]


def sec_p04():
    d = PD._npz("p06_band")
    ok(float(d["rho0"]) == 1.8 and int(d["N"]) == 16000 and str(d["init"]) == "random", "p06_band 設定")
    L = float(d["L"])
    fc, vc, *_ = rot_frac(d, 49.0, 50.0)
    fb, vb, *_ = rot_frac(d, 51.0, 52.0)
    put("fracCalm", 100 * fc, 0, "10")
    put("fracBand", 100 * fb, 0, "28")
    # 平均轉速 = 同一段時間的 ⟨ν⟩（第二種算法）
    t = d["t"] / TAU
    for (a, b), v in (((49.0, 50.0), vc), ((51.0, 52.0), vb)):
        m = (t >= a) & (t <= b)
        near(v, d["nu"][m].mean(), 0.02, "粒子平均轉速對 ν")
    # 整段的曲線：每一幀往後一圈
    tf = d["t_frame"] / TAU
    tt, ff = [], []
    for k in range(len(tf)):
        j = int(np.argmin(abs(tf - (tf[k] + 1))))
        if abs(tf[j] - tf[k] - 1) < 0.13:
            v = (d["theta"][j].astype(float) - d["theta"][k]) / (TAU * (tf[j] - tf[k]))
            tt.append(tf[k] + 0.5 * (tf[j] - tf[k]))
            ff.append((v > 0.5).mean())
    tt, ff = np.array(tt), np.array(ff)
    late = tt > 5
    put("fracMin", 100 * ff[late].min(), 0)
    put("fracMax", 100 * ff[late].max(), 0)
    # 波帶的重複：r(t) 的低谷間隔
    r = d["r"].astype(float)
    m = t > 3
    pk, _ = find_peaks(-r[m], prominence=0.1, distance=int(2 / (0.05 / TAU)))
    gaps = np.diff(t[m][pk])
    put("bandGap", gaps.mean(), 1, "6.5")
    ok(gaps.std() < 0.5, f"波帶間隔穩定 {gaps}")
    put("bandR", d["r"][len(r) // 2:].mean(), 2, "0.83")
    put("bandNu", d["nu"][len(r) // 2:].mean(), 2, "0.16")
    kc, kb = frame_at(d, 49.5), frame_at(d, 51.5)
    qb = P.particle_defects(d["x"][kb], d["y"][kb], d["theta"][kb], L)
    ok(qb == (1, 1), f"波帶兩端各一個缺陷 {qb}")
    # 60 圈都是同一對：每一幀都是 (1,1)
    allq = [P.particle_defects(d["x"][k], d["y"][k], d["theta"][k], L) for k in range(0, len(tf), 4)]
    ok(all(q == (1, 1) for q in allq[2:]), "第 2 圈以後每一幀都是同一對缺陷（每 4 幀抽查）")

    fig = plt.figure(figsize=(6.5, 2.45))
    gs = GridSpec(1, 3, figure=fig, width_ratios=[1, 1, 2.2], left=0.01, right=0.985, top=0.9, bottom=0.17, wspace=0.1)
    show(fig.add_subplot(gs[0]), snap("p06_band", kc, 360), f"第 {tf[kc]:.1f} 圈：平靜")
    show(fig.add_subplot(gs[1]), snap("p06_band", kb, 360, defects=True), f"第 {tf[kb]:.1f} 圈：波帶經過")
    ax = fig.add_subplot(gs[2])
    ax.plot(t, r, color=PD.SYNC, lw=0.8, label=r"$r$")
    ax.plot(t, d["nu"], color=PD.DRIVE, lw=0.8, label=r"$\nu$")
    ax.plot(tt, ff, color=PD.HYDRO, lw=0.9, label="在轉的比例")
    for tv in (tf[kc], tf[kb]):
        ax.axvline(tv, color=PD.GOOD, ls=":", lw=0.9)
    ax.set_xlim(0, 60)
    ax.set_ylim(0, 1.25)
    ax.set_xlabel(r"$t\ /\ (2\pi/\omega)$")
    ax.legend(loc="upper center", ncol=3)
    save(fig, "p04_band.png")


# =============================================================================
# P05：72 點相圖、ε = 10 的一條路、遲滯
# =============================================================================
def load_scan():
    cls = {}
    for line in (DATA / "p05" / "scan_cls.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        s = line.split()
        cls[(float(s[0]), float(s[1]))] = dict(r=float(s[2]), nu=float(s[3]), cls=s[4], pairs=int(s[5]))
    raw = {}
    for line in (DATA / "p05" / "scan.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        s = line.split()
        raw[(float(s[0]), float(s[1]))] = dict(r=float(s[2]), nu=float(s[4]), var=float(s[5]))
    return cls, raw


def hyst(name):
    z = PD._npz(name)
    up = np.array([r[len(r) // 3:].mean() for r in z["up_r"]])
    dn = np.array([r[len(r) // 3:].mean() for r in z["down_r"]])
    return z["eps"], up, dn


def sec_p05():
    cls, raw = load_scan()
    ok(len(cls) == 72 and set(cls) == set(raw), "72 點")
    rhos = sorted({k[0] for k in cls})
    epss = sorted({k[1] for k in cls})
    ok(len(rhos) == 9 and len(epss) == 8, "格點 9 × 8")
    for k in cls:   # 兩個檔的 ⟨r⟩、⟨ν⟩ 一致
        near(cls[k]["r"], raw[k]["r"], 1e-3, f"r {k}")
        near(cls[k]["nu"], raw[k]["nu"], 1e-3, f"nu {k}")
    cnt = {c: sum(1 for v in cls.values() if v["cls"] == c) for c in "CAWK"}
    for c, e in zip("CAWK", ("22", "13", "20", "17")):
        put("n" + c, cnt[c], 0, e)
    # ε = 10 的一條路
    path = {r: cls[(r, 10.0)] for r in rhos}
    ok("".join(path[r]["cls"] for r in rhos) == "KKCCCCWWA", "ε=10 的分類順序")
    put("pathRLow", path[0.8]["r"], 2, "0.48")
    put("pathRk", path[1.0]["r"], 2, "0.75")
    put("pathNuSix", path[1.6]["nu"], 2, "0.77")
    put("pathRSeven", path[1.7]["r"], 2, "0.77")
    put("pathNuSeven", path[1.7]["nu"], 2, "0.31")
    put("pathREight", path[1.8]["r"], 2, "0.72")
    put("pathNuEight", path[1.8]["nu"], 2, "0.26")
    # Var(ν)：同步轉動區的最大值
    cmax = max((v["var"], k) for k, v in raw.items() if cls[k]["cls"] == "C")
    put("varNuMax", cmax[0], 2, "0.16")
    put("varNuMaxRho", cmax[1][0], 1, "1.6")
    put("varNuMaxEps", cmax[1][1], 0)
    wv = [raw[k]["var"] for k in raw if cls[k]["cls"] == "W"]
    put("varNuWaveMax", max(wv), 2)
    ok(max(wv) < cmax[0], "波區的 Var(ν) 比同步區最大值小")
    put("pairsEpsOne", cls[(1.7, 1.0)]["pairs"], 0, "7")
    # 低密度：ε_b1 很高（ρ0 = 1.0 要 ε ≥ 14、1.2 要 ≥ 5 才是 C）
    first_c = {r: min((e for e in epss if cls[(r, e)]["cls"] == "C"), default=None) for r in rhos}
    ok(first_c[1.0] == 14.0 and first_c[1.2] == 5.0 and first_c[0.8] is None, f"ε_b1 {first_c}")
    # 遲滯
    e13, u13, d13 = hyst("hyst_rho1.30")
    e08, u08, d08 = hyst("hyst_rho0.80")
    ok(list(e13) == list(range(16)), "ε 0..15")
    put("hUpOne", u13[1], 2, "0.45")
    put("hUpTwo", u13[2], 2, "0.77")
    put("hDnOne", d13[1], 2, "0.89")
    put("hDnTwo", d13[2], 2, "0.94")
    put("hLowUpMax", u08[-1], 2, "0.68")
    put("hLowDn", d08[3:].mean(), 2)
    put("hEpsMax", e13[-1], 0, "15")

    # ---- 圖 1：相圖＋遲滯
    fig = plt.figure(figsize=(6.5, 3.1))
    gs = GridSpec(1, 2, figure=fig, width_ratios=[1.25, 1], left=0.075, right=0.985, top=0.91, bottom=0.25, wspace=0.22)
    ax = fig.add_subplot(gs[0])
    ax.grid(False)
    name = {"C": "同步轉動 C", "A": "卡住 A", "W": "圖樣／波 W", "K": "沒對齊 K"}
    for c in "CWAK":
        pts = [(rhos.index(k[0]), epss.index(k[1])) for k, v in cls.items() if v["cls"] == c]
        ax.scatter(*zip(*pts), marker="s", s=150, color=PD.REGION[c], label=name[c], edgecolors="none")
    for k, v in cls.items():
        ax.text(rhos.index(k[0]), epss.index(k[1]), v["cls"], ha="center", va="center", fontsize=6, color=PD.BG)
    ax.plot([-0.5, 8.5], [epss.index(10.0)] * 2, color=PD.HYDRO, lw=0.6, ls="--", zorder=0)
    ax.set_xticks(range(9), [f"{r:g}" for r in rhos])
    ax.set_yticks(range(8), [f"{e:g}" for e in epss])
    ax.set_xlim(-0.6, 8.6)
    ax.set_ylim(-0.6, 7.6)
    ax.set_xlabel(r"$\rho_0$")
    ax.set_ylabel(r"$\varepsilon$（等距排列）")
    ax.set_title(f"72 點掃描（N = 4000、40 圈）", pad=3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=4, fontsize=6, handletextpad=0.2,
              columnspacing=0.8, markerscale=0.6)
    ax2 = fig.add_subplot(gs[1])
    ax2.plot(e13, u13, "-o", color=PD.SYNC, ms=2.5, lw=1, label=r"$\rho_0=1.3$ 上行")
    ax2.plot(e13, d13, "--s", color=PD.SYNC, ms=2.5, lw=1, mfc="none", label=r"$\rho_0=1.3$ 下行")
    ax2.plot(e08, u08, "-o", color=PD.DRIVE, ms=2.5, lw=1, label=r"$\rho_0=0.8$ 上行")
    ax2.plot(e08, d08, "--s", color=PD.DRIVE, ms=2.5, lw=1, mfc="none", label=r"$\rho_0=0.8$ 下行")
    ax2.set_xlabel(r"$\varepsilon$")
    ax2.set_ylabel(r"$\langle r\rangle$")
    ax2.set_ylim(0, 1.05)
    ax2.set_title("遲滯：ε 一格一格調（每格 15 圈）", pad=3)
    ax2.legend(loc="lower right")
    save(fig, "p05_map.png")

    # ---- 圖 2：ε = 10 的一條路
    fig, axs = plt.subplots(2, 5, figsize=(6.5, 3.35))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.9, bottom=0.01, wspace=0.05, hspace=0.32)
    for ax, r in zip(axs.flat, rhos):
        nm = f"rho{r:.2f}_eps10"
        v = path[r]
        show(ax, snap(nm, -1, 260), rf"$\rho_0={r:g}$　{v['cls']}" + "\n" + rf"$r={v['r']:.2f}$　$\nu={v['nu']:.2f}$")
        ax.title.set_fontsize(6.5)
    wheel(axs.flat[-1])
    save(fig, "p05_strip.png")
    return cls


# =============================================================================
# P06：四種波、紊流的缺陷對數
# =============================================================================
def pair_series(name, cell=2.0):
    d = PD._npz(name)
    L = float(d["L"])
    q = np.array([P.particle_defects(d["x"][k], d["y"][k], d["theta"][k], L, cell) for k in range(len(d["t_frame"]))])
    return d["t_frame"] / TAU, q


def sec_p06():
    info = {}
    for nm in ("p06_plane", "p06_spiral", "p06_target", "p06_turb"):
        d = PD._npz(nm)
        h = len(d["nu"]) // 2
        info[nm] = dict(rho=float(d["rho0"]), N=int(d["N"]), mu=float(d["mu_th"]), init=str(d["init"]),
                        nu=float(d["nu"][h:].mean()), r=float(d["r"][h:].mean()),
                        q=P.particle_defects(d["x"][-1], d["y"][-1], d["theta"][-1], float(d["L"])))
    I = info
    ok(I["p06_plane"]["q"] == (0, 0) and I["p06_plane"]["init"] == "planar", "平面波沒有缺陷")
    put("planeNuSeven", I["p06_plane"]["nu"], 3, "0.665")
    S7 = PD._npz("rho1.70_eps10")
    put("uniNuSeven", S7["nu"][len(S7["nu"]) // 2:].mean(), 2, "0.31")
    put("spiralNu", I["p06_spiral"]["nu"], 2)
    put("targetNu", I["p06_target"]["nu"], 2, "0.48")
    put("turbNu", I["p06_turb"]["nu"], 2)
    put("targetMu", I["p06_target"]["mu"], 0, "1")
    ok(I["p06_spiral"]["N"] == I["p06_turb"]["N"] == 16000 and I["p06_target"]["N"] == 4000, "N")
    # 螺旋：每一幀都正好一對；+1 缺陷離起點多遠（週期距離）
    ts, qs = pair_series("p06_spiral")
    ok(np.all(qs == 1), "螺旋每一幀一對")
    d = PD._npz("p06_spiral")
    L = float(d["L"])
    pos = []
    for k in range(len(ts)):
        q = P.defects(P.particle_field(d["x"][k], d["y"][k], d["theta"][k], L))
        ng = q.shape[0]
        (iy, ix), = np.argwhere(q > 0)
        pos.append(((ix + 1) * L / ng, (iy + 1) * L / ng))
    pos = np.array(pos)
    dd = pos - pos[0]
    dd -= L * np.round(dd / L)
    put("spiralDrift", np.hypot(*dd.T).max(), 0)
    put("boxL", L, 0, "100")
    # 同心圓：r(t) 的低谷間隔（圓環爆發）
    d = PD._npz("p06_target")
    t, r = d["t"] / TAU, d["r"].astype(float)
    m = t > PD.clip_info("p06_target")["dense"][0]          # 最後 14 圈（場景播的那一段）
    pk, _ = find_peaks(-r[m], prominence=0.3, distance=int(1 / (0.05 / TAU)))
    gaps = np.diff(t[m][pk])
    put("ringGap", gaps.mean(), 2)
    ok(gaps.std() < 0.1, f"圓環間隔穩定 {gaps}")
    ok(any(abs(x - 32.5) < 0.2 for x in t[m][pk]), "第 32.5 圈有一次爆發")
    put("targetNuCalm", np.percentile(d["nu"][len(t) // 2:], 10), 1, "0.1")
    # 紊流：正負缺陷各數一次（週期盒子裡總荷為 0）、換格寬再數一次
    tt, qt = pair_series("p06_turb")
    ok(np.all(qt[:, 0] == qt[:, 1]), "紊流 +1 與 −1 個數相同")
    pairs = qt[:, 0]
    put("turbStart", pairs[0], 0, "385")
    put("turbEnd", pairs[-1], 0, "5")
    put("turbMaxEarly", pairs[(tt > 5) & (tt < 10)].max(), 0, "9")
    ok(pairs[tt > 25.1].max() == 5 and np.all(np.diff(pairs[tt > 5]) <= 0), "5 圈後只減不增")
    put("turbBirths", int((np.diff(pairs[tt > 5]) > 0).sum()), 0, "0")
    d = PD._npz("p06_turb")
    q25 = P.particle_defects(d["x"][-1], d["y"][-1], d["theta"][-1], float(d["L"]), 2.5)
    put("cellAlt", 2.5, 1, "2.5")
    ok(q25 == (5, 5), f"格寬 2.5 也是 5 對 {q25}")

    # ---- 圖：四種波＋對數
    fig = plt.figure(figsize=(6.5, 3.3))
    gs = GridSpec(2, 4, figure=fig, height_ratios=[1, 0.62], left=0.075, right=0.985, top=0.94, bottom=0.12,
                  wspace=0.06, hspace=0.12)
    dp, dsp, dtg = PD._npz("p06_plane"), PD._npz("p06_spiral"), PD._npz("p06_target")
    show(fig.add_subplot(gs[0, 0]), snap("p06_plane", -1, 330), rf"平面波 $\rho_0=1.7$")
    show(fig.add_subplot(gs[0, 1]), snap("p06_spiral", 360, 330, defects=True), rf"一對螺旋 $\rho_0=1.6$")
    kt = frame_at(dtg, 32.5)
    show(fig.add_subplot(gs[0, 2]), snap("p06_target", kt, 330), rf"同心圓 第 {dtg['t_frame'][kt] / TAU:.1f} 圈")
    show(fig.add_subplot(gs[0, 3]), snap("p06_turb", -1, 330, defects=True), rf"缺陷紊流 $\rho_0=1.7$")
    ax = fig.add_subplot(gs[1, :])
    ax.semilogy(tt, pairs, color=PD.WAVE, lw=1, label="缺陷紊流（16000 顆）")
    ax.semilogy(ts, qs[:, 0], color=PD.SYNC, lw=1, label="一對螺旋（16000 顆）")
    ax.set_xlim(0, 60)
    ax.set_ylim(0.7, 600)
    ax.set_xlabel(r"$t\ /\ (2\pi/\omega)$")
    ax.set_ylabel("缺陷對數")
    ax.legend(loc="upper right")
    save(fig, "p06_waves.png")


# =============================================================================
# P08：流體（式 (7)）加噪音
# =============================================================================
def sec_p08():
    z = PD._npz("p08_hydro")
    h = P.Hydro()
    ok(float(z["rho0"]) == 1.38 and float(z["eb"]) == 8.0 and float(z["D"]) == h.D and float(z["noise"]) == h.noise
       and float(z["c0"]) == h.c0 and float(z["n"]) == h.n and float(z["omega"]) == h.omega, "p08 設定")
    put("hRho", z["rho0"], 2, "1.38")
    put("hEb", z["eb"], 0, "8")
    put("hC", h.c(1.38), 3)
    ok(P.hydro_state(8.0, 1.38, h)[0] == "CCW" and P.hydro_state(8.0, 1.45, h)[0] == "A", "流體點在 CCW、緊鄰 A")
    t, nd, A = z["t"], z["ndef"], z["A"]
    # 由場重算缺陷數
    re_nd = np.array([int(np.abs(P.defects(a)).sum()) for a in A])
    ok(np.array_equal(re_nd, nd), "ndef 由場重算一致")
    pl = np.array([int((P.defects(a) > 0).sum()) for a in A[::40]])
    ok(np.array_equal(2 * pl, nd[::40]), "正負缺陷各半")
    put("hdStart", nd[0], 0, "5592")
    put("hdTen", nd[np.argmin(abs(t - 10))], 0, "4")
    t2 = float(t[np.argmax(nd <= 2)])
    put("hdTwoAt", t2, 2, "18.25")
    ok(np.all(nd[t >= t2] == 2), "之後一直 2 個")
    put("hTend", t[-1], 0, "300")
    ok(np.all(np.diff(nd[t >= 2]) <= 0), "t ≥ 2 只減不增")
    put("hBirths", int((np.diff(nd[t >= 2]) > 0).sum()), 0, "0")
    put("hAmax", np.abs(A[-1]).max(), 2)
    # 均勻解的 |A|：R² = α/g_r（make_figs.py 的式子），和最後一幀的中位數比
    Dt, w, eb, rho = h.D_th, h.omega, 8.0, 1.38
    R = math.sqrt((eb * rho / 2 - Dt) / (2 * Dt * eb ** 2 / (4 * (4 * Dt ** 2 + w ** 2))))
    put("hRuni", R, 2)
    put("hAmed", np.median(np.abs(A[-1])), 2)
    near(np.median(np.abs(A[-1])), R, 0.05, "缺陷外的 |A| 接近均勻解")
    # 圖
    times = (0.0, 2.0, 10.0, 300.0)
    amax = float(np.abs(A[-1]).max())
    fig = plt.figure(figsize=(6.5, 4.6))
    gs = GridSpec(3, 4, figure=fig, height_ratios=[1, 1, 0.8], left=0.075, right=0.985, top=0.95, bottom=0.08,
                  wspace=0.06, hspace=0.25)
    for j, tv in enumerate(times):
        k = int(np.argmin(abs(t - tv)))
        a = A[k]
        ax = fig.add_subplot(gs[0, j])
        show(ax, PR.phase_rgb(np.angle(a))[::-1], rf"$t={t[k]:g}$：相位，{nd[k]} 個缺陷")
        ax.title.set_fontsize(6.8)
        if nd[k] <= 20:
            q = P.defects(a)
            n = a.shape[0]
            for (iy, ix), sgn in np.ndenumerate(q):
                if sgn:
                    ax.scatter([ix + 0.5], [n - 1 - (iy + 0.5)], s=40, facecolors="none",
                               edgecolors="white" if sgn > 0 else "black", linewidths=1.2)
        ax.set_xlim(-0.5, a.shape[1] - 0.5)
        ax.set_ylim(a.shape[0] - 0.5, -0.5)
        show(fig.add_subplot(gs[1, j]), PD._amp_rgb(np.abs(a), amax)[::-1], r"$|A|$")
    ax = fig.add_subplot(gs[2, :])
    m = t > 0
    ax.loglog(t[m], nd[m], color=PD.HYDRO, lw=1)
    ax.axvline(t2, color=PD.GOOD, ls=":", lw=0.9)
    ax.set_xlabel(r"$t$")
    ax.set_ylabel("缺陷數")
    ax.set_xlim(t[1], t[-1])
    save(fig, "p08_hydro.png")


# =============================================================================
# 附錄 D：為什麼和論文不同（codes\data\why）
# =============================================================================
def sec_why(cls):
    w = PD.why()
    t1, t2, t3, t4 = w["T1a"], w["T2"], w["T3"], w["T4"]
    z = np.load(DATA / "why" / "T1a.npz")
    tt, rr = z["t"] / TAU, z["r"]
    near(rr[tt > tt[-1] / 2].mean(), t1["r_half_mean"], 1e-3, "T1a 後半平均")
    put("tOneR", t1["r_half_mean"], 3, "0.924")
    put("tOneN", t1["N"], 0, "1000")
    put("tOnePer", t1["periods"], 0, "100")
    k = int(np.argmax(rr > 0.9))
    put("tOneReach", tt[k], 0)
    near(t1["base_N4000_r"], cls[(0.8, 10.0)]["r"], 1e-3, "T1a 的對照 = 掃描的 ρ0=0.8、ε=10")
    put("tOneBase", t1["base_N4000_r"], 2, "0.48")
    p = P.Params()
    put("epsMF", 2 * p.D_th / (math.pi * p.sigma0 ** 2 * 0.8), 2, "0.39")
    put("tTwoSig", t2["sigma0"], 1, "0.5")
    put("tTwoRho", t2["rho0"], 1, "1.5")
    pk = t2["rho0"] * math.pi * t2["sigma0"] ** 2
    near(pk, t2["packing"], 1e-3, "T2 堆積")
    put("tTwoPack", pk, 3, "1.178")
    eq = pk / (math.pi * p.sigma0 ** 2)
    put("tTwoEq", eq, 2, "1.85")
    put("tTwoR", t2["r"], 3, "0.997")
    put("tThreeMuWeak", t3["mu_th_weak"], 1, "0.4")
    put("tThreeKWeak", t3["K_weak"], 3, "0.202")
    put("tThreeNuWeak", t3["nu_weak"], 3, "0.970")
    put("tThreeAdWeak", t3["adler_weak"], 3, "0.979")
    near(math.sqrt(1 - t3["K_weak"] ** 2), t3["adler_weak"], 1e-3, "T3 √(1−K²)")
    near(math.sqrt(1 - t3["K_base"] ** 2), t3["adler_base"], 1e-3, "T3 √(1−K²) 基準")
    put("tThreeLagWeak", t3["lag_weak"], 3, "0.217")
    # why.json 沒存 μθ = 0.7 的相差：從 why.txt 的原始紀錄讀，並核對 0.4 那一行和 json 一致
    txt = (DATA / "why" / "why.txt").read_text(encoding="utf-8")
    lags = {float(a): float(b) for a, b in re.findall(r"T3 μθ=([\d.]+):.*?ν最低→φ最高 ([\d.]+) 圈", txt)}
    near(lags[0.4], t3["lag_weak"], 1e-9, "why.txt 對 why.json")
    put("tThreeLagBase", lags[0.7], 3, "0.228")
    put("tFourN", t4["N"], 0, "8000")
    put("tFourPer", t4["periods"], 0, "30")
    put("tFourDthHi", t4["Dth"][1], 1, "0.3")
    T4 = {}
    for dth in t4["Dth"]:
        z = np.load(DATA / "why" / f"T4_Dth{dth}.npz")
        tq, nd = z["t"], z["ndef"]
        ok(int((np.diff(nd[tq > 5]) > 0).sum()) == 0, f"T4 Dθ={dth} 5 圈後沒有新生")
        T4[dth] = (tq, nd)
    # 圖
    fig, axs = plt.subplots(1, 3, figsize=(6.5, 2.2), gridspec_kw=dict(width_ratios=[1.3, 0.8, 1.1]))
    fig.subplots_adjust(left=0.07, right=0.985, top=0.86, bottom=0.2, wspace=0.42)
    base = PD._npz("rho0.80_eps10")
    ax = axs[0]
    ax.plot(base["t"] / TAU, base["r"], color=PD.DRIVE, lw=0.8, label="N = 4000（掃描）")
    ax.plot(tt, rr, color=PD.SYNC, lw=0.8, label="N = 1000（T1a）")
    ax.set_xlabel(r"$t\ /\ (2\pi/\omega)$")
    ax.set_ylabel(r"$r$")
    ax.set_ylim(0, 1.02)
    ax.set_title(r"T1a：$\rho_0=0.8$、$\varepsilon=10$", pad=3)
    ax.legend(loc="lower right")
    ax = axs[1]
    x = np.array([0, 1])
    ax.bar(x - 0.18, [t3["nu_base"], t3["nu_weak"]], 0.34, color=PD.DRIVE, label=r"量到 $\langle\nu\rangle$")
    ax.bar(x + 0.18, [t3["adler_base"], t3["adler_weak"]], 0.34, color=PD.HYDRO, label=r"$\sqrt{1-K^2}$")
    ax.set_xticks(x, [r"$\mu_\theta=0.7$", r"$\mu_\theta=0.4$"])
    ax.set_ylim(0.85, 1.0)
    ax.set_title("T3：搓衣板公式", pad=3)
    ax.legend(loc="upper left", fontsize=5.5)
    ax = axs[2]
    for dth, col in zip(t4["Dth"], (PD.WAVE, PD.REPEL)):
        tq, nd = T4[dth]
        ax.semilogy(tq, np.maximum(nd, 0.8), color=col, lw=1, label=rf"$D_\theta={dth:g}$")
    ax.set_xlabel(r"$t\ /\ (2\pi/\omega)$")
    ax.set_ylabel("缺陷對數")
    ax.set_title(r"T4：$\rho_0=1.7$、N = 8000", pad=3)
    ax.legend(loc="upper right")
    save(fig, "why_tests.png")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    FIG.mkdir(exist_ok=True)
    sec_params()
    sec_p03()
    sec_p04()
    cls = sec_p05()
    sec_p06()
    sec_p08()
    sec_why(cls)
    assert not BAD, f"和預期不合：{BAD}"
    put("nChecks", NCHK[0] + 1, 0)
    lines = ["% 由 make_simfigs.py 產生，請勿手改（數字取自 codes\\data 的模擬結果）"]
    lines += [rf"\newcommand{{\PS{k}}}{{{v}}}" for k, v in S.items()]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    tot = sum(FIGS.values())
    print("圖：" + "、".join(f"{k} {v:.0f} KB" for k, v in FIGS.items()) + f"（合計 {tot:.0f} KB）")
    print(" ".join(f"{k}={v}" for k, v in S.items()))
    print(f"模擬數字檢查通過（{NCHK[0]} 項核對，{len(S)} 個 \\PS 巨集）；已寫出 {OUT.name}")


if __name__ == "__main__":
    main()
