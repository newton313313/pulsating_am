"""
pam.py —— pulsating_am 的數學模組（Zhang & Fodor, PRL 131, 238302, 2023）

（在 codes\\ 底下 import：from utils import pam as P）

第一部分：粒子模擬（式 (1)–(3)），numba 加速，週期邊界、cell list、Euler–Maruyama。
    p = P.Params(rho0=1.4, eps=10.0)
    st = P.init_state(p, N=4000, seed=1)
    out = P.run(p, st, t_end=200.0, sample_dt=0.5, seed=2)   # out["theta"]、out["x"]、out["y"]（每 sample_dt 一幀）、out["phi"]、out["r"]、out["nu"]

論文沒有給模擬參數：Params 的預設值是**本系列自訂**（階段 0 試算決定，見 notes\\plan.md §10 與交接說明）。

    python -X utf8 utils\\pam.py --check      自我測試（cell list 對暴力法、時間步長、解析式）
"""
from __future__ import annotations

import math
import sys
import time
from dataclasses import dataclass, replace

import numpy as np
from numba import njit, prange


# ====================================================================== 參數

@dataclass(frozen=True)
class Params:
    """全部自訂（論文沒給；階段 0 於 2026-11-17 定案）。長度單位：讓 ρ0 π σ0² = 0.9 落在 ρ0 ≈ 1.4。
    ε = 10 時：ρ0 ≤ 1.6 同步轉動、1.7–1.8 波與缺陷、1.9 卡住（N = 4000–16000）。用 params() 取，會依密度選 dt。"""
    rho0: float = 1.4        # 數密度 N / L²
    eps: float = 10.0        # 同步強度 ε
    sigma0: float = 0.45     # 最大半徑 σ0（接觸條件 r < σi + σj）
    lam: float = 0.05        # 脈動振幅 λ
    U0: float = 1.0          # 排斥強度
    mu: float = 0.1          # 位置移動率 μ（1.0 時高密度的排斥太硬，dt = 1e-3 會發散）
    mu_th: float = 0.7       # 相位移動率 μθ（1.5 時 ρ0 = 1.6 就卡住；0.7 讓卡住落在 ρ0 ≈ 1.9）
    D: float = 0.05          # 位置擴散係數（= 0 時低密度粒子碰不到彼此、不會同步）
    D_th: float = 0.1        # 相位擴散係數 Dθ
    omega: float = 1.0       # 驅動 ω
    dt: float = 2e-3         # 時間步長（μ = 0.1 時 2e-3、1e-3、5e-4 的平均量一致）

    def with_(self, **kw):
        return replace(self, **kw)


def params(rho0, eps=10.0, **kw):
    """依密度選 dt：ρ0 ≥ 1.65 時重疊深、排斥硬，用 1e-3（2e-3 會發散）。"""
    kw.setdefault("dt", 1e-3 if rho0 >= 1.65 else 2e-3)
    return Params(rho0=rho0, eps=eps, **kw)


def sigma(theta, p):
    """式 (2)：σ(θ) = σ0 (1 + λ sin θ)/(1 + λ)。"""
    return p.sigma0 * (1.0 + p.lam * np.sin(theta)) / (1.0 + p.lam)


def U(a, U0=1.0):
    """排斥位能 U(a) = U0 (a^-12 − 2 a^-6)（a < 1），否則 0。"""
    a = np.asarray(a, float)
    return np.where(a < 1.0, U0 * (a ** -12 - 2.0 * a ** -6), 0.0)


def dU(a, U0=1.0):
    """U'(a) = 12 U0 (a^-7 − a^-13)（a < 1；在 a = 1 連續地降到 0）。"""
    a = np.asarray(a, float)
    return np.where(a < 1.0, 12.0 * U0 * (a ** -7 - a ** -13), 0.0)


# ====================================================================== numba 核心

@njit(cache=True)
def _build_cells(x, y, L, nc, head, nxt):
    for c in range(nc * nc):
        head[c] = -1
    for i in range(x.shape[0]):
        cx = int(x[i] / L * nc) % nc
        cy = int(y[i] / L * nc) % nc
        c = cx * nc + cy
        nxt[i] = head[c]
        head[c] = i


