"""
stage0_waves.py —— 階段 0：四種波的試驗（在 codes\\ 執行）

    python -X utf8 sims\\stage0_waves.py --tag w1 --init planar --rho 1.5 --N 4000 --periods 60 [--mu_th 1 ...]

--init：random（隨機相位）、planar（θ = 2π m x / L）、spiral（θ = ±atan2 繞盒子中心；週期盒子裡放一對 ±1）、
        target（θ = −k |r − r0|，同心圓）、sync（全部同相，加一點雜訊）。
輸出 codes\\data\\stage0\\<tag>_sheet.png：4 個時刻的粒子畫面（pam_raster）＋ r(t)、ν(t)、φ(t)；<tag>.npz 存最後一幀。
"""
import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from utils import pam as P  # noqa: E402
from utils import pam_raster as PR  # noqa: E402

OUT = HERE / "data" / "stage0"


def init_theta(kind, L, m=1, k=None, seed=0):
    rng = np.random.default_rng(seed)
    c = L / 2
    if kind == "random":
        return None
    if kind == "planar":
        return lambda x, y: 2 * np.pi * m * x / L
    if kind == "spiral":                    # 一對 ±1（週期邊界下總荷為 0）
        return lambda x, y: (np.arctan2(y - c, x - L / 4) - np.arctan2(y - c, x - 3 * L / 4))
    if kind == "spiral1":                   # 一個 +1（邊界上會有補償的扭曲）
        return lambda x, y: np.arctan2(y - c, x - c)
    if kind == "target":
        kk = k if k is not None else 2 * np.pi / (L / 4)
        return lambda x, y: -kk * np.hypot(((x - c + L / 2) % L) - L / 2, ((y - c + L / 2) % L) - L / 2)
    if kind == "sync":
        return lambda x, y: 0.1 * rng.standard_normal(x.shape)
    raise ValueError(kind)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--init", default="random")
    ap.add_argument("--m", type=int, default=1)
    ap.add_argument("--rho", type=float, default=1.5)
    ap.add_argument("--eps", type=float, default=10.0)
    ap.add_argument("--N", type=int, default=4000)
    ap.add_argument("--periods", type=float, default=60)
    ap.add_argument("--seed", type=int, default=1)
    for k, v in P.Params().__dict__.items():
        if k not in ("rho0", "eps"):
            ap.add_argument("--" + k, type=float, default=v)
    a = ap.parse_args()
    p = P.Params(rho0=a.rho, eps=a.eps,
                 **{k: getattr(a, k) for k in P.Params().__dict__ if k not in ("rho0", "eps")})
    L = np.sqrt(a.N / a.rho)
    st = P.init_state(p, a.N, seed=a.seed, relax_steps=3000, theta=init_theta(a.init, L, m=a.m, seed=a.seed))
    T = a.periods * 2 * np.pi / p.omega
    o = P.run(p, st, t_end=T, sample_dt=T / 3, obs_dt=0.05, seed=a.seed + 1)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(12, 6), dpi=100)
    for i in range(4):
        ax = fig.add_axes([0.01 + 0.245 * i, 0.38, 0.235, 0.6])
        th = o["theta"][i]
        im = PR.particles(o["x"][i], o["y"][i], th, o["L"], P.sigma(th, p), size=360, ss=1)
        ax.imshow(im)
        ax.set_axis_off()
        ax.set_title(f"t = {o['t_frame'][i] * p.omega / (2 * np.pi):.0f} periods", fontsize=8)
    ax = fig.add_axes([0.05, 0.06, 0.9, 0.27])
    tp = o["t_obs"] * p.omega / (2 * np.pi)
    ax.plot(tp, o["r"], label="r", lw=0.8)
    ax.plot(tp, o["nu"], label="nu", lw=0.5)
    ax.plot(tp, o["phi"] / o["phi"].mean(), label="phi/<phi>", lw=0.5)
    ax.legend(fontsize=7, loc="upper right")
    ax.set_xlabel("periods")
    h = len(o["r"]) // 2
    ax.set_title(f"{a.tag}: init={a.init} rho0={a.rho} eps={a.eps} N={a.N} mu_th={p.mu_th} D={p.D} D_th={p.D_th}  "
                 f"<r>={o['r'][h:].mean():.2f} <nu>={o['nu'][h:].mean():.2f}  wall {o['wall']:.0f}s", fontsize=8)
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{a.tag}_sheet.png")
    np.savez_compressed(OUT / f"{a.tag}.npz", x=o["x"][-1], y=o["y"][-1], theta=o["theta"][-1], L=o["L"],
                        t=o["t_obs"], r=o["r"], nu=o["nu"], phi=o["phi"])
    print(f"{a.tag} <r>={o['r'][h:].mean():.3f} <nu>={o['nu'][h:].mean():.3f} wall {o['wall']:.0f}s")


if __name__ == "__main__":
    main()
