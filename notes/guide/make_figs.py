r"""
make_figs.py —— 脈動活性物質（Zhang & Fodor, PRL 131, 238302, 2023）費曼啟發式導讀的數字、圖與表

（本檔的相對路徑以 C:\mypython\manim\projects\pulsating_am 為基準。）
在 notes\guide\ 裡執行：
    python make_figs.py
做三件事：
  1. 算出 pam_導讀.tex 用到的每一個數字，每個都用第二種算法（數值積分、常微分方程、有限差分、蒙地卡羅）核對，
     能和 SageMath 對照的再和 codes\sage_check\pam_guide_sage.json 比（json 由同資料夾的 pam_guide_sage.py 在 Sage 10.9 裡產生）；
  2. 寫出 figs.tex：數字巨集 \PN…、TikZ／pgfplots 圖（座標在這裡算好）、表；
  3. 掃描 pam_導讀.tex：除了下面 ALLOWED 列出的參數、論文引用值與版面數字，內文不可以有手打的小數；
     解析的數字用這裡的 \PN 巨集，模擬的數字用 make_simfigs.py 寫的 simfigs.tex 裡的 \PS 巨集（兩種都檢查是否存在）。
這支程式寫的時候（2026-11-17）數學模組 codes\utils\pam.py 還沒有，所以自己用 numpy／scipy 算；所有「本講義自訂」的參數集中在 PARAM。
粒子與流體模擬的圖與數字（2026-11-18 加入）由同資料夾的 make_simfigs.py 負責，要先跑它（產生 simfigs.tex）。全部約 5 秒。
"""
from __future__ import annotations

import colorsys
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from scipy import integrate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / "figs.tex"
TEX = HERE / "pam_導讀.tex"
SAGE = ROOT / "codes" / "sage_check" / "pam_guide_sage.json"

# ---------------------------------------------------------------- 本講義自訂的參數（論文沒給；寫進講義）
PARAM = dict(
    sigma0=0.45,       # 最大半徑（長度單位）：讓 ρ0 = 1.4 時最大尺寸的堆積分率接近六角最密
    lam_demo=0.2,      # 示意用的脈動振幅（看得見）
    lam=0.05,          # 從 Fig. 3(a) 的 φ 振幅推得的脈動振幅
    rho=1.4,           # Fig. 3 的取樣密度
    eps_pair=1.0,      # 兩顆同步的例子
    delta0_deg=120.0,
    d_pair=0.7,        # 兩顆排斥的例子：中心距離
    K_over_w=0.2,      # 擠不下的例子：Fig. 3(a) 的 ν 在 0.8–1.2 之間擺（讀圖，約略）
    K_list=(0.6, 0.9, 0.99),
    K_stuck=1.25,
    N_r=1000,          # 序參數的例子
    Dt=1.0, w=2.0,     # 流體：D_θ、ω
    c0=0.12, n=10,     # 流體：c = c0 ρ0^n
    Dx=1.0, Lbox=10.0, # 流體：擴散係數 D、盒長（線性穩定性的例子）
)
P = PARAM

N = {}          # 巨集名 → 字串
NCHK = [0]
V = {}          # 圖表要用的數


def put(name, x, d, expect=None):
    """登記巨集 \PN<name>（取 d 位小數）；有 expect 就 assert 等於它（字串）。"""
    s = f"{float(x):.{d}f}" if d > 0 else f"{int(round(float(x)))}"
    if expect is not None:
        assert s == expect, (name, s, expect)
    assert re.fullmatch(r"[A-Za-z]+", name), name
    N[name] = s
    NCHK[0] += 1
    return s


def close(a, b, tol=1e-8):
    assert abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b))), (a, b)
    NCHK[0] += 1


# =============================================================================
# 各節的數字
# =============================================================================
def sec_p01():
    l2, l = P["lam_demo"], P["lam"]
    put("sigmaZero", P["sigma0"], 2, "0.45")
    put("lamDemo", l2, 1, "0.2")
    put("lamPaper", l, 2, "0.05")
    put("rhoDemo", P["rho"], 1, "1.4")
    ratio = (1 - l2) / (1 + l2)
    put("ratioMin", ratio, 3, "0.667")
    put("areaMin", ratio ** 2, 3, "0.444")
    # 同步脈動時 φ/<φ> = (1+λ sinθ)^2/(1+λ^2/2)；<·> 用數值平均核對
    th = np.linspace(0, 2 * np.pi, 200001)[:-1]
    mean_num = np.mean((1 + l * np.sin(th)) ** 2)
    close(mean_num, 1 + l * l / 2, 1e-10)
    put("phiRelMax", (1 + l) ** 2 / (1 + l * l / 2), 3, "1.101")
    put("phiRelMin", (1 - l) ** 2 / (1 + l * l / 2), 3, "0.901")
    phimax = P["rho"] * math.pi * P["sigma0"] ** 2
    put("phiMax", phimax, 3, "0.891")
    hexp = math.pi / (2 * math.sqrt(3))
    close(hexp, math.pi * 1 / (2 * math.sqrt(3) * 1))       # 單位圓排成六角：每個圓佔 2√3 r^2
    put("hexPack", hexp, 3, "0.907")
    put("rhoStar", hexp / (math.pi * P["sigma0"] ** 2), 2, "1.43")
    put("phiMeanSync", phimax * (1 + l * l / 2) / (1 + l) ** 2, 3, "0.809")
    put("phiMinSync", phimax * ((1 - l) / (1 + l)) ** 2, 3, "0.729")
    put("phiMinDemo", phimax * ratio ** 2, 3, "0.396")