@njit(parallel=True, fastmath=True, cache=True)
def _rates(x, y, th, L, nc, head, nxt, sig0, lam, U0, mu, mu_th, eps, omega, vx, vy, vth):
    """確定性的速度：vx, vy = −μ Σ ∂r U；vth = ω − Σ [ε sin(θi−θj) + μθ ∂θi U]。"""
    n = x.shape[0]
    for i in prange(n):
        si = sig0 * (1.0 + lam * math.sin(th[i])) / (1.0 + lam)
        dsi = sig0 * lam * math.cos(th[i]) / (1.0 + lam)
        cx = int(x[i] / L * nc) % nc
        cy = int(y[i] / L * nc) % nc
        ax = 0.0
        ay = 0.0
        at = 0.0
        for ddx in range(-1, 2):
            for ddy in range(-1, 2):
                c = ((cx + ddx) % nc) * nc + (cy + ddy) % nc
                j = head[c]
                while j != -1:
                    if j != i:
                        dx = x[i] - x[j]
                        dx -= L * math.floor(dx / L + 0.5)
                        dy = y[i] - y[j]
                        dy -= L * math.floor(dy / L + 0.5)
                        sj = sig0 * (1.0 + lam * math.sin(th[j])) / (1.0 + lam)
                        s = si + sj
                        r2 = dx * dx + dy * dy
                        if r2 < s * s:
                            r = math.sqrt(r2)
                            a = r / s
                            a6 = 1.0 / (a * a * a * a * a * a)
                            du = 12.0 * U0 * (a6 / a - a6 * a6 / a)        # U'(a) < 0
                            ax -= mu * du * dx / (r * s)
                            ay -= mu * du * dy / (r * s)
                            dthU = -du * a * dsi / s                       # ∂θi U
                            at -= eps * math.sin(th[i] - th[j]) + mu_th * dthU
                    j = nxt[j]
        vx[i] = ax
        vy[i] = ay
        vth[i] = omega + at


@njit(cache=True)
def _seed(s):
    np.random.seed(s)


@njit(cache=True)
def _noise_step(x, y, th, vx, vy, vth, dt, sx, sth, L):
    for i in range(x.shape[0]):
        x[i] += dt * vx[i] + sx * np.random.standard_normal()
        y[i] += dt * vy[i] + sx * np.random.standard_normal()
        th[i] += dt * vth[i] + sth * np.random.standard_normal()
        x[i] -= L * math.floor(x[i] / L)
        y[i] -= L * math.floor(y[i] / L)


@njit(cache=True)
def _observe(th, vth, L, sig0, lam, omega):
    n = th.shape[0]
    phi = 0.0
    c = 0.0
    s = 0.0
    nu = 0.0
    for i in range(n):
        si = sig0 * (1.0 + lam * math.sin(th[i])) / (1.0 + lam)
        phi += si * si
        c += math.cos(th[i])
        s += math.sin(th[i])
        nu += vth[i]
    return math.pi * phi / (L * L), math.sqrt(c * c + s * s) / n, nu / (n * omega)


# ====================================================================== Python 介面

class State:
    def __init__(self, x, y, th, L):
        self.x = np.ascontiguousarray(x, np.float64)
        self.y = np.ascontiguousarray(y, np.float64)
        self.th = np.ascontiguousarray(th, np.float64)
        self.L = float(L)
        self.t = 0.0
        self.ids = np.arange(self.x.shape[0])

    @property
    def N(self):
        return self.x.shape[0]

    def copy(self):
        s = State(self.x.copy(), self.y.copy(), self.th.copy(), self.L)
        s.t = self.t
        s.ids = self.ids.copy()
        return s


def _ncell(p, L):
    nc = int(L / (2.0 * p.sigma0))
    if nc < 3:
        raise ValueError("盒子太小（cell list 至少要 3×3 格）")
    return nc


