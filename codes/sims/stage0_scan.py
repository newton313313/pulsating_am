"""
stage0_scan.py —— 階段 0 的參數試算（在 codes\\ 執行）

    python -X utf8 sims\\stage0_scan.py --tag s1 --rho 0.8 1.3 1.6 1.9 --eps 10 --N 1000 --periods 40 [--mu_th 10 --D_th 0.1 ...]

每個 (ρ0, ε) 從隨機相位跑 periods 圈，記錄後半段的 ⟨r⟩、⟨ν⟩、Var(ν)、φ 的振幅，存最後一幀的截圖。
結果：codes\\data\\stage0\\<tag>.txt（一行一點）與 <tag>_rho<ρ0>_eps<ε>.png。
"""
import argparse
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from utils import pam as P  # noqa: E402

OUT = HERE / "data" / "stage0"


def snapshot(o, p, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x, y, th = o["x"][-1], o["y"][-1], o["theta"][-1]
    L = o["L"]
    fig, ax = plt.subplots(figsize=(5, 5), dpi=110)
    s = (P.sigma(th, p) / L * 5 * 110 * 72 / 110) ** 2 * math.pi   # 大致按真實半徑
    ax.scatter(x, y, c=np.mod(th, 2 * np.pi), cmap="twilight", vmin=0, vmax=2 * np.pi, s=s, linewidths=0)
    ax.set_xlim(0, L)
    ax.set_ylim(0, L)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(title, fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--rho", type=float, nargs="+", default=[1.4])
    ap.add_argument("--eps", type=float, nargs="+", default=[10.0])
    ap.add_argument("--N", type=int, default=1000)
    ap.add_argument("--periods", type=float, default=40)
    ap.add_argument("--seed", type=int, default=1)
    for k, v in P.Params().__dict__.items():
        if k not in ("rho0", "eps"):
            ap.add_argument("--" + k, type=float, default=v)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    base = P.Params(**{k: getattr(a, k) for k in P.Params().__dict__ if k not in ("rho0", "eps")})
    log = OUT / f"{a.tag}.txt"
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"# {time.strftime('%Y-%m-%d %H:%M')} N={a.N} periods={a.periods} {base}\n")
        f.write("# rho0 eps  <r>  sd(r)  <nu>  Var(nu)  phi_mean phi_amp  wall_s\n")
    for rho in a.rho:
        for eps in a.eps:
            p = base.with_(rho0=rho, eps=eps)
            st = P.init_state(p, a.N, seed=a.seed, relax_steps=3000)
            T = a.periods * 2 * np.pi / p.omega
            o = P.run(p, st, t_end=T, sample_dt=T / 4, obs_dt=0.05, seed=a.seed + 1)
            h = len(o["r"]) // 2
            r, nu, phi = o["r"][h:], o["nu"][h:], o["phi"][h:]
            line = (f"{rho:5.2f} {eps:5.1f} {r.mean():.3f} {r.std():.3f} {nu.mean():.3f} {nu.var():.4f} "
                    f"{phi.mean():.4f} {(phi.max() - phi.min()) / 2:.4f} {o['wall']:.0f}")
            print(line, flush=True)
            with open(log, "a", encoding="utf-8") as f:
                f.write(line + "\n")
            snapshot(o, p, OUT / f"{a.tag}_rho{rho:.2f}_eps{eps:.0f}.png",
                     f"{a.tag} rho0={rho} eps={eps}  <r>={r.mean():.2f} <nu>={nu.mean():.2f}")
            np.savez_compressed(OUT / f"{a.tag}_rho{rho:.2f}_eps{eps:.0f}_ts.npz",
                                t=o["t_obs"], r=o["r"], nu=o["nu"], phi=o["phi"])


if __name__ == "__main__":
    main()