def sec_p02(sage):
    eps, D0 = P["eps_pair"], math.radians(P["delta0_deg"])
    Delta = lambda t: 2 * math.atan(math.tan(D0 / 2) * math.exp(-2 * eps * t))
    sol = integrate.solve_ivp(lambda t, y: [-2 * eps * math.sin(y[0])], [0, 2], [D0], rtol=1e-12, atol=1e-12, dense_output=True)
    for t, name, exp in ((0.5, "degHalf", "65.0"), (1.0, "degOne", "26.4")):
        close(sol.sol(t)[0], Delta(t), 1e-9)
        put(name, math.degrees(Delta(t)), 1, exp)
    close(math.degrees(Delta(0.5)), sage["kuramoto"]["deg_t05"], 1e-9)
    close(math.degrees(Delta(1.0)), sage["kuramoto"]["deg_t1"], 1e-9)
    assert sage["kuramoto"]["ode_ok"]
    t10 = math.log(math.tan(D0 / 2) / math.tan(math.radians(5))) / (2 * eps)
    close(math.degrees(Delta(t10)), 10.0, 1e-9)
    put("tTen", t10, 2, "1.49")
    put("epsPair", eps, 0, "1")
    put("deltaZero", P["delta0_deg"], 0, "120")
    V["kur"] = [(t, math.degrees(Delta(t))) for t in np.linspace(0, 2, 81)]
    # 排斥對相位的回饋 ∂U/∂θ_i：公式 vs 有限差分 vs Sage
    l2, s0, d = P["lam_demo"], P["sigma0"], P["d_pair"]
    sig = lambda th: s0 * (1 + l2 * math.sin(th)) / (1 + l2)
    U = lambda a: (a ** -12 - 2 * a ** -6) if a < 1 else 0.0
    Up = lambda a: 12 * (a ** -7 - a ** -13)

    def dU(ti, tj):
        si, sj = sig(ti), sig(tj)
        a = d / (si + sj)
        dsig = s0 * l2 * math.cos(ti) / (1 + l2)
        return -Up(a) * a * dsig / (si + sj), a

    for ti, key in ((0.0, "expanding"), (math.pi, "contracting")):
        val, a = dU(ti, ti)
        h = 1e-6
        fd = (U(d / (sig(ti + h) + sig(ti))) - U(d / (sig(ti - h) + sig(ti)))) / (2 * h)
        close(val, fd, 1e-6)
        close(val, sage["dthetaU"][key], 1e-9)
    assert sage["dthetaU"]["formula_ok"]
    val, a = dU(0.0, 0.0)
    put("dPair", d, 1, "0.7")
    put("sigAtZero", sig(0.0), 3, "0.375")
    put("aPair", a, 3, "0.933")
    put("dthU", val, 3, "0.931")
    put("Umin", -1.0, 0, "-1")
    V["U"] = [(x, x ** -12 - 2 * x ** -6) for x in np.linspace(0.885, 1.0, 60)]