def rates(p, st):
    """確定性速度（vx, vy, vθ）。"""
    nc = _ncell(p, st.L)
    head = np.empty(nc * nc, np.int64)
    nxt = np.empty(st.N, np.int64)
    _build_cells(st.x, st.y, st.L, nc, head, nxt)
    vx = np.empty(st.N)
    vy = np.empty(st.N)
    vth = np.empty(st.N)
    _rates(st.x, st.y, st.th, st.L, nc, head, nxt, p.sigma0, p.lam, p.U0, p.mu, p.mu_th, p.eps, p.omega, vx, vy, vth)
    return vx, vy, vth


def rates_brute(p, st):
    """暴力 O(N²)（numpy）：核對用。"""
    x, y, th, L = st.x, st.y, st.th, st.L
    dx = x[:, None] - x[None, :]
    dy = y[:, None] - y[None, :]
    dx -= L * np.floor(dx / L + 0.5)
    dy -= L * np.floor(dy / L + 0.5)
    s = sigma(th, p)
    S = s[:, None] + s[None, :]
    r = np.hypot(dx, dy)
    np.fill_diagonal(r, np.inf)
    a = r / S
    du = dU(a, p.U0)
    with np.errstate(invalid="ignore", divide="ignore"):
        fx = np.where(a < 1, -p.mu * du * dx / (r * S), 0.0).sum(1)
        fy = np.where(a < 1, -p.mu * du * dy / (r * S), 0.0).sum(1)
    dsi = p.sigma0 * p.lam * np.cos(th) / (1 + p.lam)
    with np.errstate(invalid="ignore"):
        dthU = np.where(a < 1, -du * a * dsi[:, None] / S, 0.0)
    sync = np.where(a < 1, p.eps * np.sin(th[:, None] - th[None, :]), 0.0)
    return fx, fy, p.omega - (sync + p.mu_th * dthU).sum(1)


def init_state(p, N, seed=0, theta=None, relax_steps=3000):
    """隨機位置 → 只用排斥、限制步幅地鬆弛（去掉大重疊）；相位預設隨機（或給 theta(x, y) 函數）。"""
    rng = np.random.default_rng(seed)
    L = math.sqrt(N / p.rho0)
    x = rng.uniform(0, L, N)
    y = rng.uniform(0, L, N)
    th0 = rng.uniform(0, 2 * np.pi, N)
    st = State(x, y, np.full(N, np.pi / 2), L)            # 鬆弛時大家都是最大尺寸
    q = p.with_(eps=0.0, mu_th=0.0, omega=0.0, mu=1.0)     # 鬆弛用 μ = 1（和模擬的 μ 無關）
    for _ in range(relax_steps):
        vx, vy, _ = rates(q, st)
        sp = np.hypot(vx, vy)
        k = np.minimum(1.0, 0.01 / np.maximum(sp * 0.01, 1e-12))   # 每步最多走 0.01
        st.x = (st.x + 0.01 * vx * k) % L
        st.y = (st.y + 0.01 * vy * k) % L
    st.th = np.ascontiguousarray(theta(st.x, st.y) if theta is not None else th0, np.float64)
    st.min_a = min_gap(p, st)
    return st


def min_gap(p, st):
    """最近一對的 a = r/(σi+σj)（鬆弛後應該 > 0.8，否則一開始的力太大）。"""
    nc = _ncell(p, st.L)
    head = np.empty(nc * nc, np.int64)
    nxt = np.empty(st.N, np.int64)
    _build_cells(st.x, st.y, st.L, nc, head, nxt)
    return _min_a(st.x, st.y, st.th, st.L, nc, head, nxt, p.sigma0, p.lam)


@njit(cache=True)
def _min_a(x, y, th, L, nc, head, nxt, sig0, lam):
    best = 1e9
    for i in range(x.shape[0]):
        si = sig0 * (1.0 + lam * math.sin(th[i])) / (1.0 + lam)
        cx = int(x[i] / L * nc) % nc
        cy = int(y[i] / L * nc) % nc
        for ddx in range(-1, 2):
            for ddy in range(-1, 2):
                c = ((cx + ddx) % nc) * nc + (cy + ddy) % nc
                j = head[c]
                while j != -1:
                    if j > i:
                        dx = x[i] - x[j]
                        dx -= L * math.floor(dx / L + 0.5)
                        dy = y[i] - y[j]
                        dy -= L * math.floor(dy / L + 0.5)
                        sj = sig0 * (1.0 + lam * math.sin(th[j])) / (1.0 + lam)
                        a = math.sqrt(dx * dx + dy * dy) / (si + sj)
                        if a < best:
                            best = a
                    j = nxt[j]
    return best


