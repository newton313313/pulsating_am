"""
stage0_hydro.py —— 階段 0：流體均勻態的四區相圖（對照 Fig. 4(a)）與擬譜試跑（在 codes\\ 執行）

    python -X utf8 sims\\stage0_hydro.py map --omega 2 --c0 0.02 --n 8 --tag h1
    python -X utf8 sims\\stage0_hydro.py run --rho 1.4 --eb 8 --omega 2 --c0 0.02 --n 8 --tag h1 --t 200
"""
import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from utils import pam as P  # noqa: E402

OUT = HERE / "data" / "stage0"
COL = {"D": (0.3, 0.8, 0.9), "CW": (1.0, 0.65, 0.2), "CCW": (0.6, 0.9, 0.5), "A": (0.9, 0.5, 0.9)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["map", "run"])
    ap.add_argument("--tag", default="h")
    ap.add_argument("--omega", type=float, default=2.0)
    ap.add_argument("--c0", type=float, default=0.02)
    ap.add_argument("--n", type=float, default=8.0)
    ap.add_argument("--lam", type=float, default=0.05)
    ap.add_argument("--D", type=float, default=1.0)
    ap.add_argument("--noise", type=float, default=1.0)
    ap.add_argument("--rho", type=float, default=1.4)
    ap.add_argument("--eb", type=float, default=8.0)
    ap.add_argument("--t", type=float, default=200.0)
    ap.add_argument("--grid", type=int, default=128)
    ap.add_argument("--size", type=float, default=100.0)
    a = ap.parse_args()
    h = P.Hydro(omega=a.omega, c0=a.c0, n=a.n, lam=a.lam, D=a.D, noise=a.noise)
    OUT.mkdir(parents=True, exist_ok=True)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if a.mode == "map":
        rhos = np.linspace(0.5, 2.0, 121)
        ebs = np.linspace(0.05, 15, 121)
        img = np.zeros((len(ebs), len(rhos), 3))
        for i, eb in enumerate(ebs):
            for j, rho in enumerate(rhos):
                img[i, j] = COL[P.hydro_state(eb, rho, h)[0]]
        fig, ax = plt.subplots(figsize=(5, 4), dpi=110)
        ax.imshow(img, origin="lower", extent=[0.5, 2.0, 0, 15], aspect="auto")
        for k, cc in COL.items():
            ax.plot([], [], "s", color=cc, label=k)
        ax.legend(loc="upper right", fontsize=7)
        ax.set_xlabel("rho0")
        ax.set_ylabel("eps_bar")
        ax.set_title(f"{a.tag}: omega={a.omega} c0={a.c0} n={a.n} lam={a.lam}", fontsize=8)
        fig.tight_layout()
        fig.savefig(OUT / f"{a.tag}_map.png")
        print("寫出", OUT / f"{a.tag}_map.png")
    else:
        print("state:", P.hydro_state(a.eb, a.rho, h))
        o = P.hydro_run(a.eb, a.rho, h, n=a.grid, size=a.size, t_end=a.t, progress=True)
        A = o["A"][-1]
        nd = np.abs(P.defects(A)).sum()
        fig, ax = plt.subplots(1, 2, figsize=(8, 4), dpi=110)
        ax[0].imshow(np.abs(A), origin="lower", cmap="magma")
        ax[1].imshow(np.angle(A), origin="lower", cmap="twilight")
        ax[0].set_title(f"|A|  defects={nd}", fontsize=8)
        ax[1].set_title(f"psi  rho0={a.rho} eb={a.eb} t={a.t}  wall {o['wall']:.0f}s", fontsize=8)
        for x in ax:
            x.set_xticks([])
            x.set_yticks([])
        fig.tight_layout()
        fig.savefig(OUT / f"{a.tag}_run_rho{a.rho}_eb{a.eb}_D{a.D}_q{a.noise}.png")
        print("defects", nd, "wall", round(o["wall"], 1))


if __name__ == "__main__":
    main()