def sec_p03(sage):
    k = P["K_over_w"]
    put("KoverW", k, 1, "0.2")
    put("nuMax", 1 + k, 1, "1.2")
    put("nuMin", 1 - k, 1, "0.8")
    T = 2 * math.pi / math.sqrt(1 - k * k)
    Tq, _ = integrate.quad(lambda th: 1 / (1 - k * math.cos(th)), 0, 2 * math.pi)
    close(T, Tq, 1e-10)
    quarter, _ = integrate.quad(lambda th: 1 / (1 - k * math.cos(th)), 0, math.pi / 2)
    close(quarter / T, sage["adler"]["quarter_frac_K02"], 1e-9)
    put("quarterFrac", quarter / T, 3, "0.282")
    put("nuMean", math.sqrt(1 - k * k), 3, "0.980")
    close(2 * math.pi / T, math.sqrt(1 - k * k), 1e-12)
    # 圖：θ' = ω − K cosθ（ω = 1），φ/<φ> − 1 與 ν
    sol = integrate.solve_ivp(lambda t, y: [1 - k * math.cos(y[0])], [0, 1.6 * T], [-math.pi / 2], rtol=1e-11, atol=1e-11, dense_output=True)
    ts = np.linspace(0, 1.6 * T, 241)
    th = sol.sol(ts)[0]
    l = P["lam"]
    phi = (1 + l * np.sin(th)) ** 2 / (1 + l * l / 2)
    nu = 1 - k * np.cos(th)
    V["quad"] = (ts / T, phi, nu)
    # ν 的極小（θ ≡ 0）領先 φ 的極大（θ ≡ π/2）：在模擬的時間序列上量
    i_nu = int(np.argmin(nu[: len(ts) // 1]))
    i_phi = i_nu + int(np.argmax(phi[i_nu:i_nu + 130]))
    close((ts[i_phi] - ts[i_nu]) / T, quarter / T, 0.02)
    V["quad_marks"] = (ts[i_nu] / T, ts[i_phi] / T)


def sec_p04(sage):
    w = 1.0
    rows = []
    for K, exp in zip(P["K_list"], ("7.854", "14.415", "44.540")):
        T = 2 * math.pi / math.sqrt(w * w - K * K)
        Tq, _ = integrate.quad(lambda th: 1 / (w - K * math.cos(th)), 0, 2 * math.pi, limit=400)
        close(T, Tq, 1e-9)
        close(T, sage["adler"]["period"][str(K)][0], 1e-9)
        approx = 2 * math.pi / math.sqrt(2 * w * (w - K))
        rows.append((K, T, approx))
        put("T" + {0.6: "Six", 0.9: "Nine", 0.99: "NineNine"}[K], T, 3, exp)
    put("TNineNineShort", rows[2][1], 2, "44.54")
    put("TFree", 2 * math.pi, 3, "6.283")
    put("TApproxNineNine", rows[2][2], 2, "44.43")
    V["adler_rows"] = rows
    Ks = P["K_stuck"]
    put("Kstuck", Ks, 2, "1.25")
    put("Kshow", 0.6, 1, "0.6")
    put("KNine", 0.9, 1, "0.9")
    put("KNineNine", 0.99, 2, "0.99")
    ts = -math.acos(w / Ks)
    close(math.degrees(ts), sage["adler"]["theta_star_deg_K125"], 1e-9)
    put("thetaStarDeg", math.degrees(ts), 1, "-36.9")
    put("sinStar", math.sin(ts), 1, "-0.6")
    put("sizeStar", (1 + P["lam"] * math.sin(ts)) / (1 + P["lam"]), 3, "0.924")
    barrier = 2 * (math.sqrt(Ks * Ks - w * w) - w * math.acos(w / Ks))
    Vp = lambda th: Ks * math.sin(th) - w * th
    close(barrier, Vp(math.acos(w / Ks)) - Vp(ts), 1e-12)
    close(barrier, sage["adler"]["barrier_K125"], 1e-9)
    put("barrier", barrier, 3, "0.213")
    V["wash"] = {K: [(x, K * math.sin(x) - w * x) for x in np.linspace(-2 * math.pi, 2 * math.pi, 161)] for K in (0.6, Ks)}
    V["period_curve"] = [(K, 2 * math.pi / math.sqrt(1 - K * K)) for K in np.linspace(0, 0.995, 120)]


def sec_p05():
    Nr = P["N_r"]
    put("Nr", Nr, 0, "1000")
    expect = math.sqrt(math.pi / (4 * Nr))
    rng = np.random.default_rng(20261117)
    rs = np.abs(np.exp(1j * rng.uniform(0, 2 * np.pi, (400, Nr))).mean(axis=1))
    assert abs(rs.mean() - expect) < 0.04 * expect, (rs.mean(), expect)
    NCHK[0] += 1
    put("rRandom", expect, 3, "0.028")
    # 圖：三組箭頭
    rng = np.random.default_rng(7)
    rnd = np.sort(rng.uniform(0, 2 * np.pi, 12))
    V["arrows"] = {"sync": np.full(12, 0.6) + rng.normal(0, 0.35, 12), "wave": np.linspace(0, 2 * np.pi, 12, endpoint=False), "rand": rnd}
    for key in V["arrows"]:
        r = abs(np.exp(1j * V["arrows"][key]).mean())
        put("rArrow" + {"sync": "Sync", "wave": "Wave", "rand": "Rand"}[key], r, 2)
    assert N["rArrowWave"] == "0.00"
    # 帶雜訊的 Kuramoto 平均場：f(θ) 的第一個 Fourier 模態以 K/2 − D 增長 → K_c = 2D。用 Fokker–Planck 數值核對
    D, K = 1.0, 2.6
    M = 128
    th = np.linspace(0, 2 * np.pi, M, endpoint=False)
    f = (1 + 0.01 * np.cos(th)) / (2 * np.pi)
    dt = 2e-4
    k = np.fft.fftfreq(M, 1 / M)
    amp0 = abs(np.fft.fft(f)[1])
    for _ in range(int(1.0 / dt)):
        z = np.sum(f * np.exp(1j * th)) * 2 * np.pi / M
        r, psi = abs(z), np.angle(z)
        vel = K * r * np.sin(psi - th)
        flux_hat = np.fft.fft(vel * f)
        fh = np.fft.fft(f)
        fh = (fh - dt * 1j * k * flux_hat) / (1 + dt * D * k * k)
        f = np.real(np.fft.ifft(fh))
    rate = math.log(abs(np.fft.fft(f)[1]) / amp0) / 1.0
    close(rate, K / 2 - D, 3e-3)
    put("rSixOfTwelve", abs(np.exp(1j * np.arange(6) * np.pi / 6).sum()) / 6, 2, "0.64")
    close(abs(np.exp(1j * np.arange(6) * np.pi / 6).sum()) / 6, 1 / (6 * math.sin(math.pi / 12)), 1e-12)
    put("rhoLowEx", 0.8, 1, "0.8")
    put("ebarCritLow", 2 * P["Dt"] / 0.8, 1, "2.5")


def sec_p06():
    for dd, name, e1, e2 in ((60, "Sixty", "0.866", "0.500"), (120, "OneTwenty", "0.500", "1.500")):
        x = math.radians(dd)
        # 兩顆相位差 δ 的粒子：sinθ + sin(θ+δ) 的最大值 = 2cos(δ/2)（數值核對）
        tt = np.linspace(0, 2 * np.pi, 200001)
        close(np.max(np.sin(tt) + np.sin(tt + x)), 2 * math.cos(x / 2), 1e-8)
        put("yield" + name, math.cos(x / 2), 3, e1)
        put("cost" + name, 1 - math.cos(x), 3, e2)
    # 七顆一朵：六個鄰居的相位 0°, 60°, …, 300° → 繞一圈 360°、六個的 r = 0
    ph = np.radians(np.arange(0, 360, 60))
    wind = sum(((ph[(i + 1) % 6] - ph[i] + math.pi) % (2 * math.pi)) - math.pi for i in range(6))
    close(wind, 2 * math.pi, 1e-12)
    put("rFlower", abs(np.exp(1j * ph).mean()), 2, "0.00")
    l = P["lam"]
    put("pairPeakSixty", (1 + l * math.cos(math.radians(30))) / (1 + l), 4, "0.9936")
    V["yield"] = [(dd, math.cos(math.radians(dd) / 2), 1 - math.cos(math.radians(dd))) for dd in np.linspace(0, 180, 61)]


# ---------------------------------------------------------------- 流體
def hyd(eb, rho):
    Dt, w, lam = P["Dt"], P["w"], P["lam"]
    alpha = eb * rho / 2 - Dt
    gr = eb ** 2 * 2 * Dt / (4 * (4 * Dt ** 2 + w ** 2))
    R = math.sqrt(alpha / gr) if alpha > 0 else 0.0
    Om = w * (1.5 - eb * rho / (4 * Dt))
    kap = eb * lam / (4 * (4 * Dt ** 2 + w ** 2))
    c = P["c0"] * rho ** P["n"]
    return alpha, R, Om, kap, c


def Fpsi(psi, R, kap):
    Dt, w = P["Dt"], P["w"]
    return R * np.cos(psi) + kap * R ** 2 * (2 * Dt * np.sin(2 * psi) + w * np.cos(2 * psi))


def classify(eb, rho):
    alpha, R, Om, kap, c = hyd(eb, rho)
    if alpha <= 0:
        return "D"
    F = Fpsi(np.linspace(0, 2 * np.pi, 1441), R, kap)
    if F.min() <= Om / c <= F.max():
        return "A"
    return "CW" if Om > 0 else "CCW"


def rhs7(t, y, eb, rho, c=None):
    Dt, w, lam = P["Dt"], P["w"], P["lam"]
    A = y[0] + 1j * y[1]
    q = 2 * Dt - 1j * w
    if c is None:
        c = P["c0"] * rho ** P["n"]
    dA = (eb * rho / 2 - Dt + 1j * w) * A - eb ** 2 * A * abs(A) ** 2 / (4 * q) - 1j * c * A * (A.real + eb * lam / 4 * (A * A / q).imag)
    return [dA.real, dA.imag]


def drift(eb, rho, c=None, T=300.0):
    s = integrate.solve_ivp(rhs7, [0, T], [0.3, 0.1], args=(eb, rho, c), rtol=1e-10, atol=1e-12, dense_output=True)
    ts = np.linspace(0.7 * T, T, 6001)
    A = s.sol(ts)
    psi = np.unwrap(np.arctan2(A[1], A[0]))
    return (psi[-1] - psi[0]) / (ts[-1] - ts[0]), float(np.mean(A[0] ** 2 + A[1] ** 2)), s


def sec_p07(sage):
    for k in ("Dt", "w"):
        put({"Dt": "Dth", "w": "omegaH"}[k], P[k], 0)
    put("lamH", P["lam"], 2, "0.05")
    put("cZero", P["c0"], 2, "0.12")
    put("nPow", P["n"], 0, "10")
    for k in ("gr_ok", "gi_over_gr_ok", "Omega_ok", "F2_ok"):
        assert sage["homog"][k], k
    for eb, nm, eR, eO in ((4, "Four", "1.00", "1.00"), (8, "Eight", "0.75", "-1.00"), (5, "Five", "0.96", "0.50")):
        alpha, R, Om, kap, c = hyd(eb, 1.0)
        om_num, R2_num, _ = drift(eb, 1.0, c=0.0)
        close(om_num, Om, 1e-6)
        close(R2_num, R * R, 1e-6)
        close(R * R, sage["homog"]["examples"][str(eb)][0], 1e-12)
        close(Om, sage["homog"]["examples"][str(eb)][1], 1e-12)
        put("Rsq" + nm, R * R, 2, eR)
        put("Om" + nm, Om, 2, eO)
    om_num, _, _ = drift(5, 1.0, c=3.0)
    assert abs(om_num) < 1e-8, om_num
    NCHK[0] += 1
    put("cArrest", 3.0, 0, "3")
    # 四區相圖
    rhos = np.linspace(0.5, 2.0, 61)
    ebs = np.linspace(0.25, 15.0, 60)
    grid = [[classify(e, r) for r in rhos] for e in ebs]
    V["phase"] = (rhos, ebs, grid)
    pts = {"CW": (0.7, 4.0), "CCW": (0.7, 13.0), "A": (1.8, 8.0), "D": (0.6, 2.0)}
    for lab, (r, e) in pts.items():
        assert classify(e, r) == lab, (lab, classify(e, r))
        if lab != "D":
            om_num, _, _ = drift(e, r, T=400.0)
            if lab == "A":
                assert abs(om_num) < 1e-6, om_num
            else:
                assert (om_num > 0) == (lab == "CW") and abs(om_num) > 1e-3, (lab, om_num)
        NCHK[0] += 1
    V["phase_pts"] = pts
    for lab, (r, e) in pts.items():
        put("ptRho" + lab.capitalize().replace("Ccw", "Ccw"), r, 1)
        put("ptEb" + lab.capitalize(), e, 1)
    # 起點附近一定夾著一條很薄的 CW 帶：ρ0 = 1.8 時 D 線在 ε̄ = 2Dθ/ρ0，A 從哪裡開始？
    r = 1.3
    lo = 2 * P["Dt"] / r
    es = np.linspace(lo + 1e-6, lo + 1.0, 20001)
    first_A = next(e for e in es if classify(e, r) == "A")
    assert classify(lo + 1e-4, r) == "CW"
    put("slivRho", r, 1, "1.3")
    put("slivLo", lo, 3, "1.538")
    put("slivHi", first_A, 3)
    put("cAtSliv", P["c0"] * r ** P["n"], 1)
    put("cAtHalf", P["c0"] * 0.5 ** P["n"], 5, "0.00012")


def sec_p08():
    """均勻態的線性穩定性。擴散係數 D 是實數、對 Re A 和 Im A 一樣 → 第 k 個 Fourier 模態的線性化算子 = J(t) − Dk^2 I，
    所以它的 Floquet 乘數 = 均勻態（k = 0）的乘數 × e^{−Dk^2 T}。這裡數值算 k = 0 的乘數（有限差分的 monodromy），再驗證這個關係。"""
    Dx, L = P["Dx"], P["Lbox"]
    k = 2 * math.pi / L
    rows = []
    for lab, (r, e) in V["phase_pts"].items():
        if lab == "D":
            alpha = e * r / 2 - P["Dt"]
            rows.append((lab, r, e, "—", math.exp(alpha), math.exp(alpha - Dx * k * k)))
            continue
        om, _, s = drift(e, r, T=400.0)
        y0 = s.sol(400.0)
        if lab == "A":
            h = 1e-6
            J = np.zeros((2, 2))
            for j in range(2):
                dy = np.zeros(2); dy[j] = h
                J[:, j] = (np.array(rhs7(0, y0 + dy, e, r)) - np.array(rhs7(0, y0 - dy, e, r))) / (2 * h)
            lamJ = np.linalg.eigvals(J)
            assert np.all(lamJ.real < 0), lamJ
            # 對時間 1 的乘數 e^{λ}，k 模態再乘 e^{−Dk^2}
            mu0 = np.max(np.abs(np.exp(lamJ)))
            rows.append((lab, r, e, "—", mu0, mu0 * math.exp(-Dx * k * k)))
            continue
        T = 2 * math.pi / abs(om)

        def flow(y):
            ss = integrate.solve_ivp(rhs7, [0, T], y, args=(e, r), rtol=1e-11, atol=1e-13)
            return ss.y[:, -1]
        h = 1e-6
        M = np.zeros((2, 2))
        for j in range(2):
            dy = np.zeros(2); dy[j] = h
            M[:, j] = (flow(y0 + dy) - flow(y0 - dy)) / (2 * h)
        mus = sorted(np.abs(np.linalg.eigvals(M)), reverse=True)
        assert abs(mus[0] - 1) < 1e-4, mus                       # 相位方向：中性
        assert mus[1] < 1, mus
        # 驗證 k 模態的乘數 = e^{−Dk^2 T} × k = 0 的乘數：直接積分 J(t) − Dk^2 I
        def var_k(t, z):
            yy = z[:2]
            Jt = np.zeros((2, 2))
            for j in range(2):
                dy = np.zeros(2); dy[j] = 1e-7
                Jt[:, j] = (np.array(rhs7(0, yy + dy, e, r)) - np.array(rhs7(0, yy - dy, e, r))) / 2e-7
            Y = z[2:].reshape(2, 2)
            return np.concatenate([rhs7(0, yy, e, r), ((Jt - Dx * k * k * np.eye(2)) @ Y).ravel()])
        zz = integrate.solve_ivp(var_k, [0, T], np.concatenate([y0, np.eye(2).ravel()]), rtol=1e-10, atol=1e-12).y[:, -1]
        mk = sorted(np.abs(np.linalg.eigvals(zz[2:].reshape(2, 2))), reverse=True)
        close(mk[0], mus[0] * math.exp(-Dx * k * k * T), 1e-4)
        rows.append((lab, r, e, f"{T:.3f}", mus[1], mk[0]))
    V["floquet"] = rows
    put("Dx", Dx, 0, "1")
    put("Lbox", L, 0, "10")
    put("kBox", k, 3, "0.628")


# =============================================================================
# 圖與表
# =============================================================================
def coords(pts, fx="{:.4f}", fy="{:.4f}"):
    return " ".join(f"({fx.format(x)},{fy.format(y)})" for x, y in pts)


def phase_rgb(th):
    """本講義的相位色環（和動畫的色環一樣的精神：亮度大致相同的循環色）。"""
    h = (th / (2 * math.pi)) % 1.0
    r, g, b = colorsys.hls_to_rgb(h, 0.6, 0.62)
    return f"{{rgb,1:red,{r:.3f};green,{g:.3f};blue,{b:.3f}}}"


def fig_sigma():
    th = np.linspace(0, 2 * np.pi, 121)
    a = [(t, (1 + P["lam_demo"] * math.sin(t)) / (1 + P["lam_demo"])) for t in th]
    b = [(t, (1 + P["lam"] * math.sin(t)) / (1 + P["lam"])) for t in th]
    return (r"\newcommand{\PamFigSigma}{\begin{tikzpicture}\begin{axis}[pam,width=11cm,height=5cm,xmin=0,xmax=6.2832,ymin=0.6,ymax=1.04,"
            r"xtick={0,1.5708,3.1416,4.7124,6.2832},xticklabels={$0$,$\pi/2$,$\pi$,$3\pi/2$,$2\pi$},xlabel={相位 $\theta$},ylabel={$\sigma(\theta)/\sigma_0$},legend pos=south west]" "\n"
            rf"\addplot[pDrive,thick] coordinates {{{coords(a)}}}; \addlegendentry{{$\lambda={N['lamDemo']}$（示意）}}" "\n"
            rf"\addplot[pHydro,thick] coordinates {{{coords(b)}}}; \addlegendentry{{$\lambda={N['lamPaper']}$（由 Fig.~3(a) 推得）}}" "\n"
            r"\draw[pGood,dashed] (axis cs:1.5708,0.6) -- (axis cs:1.5708,1.04);"
            r"\node[text=pGood,font=\scriptsize,anchor=south west] at (axis cs:1.62,0.62) {最大};" "\n"
            r"\end{axis}\end{tikzpicture}}")


def fig_U():
    return (r"\newcommand{\PamFigU}{\begin{tikzpicture}\begin{axis}[pam,width=8cm,height=5.2cm,xmin=0.88,xmax=1.25,ymin=-1.15,ymax=1.2,"
            r"xlabel={$a=|\mathbf r_i-\mathbf r_j|/(\sigma_i+\sigma_j)$},ylabel={$U/U_0$}]" "\n"
            rf"\addplot[pRepel,thick] coordinates {{{coords(V['U'])}}};" "\n"
            r"\addplot[pRepel,thick] coordinates {(1.0,0) (1.25,0)};" "\n"
            r"\addplot[only marks,mark=o,mark size=1.8pt,pRepel] coordinates {(1.0,0)};"
            r"\addplot[only marks,mark=*,mark size=1.8pt,pRepel] coordinates {(1.0,-1)};" "\n"
            r"\draw[pNoise,dashed] (axis cs:1,-1.15) -- (axis cs:1,1.2);"
            r"\node[text=pHydro,font=\scriptsize,anchor=west] at (axis cs:1.01,-0.75) {在 $a=1$ 跳 $U_0$};" "\n"
            r"\node[text=pHydro,font=\scriptsize,anchor=west] at (axis cs:1.03,0.35) {$a\ge1$：不碰、$U=0$};" "\n"
            r"\end{axis}\end{tikzpicture}}")


def fig_kur():
    return (r"\newcommand{\PamFigKur}{\begin{tikzpicture}\begin{axis}[pam,width=8cm,height=5.2cm,xmin=0,xmax=2,ymin=0,ymax=125,"
            r"xlabel={$t$（$\varepsilon=1$）},ylabel={相位差 $\Delta$（度）},ytick={0,30,60,90,120}]" "\n"
            rf"\addplot[pSync,thick] coordinates {{{coords(V['kur'])}}};" "\n"
            rf"\addplot[only marks,mark=*,mark size=1.8pt,pDrive] coordinates {{(0.5,{N['degHalf']}) (1,{N['degOne']})}};" "\n"
            rf"\node[text=pDrive,font=\scriptsize,anchor=south west] at (axis cs:0.52,{N['degHalf']}) {{${N['degHalf']}^\circ$}};"
            rf"\node[text=pDrive,font=\scriptsize,anchor=south west] at (axis cs:1.02,{N['degOne']}) {{${N['degOne']}^\circ$}};" "\n"
            r"\end{axis}\end{tikzpicture}}")


def fig_quad():
    x, phi, nu = V["quad"]
    a, b = V["quad_marks"]
    return (r"\newcommand{\PamFigQuad}{\begin{tikzpicture}\begin{axis}[pam,width=12cm,height=5.4cm,xmin=0,xmax=1.6,ymin=0.75,ymax=1.25,"
            r"xlabel={時間（以一圈的週期為單位）},legend pos=north east,legend columns=2]" "\n"
            rf"\addplot[pDrive,thick] coordinates {{{coords(zip(x, nu))}}}; \addlegendentry{{流 $\nu$}}" "\n"
            rf"\addplot[pHydro,thick] coordinates {{{coords(zip(x, 1 + 2 * (phi - 1)))}}}; \addlegendentry{{堆積 $1+2(\varphi/\langle\varphi\rangle-1)$}}" "\n"
            rf"\draw[pDrive,dashed] (axis cs:{a:.4f},0.75) -- (axis cs:{a:.4f},1.25);"
            rf"\draw[pHydro,dashed] (axis cs:{b:.4f},0.75) -- (axis cs:{b:.4f},1.25);" "\n"
            rf"\draw[<->,pGood,thick] (axis cs:{a:.4f},0.79) -- (axis cs:{b:.4f},0.79) node[midway,below,font=\scriptsize,text=pGood] {{${N['quarterFrac']}$ 圈}};" "\n"
            r"\end{axis}\end{tikzpicture}}")


def fig_wash():
    lines = []
    for K, col in ((0.6, "pDrive"), (P["K_stuck"], "pRepel")):
        lines.append(rf"\addplot[{col},thick] coordinates {{{coords(V['wash'][K])}}}; \addlegendentry{{$K={K:g}\,\omega$}}")
    curve = coords(V["period_curve"])
    pts = " ".join(f"({K},{T:.4f})" for K, T, _ in V["adler_rows"])
    return (r"\newcommand{\PamFigWash}{\begin{tikzpicture}"
            r"\begin{axis}[pam,name=w,width=7.6cm,height=5.4cm,xmin=-6.2832,xmax=6.2832,xtick={-6.2832,-3.1416,0,3.1416,6.2832},"
            r"xticklabels={$-2\pi$,$-\pi$,$0$,$\pi$,$2\pi$},xlabel={$\theta$},ylabel={$V(\theta)=K\sin\theta-\omega\theta$},legend pos=north east]" "\n"
            + "\n".join(lines) + "\n" r"\end{axis}" "\n"
            r"\begin{axis}[pam,at={(w.east)},anchor=west,xshift=1.6cm,width=7cm,height=5.4cm,xmin=0,xmax=1,ymin=0,ymax=50,"
            r"xlabel={$K/\omega$},ylabel={週期 $T$（$\omega=1$）}]" "\n"
            rf"\addplot[pSync,thick] coordinates {{{curve}}};" "\n"
            rf"\addplot[only marks,mark=*,mark size=1.8pt,pDrive] coordinates {{{pts}}};" "\n"
            r"\draw[pNoise,dashed] (axis cs:1,0) -- (axis cs:1,50);" "\n"
            r"\end{axis}\end{tikzpicture}}")


def fig_arrows():
    parts = [r"\newcommand{\PamFigArrows}{\begin{tikzpicture}[scale=1.15]"]
    titles = {"sync": "幾乎同步", "rand": "雜亂", "wave": "均勻錯開"}
    for i, key in enumerate(("sync", "rand", "wave")):
        x0 = 3.6 * i
        ph = V["arrows"][key]
        parts.append(rf"\fill[pBg,rounded corners=3pt] ({x0 - 1.45},-1.45) rectangle ({x0 + 1.45},1.75);")
        parts.append(rf"\draw[pNoise] ({x0},0) circle (1);")
        for t in ph:
            parts.append(rf"\draw[-{{Stealth[length=4pt]}},line width=1pt,color={phase_rgb(t)}] ({x0},0) -- ++({0.95 * math.cos(t):.3f},{0.95 * math.sin(t):.3f});")
        z = np.exp(1j * ph).mean()
        if abs(z) > 0.02:
            parts.append(rf"\draw[-{{Stealth[length=6pt]}},line width=2pt,pHydro] ({x0},0) -- ++({z.real:.3f},{z.imag:.3f});")
        name = {"sync": "Sync", "rand": "Rand", "wave": "Wave"}[key]
        parts.append(rf"\node[text=pHydro,font=\small] at ({x0},1.45) {{{titles[key]}　$r={N['rArrow' + name]}$}};")
    parts.append(r"\end{tikzpicture}}")
    return "\n".join(parts)


def fig_flower():
    parts = [r"\newcommand{\PamFigFlower}{\begin{tikzpicture}[scale=1.0]",
             r"\fill[pBg,rounded corners=3pt] (-2.3,-2.2) rectangle (2.3,2.25);"]
    for j in range(6):
        t = math.radians(60 * j)
        x, y = 1.25 * math.cos(t + math.radians(30)), 1.25 * math.sin(t + math.radians(30))
        rad = 0.55 * (1 + 0.2 * math.sin(t)) / 1.2
        parts.append(rf"\fill[color={phase_rgb(t)},opacity=0.9] ({x:.3f},{y:.3f}) circle ({rad:.3f});")
        parts.append(rf"\draw[-{{Stealth[length=3pt]}},pBg,line width=0.9pt] ({x:.3f},{y:.3f}) -- ++({0.32 * math.cos(t):.3f},{0.32 * math.sin(t):.3f});")
        parts.append(rf"\node[text=pHydro,font=\scriptsize] at ({1.95 * math.cos(t + math.radians(30)):.3f},{1.95 * math.sin(t + math.radians(30)):.3f}) {{${60 * j}^\circ$}};")
    parts.append(r"\draw[pNoise,dashed] (0,0) circle (0.3);")
    parts.append(r"\node[text=pHydro,font=\scriptsize] at (0,0) {缺陷};")
    parts.append(r"\draw[-{Stealth[length=5pt]},pGood,thick] (0.95,-0.55) arc (-30:300:1.1);")
    parts.append(r"\end{tikzpicture}}")
    return "\n".join(parts)


def fig_yield():
    a = [(d, y) for d, y, _ in V["yield"]]
    b = [(d, c) for d, _, c in V["yield"]]
    return (r"\newcommand{\PamFigYield}{\begin{tikzpicture}\begin{axis}[pam,width=9cm,height=5.2cm,xmin=0,xmax=180,ymin=0,ymax=2.05,"
            r"xtick={0,30,60,90,120,150,180},xlabel={鄰居的相位差 $\delta$（度）},legend pos=north west]" "\n"
            rf"\addplot[pRepel,thick] coordinates {{{coords(a)}}}; \addlegendentry{{兩顆一起脹的峰值 $\cos(\delta/2)$}}" "\n"
            rf"\addplot[pSync,thick] coordinates {{{coords(b)}}}; \addlegendentry{{同步的代價 $1-\cos\delta$}}" "\n"
            r"\end{axis}\end{tikzpicture}}")


def fig_phase():
    rhos, ebs, grid = V["phase"]
    dr = rhos[1] - rhos[0]
    de = ebs[1] - ebs[0]
    col = {"D": "sD", "CW": "sCW", "CCW": "sCCW", "A": "sA"}
    sx, sy = 7.0 / 1.5, 6.0 / 15.0                        # 圖的比例：ρ0 0.5–2 → 7 cm；ε̄ 0–15 → 6 cm
    X = lambda r: (r - 0.5) * sx
    Y = lambda e: e * sy
    parts = [r"\newcommand{\PamFigPhase}{\begin{tikzpicture}"]
    parts.append(rf"\fill[sD] ({X(0.5):.3f},{Y(0):.3f}) rectangle ({X(2.0):.3f},{Y(ebs[0] - de / 2):.3f});")
    for i, e in enumerate(ebs):
        row = grid[i]
        j = 0
        while j < len(rhos):
            k = j
            while k + 1 < len(rhos) and row[k + 1] == row[j]:
                k += 1
            r0 = max(rhos[j] - dr / 2, 0.5)
            r1 = min(rhos[k] + dr / 2, 2.0)
            parts.append(rf"\fill[{col[row[j]]}] ({X(r0):.3f},{Y(max(e - de / 2, 0)):.3f}) rectangle ({X(r1):.3f},{Y(min(e + de / 2, 15)) + 0.01:.3f});")
            j = k + 1
    for cst, style in ((2.0, "pBg,thick,dotted"), (6.0, "pBg,thick,dashed")):
        pts = [(r, cst * P["Dt"] / r) for r in np.linspace(0.5, 2.0, 80) if cst * P["Dt"] / r <= 15]
        parts.append(rf"\draw[{style}] " + " -- ".join(f"({X(r):.3f},{Y(e):.3f})" for r, e in pts) + ";")
    parts.append(rf"\draw[pNoise] ({X(0.5)},{Y(0)}) rectangle ({X(2.0):.3f},{Y(15):.3f});")
    for r in (0.5, 1.0, 1.5, 2.0):
        parts.append(rf"\draw[pNoise] ({X(r):.3f},0) -- ++(0,-0.1) node[below,font=\scriptsize,text=black] {{{r:g}}};")
    for e in (0, 5, 10, 15):
        parts.append(rf"\draw[pNoise] (0,{Y(e):.3f}) -- ++(-0.1,0) node[left,font=\scriptsize,text=black] {{{e}}};")
    parts.append(rf"\node[font=\small] at ({X(1.25):.3f},-0.75) {{密度 $\rho_0$}};")
    parts.append(rf"\node[font=\small,rotate=90] at (-0.85,{Y(7.5):.3f}) {{同步 $\bar\varepsilon$}};")
    for lab, (r, e) in V["phase_pts"].items():
        parts.append(rf"\node[font=\small\bfseries,text=pBg] at ({X(r):.3f},{Y(e):.3f}) {{{lab}}};")
    parts.append(r"\end{tikzpicture}}")
    return "\n".join(parts)


def tab_adler():
    rows = [rf"{K:g} & {T:.3f} & {Ta:.2f}\\" for K, T, Ta in V["adler_rows"]]
    return (r"\newcommand{\PamTabAdler}{\begin{tabular}{@{}ccc@{}}\toprule $K/\omega$ & 週期 $T=2\pi/\sqrt{\omega^2-K^2}$ & 卡住前的近似 $2\pi/\sqrt{2\omega(\omega-K)}$\\\midrule"
            + "\n" + "\n".join(rows) + r"\bottomrule\end{tabular}}")


def tab_hydro():
    rows = []
    for eb, nm in ((4, "Four"), (8, "Eight"), (5, "Five")):
        rows.append(rf"{eb} & 1 & {eb / 2 - 1:g} & {N['Rsq' + nm]} & {N['Om' + nm]} & {'CW' if float(N['Om' + nm]) > 0 else 'CCW'}\\")
    return (r"\newcommand{\PamTabHydro}{\begin{tabular}{@{}cccccc@{}}\toprule $\bar\varepsilon$ & $\rho_0$ & $\alpha=\bar\varepsilon\rho_0/2-D_\theta$ & $R^2$ & $\Omega$ & 轉向（$c=0$）\\\midrule"
            + "\n" + "\n".join(rows) + r"\bottomrule\end{tabular}}")


def tab_floquet():
    def f(x):
        return r"$<10^{-4}$" if x < 1e-4 else f"{x:.4f}"
    rows = []
    for lab, r, e, T, mu0, muk in V["floquet"]:
        tau = rf"$T={T}$（一圈）" if T != "—" else "1"
        rows.append(rf"{lab} & {r:g} & {e:g} & {tau} & {f(mu0)} & {f(muk)}\\")
    return (r"\newcommand{\PamTabFloquet}{\begin{tabular}{@{}cccccc@{}}\toprule 態 & $\rho_0$ & $\bar\varepsilon$ & 經過時間 $\tau$ & 均勻擾動（$k=0$） & 最長波 $k=2\pi/L$\\\midrule"
            + "\n" + "\n".join(rows) + r"\bottomrule\end{tabular}}")


def tab_sage(sage):
    s = sage
    rows = [
        r"$g_r$、$g_i/g_r=\omega/2D_\theta$ & \texttt{real}、\texttt{imag}、\texttt{simplify\_full} & 符號相等 & " + ("通過" if s["homog"]["gi_over_gr_ok"] else "失敗") + r"\\",
        r"$\Omega=\omega(\tfrac32-\bar\varepsilon\rho_0/4D_\theta)$ & 同上 & 符號相等 & " + ("通過" if s["homog"]["Omega_ok"] else "失敗") + r"\\",
        r"$\operatorname{Im}(A^2/(2D_\theta-\mathrm i\omega))$ 的展開 & 同上 & 符號相等 & " + ("通過" if s["homog"]["F2_ok"] else "失敗") + r"\\",
        rf"表~\ref{{tab-hydro}} 的 $R^2,\Omega$ & \texttt{{subs}} & ({s['homog']['examples']['5'][0]:.2f}, {s['homog']['examples']['5'][1]:.2f}) 等 & 差 $<10^{{-12}}$\\",
        r"$\Delta(t)$ 滿足 $\dot\Delta=-2\varepsilon\sin\Delta$ & \texttt{diff}、\texttt{simplify\_full} & 符號（或數值）為 0 & " + ("通過" if s["kuramoto"]["ode_ok"] else "失敗") + r"\\",
        rf"$\Delta(0.5),\Delta(1)$（度） & \texttt{{n}} & {s['kuramoto']['deg_t05']:.4f}, {s['kuramoto']['deg_t1']:.4f} & 差 $<10^{{-9}}$\\",
    ]
    for K, (val, _) in s["adler"]["period"].items():
        if K == "0.2":
            continue
        rows.append(rf"週期 $K={K}$ & \texttt{{numerical\_integral}} & {val:.6f} & 差 $<10^{{-9}}$\\")
    rows.append(rf"四分之一拍的時間比例 & \texttt{{numerical\_integral}} & {s['adler']['quarter_frac_K02']:.6f} & 差 $<10^{{-9}}$\\")
    rows.append(rf"位障（$K={N['Kstuck']}\,\omega$） & 符號代入 & {s['adler']['barrier_K125']:.6f} & 差 $<10^{{-9}}$\\")
    rows.append(r"$\partial_{\theta_i}U=-U'(a)\,a\,\sigma'_i/(\sigma_i+\sigma_j)$ & \texttt{diff}、\texttt{simplify\_full} & 符號相等 & " + ("通過" if s["dthetaU"]["formula_ok"] else "失敗") + r"\\")
    rows.append(rf"$\partial_{{\theta_i}}U$ 的例子 & \texttt{{n}} & {s['dthetaU']['expanding']:.6f} & 差 $<10^{{-9}}$\\")
    return (r"\newcommand{\PamTabSage}{\begin{tabular}{@{}p{5.2cm}p{4.2cm}p{3.3cm}p{2.2cm}@{}}\toprule 量 & Sage 函數 & Sage 的結果 & 與本講義\\\midrule"
            + "\n" + "\n".join(rows) + r"\bottomrule\end{tabular}}")


# 論文引用值、參數與版面數字（不是算出來的結果）：內文可以直接寫
ALLOWED = {
    "1.3", "1.5", "1.8", "0.8", "1.4", "1.9", "0.5", "2.0", "0.9", "1.1", "1.2",    # 論文 Fig. 2、3 的密度與座標範圍
    "1.28", "2.2", "0.45", "0.15", "0.3", "1.18",                                   # 版面、pgfplots compat
    "10.9", "10.1103", "0.7", "0.6", "0.8",                                         # Sage 版本、DOI、盒子框線粗細
    "1.6", "1.7",                                                                   # 本系列模擬的密度（參數）
}
SIM = HERE / "simfigs.tex"      # make_simfigs.py 的 \PS 巨集


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sage = json.loads(SAGE.read_text(encoding="utf-8"))
    sec_p01()
    sec_p02(sage)
    sec_p03(sage)
    sec_p04(sage)
    sec_p05()
    sec_p06()
    sec_p07(sage)
    sec_p08()
    macros = "\n".join(rf"\newcommand{{\PN{k}}}{{{v}}}" for k, v in N.items())
    figs = [fig_sigma(), fig_U(), fig_kur(), fig_quad(), fig_wash(), fig_arrows(), fig_flower(), fig_yield(), fig_phase(),
            tab_adler(), tab_hydro(), tab_floquet(), tab_sage(sage)]
    OUT.write_text("% 由 make_figs.py 產生，請勿手改\n" + macros + "\n\n" + "\n\n".join(figs) + "\n", encoding="utf-8")
    msg = ""
    if TEX.exists():
        txt = re.sub(r"(?m)(?<!\\)%.*$", "", TEX.read_text(encoding="utf-8"))
        bad = sorted({m for m in re.findall(r"(?<![\w.])\d+\.\d+", txt) if m not in ALLOWED})
        assert not bad, f"pam_導讀.tex 有手打的小數（請改用 \\PN 巨集）：{bad}"
        used = set(re.findall(r"\\PN([A-Za-z]+)", txt))
        miss = sorted(used - set(N))
        assert not miss, f"pam_導讀.tex 用了不存在的巨集：{miss}"
        assert SIM.exists(), "找不到 simfigs.tex：請先跑 python make_simfigs.py"
        have = set(re.findall(r"\\newcommand\{\\PS([A-Za-z]+)\}", SIM.read_text(encoding="utf-8")))
        used_s = set(re.findall(r"\\PS([A-Za-z]+)", txt))
        miss = sorted(used_s - have)
        assert not miss, f"pam_導讀.tex 用了 simfigs.tex 沒有的巨集：{miss}"
        msg = (f"；pam_導讀.tex 用了 {len(used)} 個 \\PN 與 {len(used_s)} 個 \\PS 數字巨集"
               f"（simfigs.tex 共 {len(have)} 個），沒有手打的小數")
    print(f"數字檢查通過（{NCHK[0]} 項核對，{len(N)} 個巨集）；已寫出 {OUT.name}：{len(figs)} 張圖表{msg}")


if __name__ == "__main__":
    main()