def run(p, st, t_end, sample_dt=0.5, obs_dt=0.05, seed=1, keep_frames=True, progress=False):
    """從 st 積分到 st.t + t_end（st 會被更新）。回傳 dict：
    t_obs、phi、r、nu（每 obs_dt）；t_frame、x、y、theta（每 sample_dt，float32；keep_frames=False 時不存）。"""
    nc = _ncell(p, st.L)
    head = np.empty(nc * nc, np.int64)
    nxt = np.empty(st.N, np.int64)
    vx = np.empty(st.N)
    vy = np.empty(st.N)
    vth = np.empty(st.N)
    _seed(int(seed))
    n_steps = int(round(t_end / p.dt))
    k_obs = max(1, int(round(obs_dt / p.dt)))
    k_frame = max(k_obs, int(round(sample_dt / p.dt)) // k_obs * k_obs)
    sx = math.sqrt(2 * p.D * p.dt)
    sth = math.sqrt(2 * p.D_th * p.dt)
    args = (st.L, nc, head, nxt, p.sigma0, p.lam, p.U0, p.mu, p.mu_th, p.eps, p.omega, vx, vy, vth, p.dt, sx, sth)
    T, PHI, R, NU = [], [], [], []
    TF, X, Y, TH = [], [], [], []
    t0 = time.time()
    k = 0
    while True:
        if k % (50 * k_obs) == 0:                       # 依格子排序，記憶體存取連續（粒子編號不影響物理）
            _sort_by_cell(st, nc)
        _build_cells(st.x, st.y, st.L, nc, head, nxt)
        _rates(st.x, st.y, st.th, st.L, nc, head, nxt, p.sigma0, p.lam, p.U0, p.mu, p.mu_th, p.eps, p.omega,
               vx, vy, vth)
        f, r, nu = _observe(st.th, vth, st.L, p.sigma0, p.lam, p.omega)
        if not math.isfinite(f + nu):
            raise FloatingPointError(f"模擬發散（t = {st.t:.3f}）：dt 太大或 μ、U0 太大")
        T.append(st.t)
        PHI.append(f)
        R.append(r)
        NU.append(nu)
        if keep_frames and k % k_frame == 0:
            o = np.argsort(st.ids)                      # 存檔時按原本的編號
            TF.append(st.t)
            X.append(st.x[o].astype(np.float32))
            Y.append(st.y[o].astype(np.float32))
            TH.append(st.th[o].astype(np.float32))
        if k >= n_steps:
            break
        m = min(k_obs, n_steps - k)
        _chunk(st.x, st.y, st.th, *args, m)
        k += m
        st.t += m * p.dt
        if progress and (k // k_obs) % max(1, (n_steps // k_obs) // 10) == 0:
            print(f"  {100 * k / n_steps:5.1f}%  {time.time() - t0:7.1f} s", flush=True)
    out = dict(t_obs=np.array(T), phi=np.array(PHI), r=np.array(R), nu=np.array(NU), L=st.L,
               wall=time.time() - t0, steps=n_steps)
    if keep_frames:
        out.update(t_frame=np.array(TF), x=np.array(X), y=np.array(Y), theta=np.array(TH))
    return out


def _sort_by_cell(st, nc):
    cx = (st.x / st.L * nc).astype(np.int64) % nc
    cy = (st.y / st.L * nc).astype(np.int64) % nc
    o = np.argsort(cx * nc + cy, kind="stable")
    st.x, st.y, st.th, st.ids = (np.ascontiguousarray(a[o]) for a in (st.x, st.y, st.th, st.ids))


@njit(cache=True)
def _chunk(x, y, th, L, nc, head, nxt, sig0, lam, U0, mu, mu_th, eps, omega, vx, vy, vth, dt, sx, sth, m):
    for _ in range(m):
        _build_cells(x, y, L, nc, head, nxt)
        _rates(x, y, th, L, nc, head, nxt, sig0, lam, U0, mu, mu_th, eps, omega, vx, vy, vth)
        _noise_step(x, y, th, vx, vy, vth, dt, sx, sth, L)


# ====================================================================== 解析式（小例子）

def kuramoto_pair(delta0, eps, t):
    """只看同步項的兩顆：Δ' = −2ε sin Δ，Δ(t) = 2 arctan[tan(Δ0/2) e^{−2εt}]。"""
    return 2.0 * np.arctan(np.tan(delta0 / 2.0) * np.exp(-2.0 * eps * np.asarray(t, float)))


def adler_period(omega, K):
    """θ' = ω − K cos θ 的週期 2π/√(ω² − K²)（K < ω）；K ≥ ω 時卡住，回傳 inf。"""
    return 2 * np.pi / math.sqrt(omega ** 2 - K ** 2) if K < omega else math.inf


def hydro_homog(eb, rho0, D_th, omega):
    """式 (7) 的均勻解（c = 0）：回傳 (R², Ω)；無序時 R² = 0、Ω = ω。"""
    alpha = eb * rho0 / 2 - D_th
    if alpha <= 0:
        return 0.0, omega
    gr = eb ** 2 * 2 * D_th / (4 * (4 * D_th ** 2 + omega ** 2))
    return alpha / gr, omega * (1.5 - eb * rho0 / (4 * D_th))


# ====================================================================== 流體力學（式 (7)）

@dataclass(frozen=True)
class Hydro:
    """式 (7) 的參數（本系列自訂；D_th = 1 讓有序線 ε̄ρ0 = 2、CW/CCW 線 ε̄ρ0 = 6 和 Fig. 4(a) 的位置相近）。"""
    D_th: float = 1.0
    omega: float = 2.0
    lam: float = 0.05
    D: float = 10.0          # 流體的擴散係數（1 時網格尺度的雜訊太粗）
    c0: float = 0.0025       # c = c0 ρ0^n（c0、n 讓 A 區的邊界和 Fig. 4(a) 相近）
    n: float = 20.0
    noise: float = 0.3       # 噪音強度的倍數（論文的 √(ρ0 Dθ) 再乘上它；本系列自訂）

    def c(self, rho0):
        return self.c0 * rho0 ** self.n

    def with_(self, **kw):
        return replace(self, **kw)


def hydro_F(psi, R, eb, h):
    """均勻解的 ψ 方程 ψ' = Ω − c F(ψ) 裡的 F。"""
    kappa = eb * h.lam / (4 * (4 * h.D_th ** 2 + h.omega ** 2))
    return R * np.cos(psi) + kappa * R ** 2 * (2 * h.D_th * np.sin(2 * psi) + h.omega * np.cos(2 * psi))


def hydro_state(eb, rho0, h, npsi=721):
    """均勻態的分類：'D'（無序）、'A'（arrested）、'CW'、'CCW'；回傳 (類別, R, 平均轉速)。"""
    R2, Om = hydro_homog(eb, rho0, h.D_th, h.omega)
    if R2 <= 0:
        return "D", 0.0, h.omega
    R = math.sqrt(R2)
    c = h.c(rho0)
    psi = np.linspace(0, 2 * np.pi, npsi)
    v = Om - c * hydro_F(psi, R, eb, h)
    if v.min() <= 0 <= v.max():
        return "A", R, 0.0
    # 平均轉速 = 2π / ∫ dψ / ψ'
    period = getattr(np, "trapezoid", getattr(np, "trapz", None))(1.0 / v, psi)   # numpy 2.x 改名 trapezoid
    w = 2 * np.pi / period
    return ("CW" if w > 0 else "CCW"), R, w


def hydro_rhs_homog(t, y, eb, rho0, h):
    """均勻（無梯度、無噪音）的式 (7)，給 solve_ivp 核對 hydro_state。"""
    A = y[0] + 1j * y[1]
    q = 2 * h.D_th - 1j * h.omega
    dA = (eb * rho0 / 2 - h.D_th + 1j * h.omega) * A - eb ** 2 * A * abs(A) ** 2 / (4 * q) \
        - 1j * h.c(rho0) * A * (A.real + eb * h.lam / 4 * (A * A / q).imag)
    return [dA.real, dA.imag]


def hydro_run(eb, rho0, h, n=128, size=100.0, t_end=200.0, dt=0.01, noise=True, seed=0,
              frame_dt=0.5, A0=None, progress=False):
    """二維週期盒子上的式 (7)：擬譜法，線性部分（α + iω − D k²）用積分因子精確處理，非線性與噪音用 Euler。
    噪音 √(ρ0 Dθ) Λ：Λ 取複數白噪音（實部、虛部各自獨立、單位強度；本系列自訂的離散化）。
    回傳 dict：t、A（每 frame_dt 一幀，complex64，形狀 (幀, n, n)）。"""
    rng = np.random.default_rng(seed)
    dx = size / n
    k = 2 * np.pi * np.fft.fftfreq(n, d=dx)
    k2 = k[:, None] ** 2 + k[None, :] ** 2
    alpha = eb * rho0 / 2 - h.D_th
    lin = alpha + 1j * h.omega - h.D * k2
    E = np.exp(lin * dt)
    q = 2 * h.D_th - 1j * h.omega
    g = eb ** 2 / (4 * q)
    c = h.c(rho0)
    kap = eb * h.lam / 4
    amp = h.noise * math.sqrt(rho0 * h.D_th * dt) / dx if noise else 0.0
    A = (A0.copy() if A0 is not None else 0.01 * (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))))
    A = A.astype(np.complex128)
    nsteps = int(round(t_end / dt))
    kf = max(1, int(round(frame_dt / dt)))
    T, F = [], []
    # 去混疊：2/3 規則
    kmax = np.abs(k).max()
    mask = ((np.abs(k)[:, None] < 2 / 3 * kmax) & (np.abs(k)[None, :] < 2 / 3 * kmax))
    t0 = time.time()
    for s in range(nsteps + 1):
        if s % kf == 0:
            T.append(s * dt)
            F.append(A.astype(np.complex64))
        if s == nsteps:
            break
        N = -g * A * (A.real ** 2 + A.imag ** 2) - 1j * c * A * (A.real + kap * (A * A / q).imag)
        if amp:
            N = N + amp / dt * (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))) / math.sqrt(2)
        Ah = np.fft.fft2(A)
        Nh = np.fft.fft2(N) * mask
        A = np.fft.ifft2(E * (Ah + dt * Nh))
        if progress and s % (nsteps // 10 or 1) == 0:
            print(f"  hydro {100 * s / nsteps:5.1f}%  {time.time() - t0:6.1f} s", flush=True)
    return dict(t=np.array(T), A=np.array(F), size=size, wall=time.time() - t0)


def defects(A):
    """相位場的缺陷：每個格點方塊繞一圈的相位變化 / 2π（+1、−1、0）。週期邊界。"""
    psi = np.angle(A)

    def w(d):
        return (d + np.pi) % (2 * np.pi) - np.pi
    a = psi
    b = np.roll(psi, -1, axis=1)
    c = np.roll(np.roll(psi, -1, axis=1), -1, axis=0)
    d = np.roll(psi, -1, axis=0)
    tot = w(b - a) + w(c - b) + w(d - c) + w(a - d)
    return np.rint(tot / (2 * np.pi)).astype(int)


def particle_field(x, y, theta, L, cell=2.0):
    """粒子 → 粗粒化相位場 A = 每格 Σ e^{iθ}（格寬約 cell，週期邊界）。空格補 0（defects 會當成相位 0）。"""
    ng = max(4, int(L / cell))
    ix = (np.asarray(x) / L * ng).astype(int) % ng
    iy = (np.asarray(y) / L * ng).astype(int) % ng
    A = np.zeros((ng, ng), complex)
    np.add.at(A, (iy, ix), np.exp(1j * np.asarray(theta, float)))
    return A


def particle_defects(x, y, theta, L, cell=2.0):
    """粒子畫面裡的缺陷：粗粒化後 defects() 的 +1、−1 個數（低密度、無序時雜訊也會算成缺陷，只在有序背景裡可靠）。"""
    q = defects(particle_field(x, y, theta, L, cell))
    return int((q > 0).sum()), int((q < 0).sum())


# ====================================================================== 自我測試

def check():
    p = Params(rho0=1.6, eps=3.0)
    st = init_state(p, 300, seed=3, relax_steps=200)
    st.th = np.random.default_rng(4).uniform(0, 2 * np.pi, st.N)
    a = rates(p, st)
    b = rates_brute(p, st)
    for u, v, name in zip(a, b, ["vx", "vy", "vθ"]):
        err = np.max(np.abs(u - v)) / (np.max(np.abs(v)) + 1e-12)
        assert err < 1e-10, (name, err)
    # ∂θU 的有限差分核對：兩顆粒子
    q = Params(lam=0.2)
    th1, th2, r = 0.7, 2.0, 0.8
    def pairU(t1):
        s = sigma(np.array([t1, th2]), q)
        return float(U(r / s.sum()))
    h = 1e-6
    num = (pairU(th1 + h) - pairU(th1 - h)) / (2 * h)
    s1, s2 = sigma(th1, q), sigma(th2, q)
    S = s1 + s2
    ana = float(-dU(r / S) * (r / S) * q.sigma0 * q.lam * math.cos(th1) / (1 + q.lam) / S)
    assert abs(num - ana) < 1e-6 * max(1, abs(ana)), (num, ana)
    assert abs(math.degrees(kuramoto_pair(2 * np.pi / 3, 1.0, 0.5)) - 65.0) < 0.05
    assert abs(adler_period(1.0, 0.9) - 14.415) < 1e-3
    R2, Om = hydro_homog(8.0, 1.0, 1.0, 2.0)
    assert abs(R2 - 0.75) < 1e-12 and abs(Om + 1.0) < 1e-12
    # 均勻態分類 hydro_state 對照直接積分式 (7)（無梯度、無噪音）
    from scipy.integrate import solve_ivp
    h = Hydro()
    for eb, rho in [(8, 0.8), (3, 0.8), (8, 1.6), (6, 1.2), (1, 1.0)]:
        kind, R, w = hydro_state(eb, rho, h)
        sol = solve_ivp(hydro_rhs_homog, [0, 300], [0.3, 0.1], args=(eb, rho, h), rtol=1e-9, atol=1e-11,
                        dense_output=True)
        tt = np.linspace(200, 300, 20001)
        Y = sol.sol(tt)
        psi = np.unwrap(np.arctan2(Y[1], Y[0]))
        wn = (psi[-1] - psi[0]) / 100
        Rn = np.hypot(Y[0], Y[1]).mean()
        if kind == "D":
            assert Rn < 1e-3, (eb, rho, Rn)
        elif kind == "A":
            assert abs(wn) < 1e-3, (eb, rho, wn)
        else:
            assert abs(wn - w) < 0.02 * abs(w) + 1e-3 and abs(Rn - R) < 0.02, (eb, rho, kind, w, wn, R, Rn)
    # 粒子缺陷：平面波 0 個；一對 ±1 螺旋各 1 個
    rng = np.random.default_rng(5)
    Lb = 40.0
    xs, ys = rng.uniform(0, Lb, (2, 6000))
    assert particle_defects(xs, ys, 2 * np.pi * 2 * xs / Lb, Lb) == (0, 0)
    thp = np.arctan2(ys - Lb / 2, xs - Lb / 4) - np.arctan2(ys - Lb / 2, xs - 3 * Lb / 4)
    assert particle_defects(xs, ys, thp, Lb) == (1, 1), particle_defects(xs, ys, thp, Lb)
    print("pam.check 通過：cell list = 暴力法（相對誤差 < 1e-10）、∂θU 有限差分、Kuramoto、Adler、均勻解、粒子缺陷")


if __name__ == "__main__":
    check()
