"""
p05_scan.py —— P05 的相圖掃描（在 codes\\ 執行）

    python -X utf8 sims\\p05_scan.py                  掃全部格點（已做過的點跳過，可中斷後續跑）
    python -X utf8 sims\\p05_scan.py --only 1.7:10    只跑一點（ρ0:ε）
    python -X utf8 sims\\p05_scan.py --plot           只畫圖（讀 scan.txt）

格點：ρ0 = 0.8 1.0 1.2 1.4 1.5 1.6 1.7 1.8 1.9，ε = 1 2 3 5 8 10 14 20（共 72 點），對照論文 Fig. 2(a)（ρ0 0.8–1.9、ε 0–20）。
參數：pam.params(ρ0, ε)（本系列自訂值，見 notes\\plan.md §10.1），N = 4000，隨機相位起跑 40 圈，統計後半段。
先跑 ε = 10 那一列（P05「沿 ρ0 走一條路」要用），再跑其他列。

輸出（codes\\data\\p05\\，不進 git）：
  scan.txt                            一行一點：ρ0 ε ⟨r⟩ sd(r) ⟨ν⟩ Var(ν) φ均值 φ振幅 分類 dt wall
  rho<ρ0>_eps<ε>.npz                  t、r、nu、phi 時間序列＋最後一幀 x、y、theta（ε=10 那列另存最後 2 圈每圈 16 幀）
圖（進 git）：notes\\stage0\\p05_map.png（⟨r⟩、⟨ν⟩、Var(ν) 三張）。

分類（本系列自己的判準，寫進字幕前要再看截圖）：
  C 同步轉動：⟨r⟩>0.9 且 ⟨ν⟩>0.5     A 卡住：⟨r⟩>0.9 且 ⟨ν⟩<0.1
  D 無序：⟨r⟩<0.2                      W 圖樣／波：其餘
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

OUT = HERE / "data" / "p05"
FIG = HERE.parent / "notes" / "stage0" / "p05_map.png"
LOG = OUT / "scan.txt"
RHOS = [0.8, 1.0, 1.2, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9]
EPSS = [1, 2, 3, 5, 8, 10, 14, 20]
N = 4000
PERIODS = 40
SEED = 1
HEAD = "# rho0 eps  <r>  sd(r)  <nu>  Var(nu)  phi_mean phi_amp  cls  dt  wall_s\n"


def classify(r, nu):
    if r > 0.9:
        return "C" if nu > 0.5 else ("A" if nu < 0.1 else "W")
    return "D" if r < 0.2 else "W"


def done_points():
    if not LOG.exists():
        return set()
    s = set()
    for ln in LOG.read_text(encoding="utf-8").splitlines():
        if ln.strip() and not ln.startswith("#"):
            a = ln.split()
            s.add((round(float(a[0]), 2), round(float(a[1]), 1)))
    return s


def one(rho, eps):
    p = P.params(rho, float(eps))
    T = PERIODS * 2 * np.pi / p.omega
    keep = abs(eps - 10) < 1e-9
    for attempt in range(3):
        try:
            st = P.init_state(p, N, seed=SEED, relax_steps=3000)
            # 前 PERIODS-2 圈不存幀，最後 2 圈每圈 16 幀（ε=10）或只存最後一幀
            o1 = P.run(p, st, t_end=T - 2 * 2 * np.pi / p.omega, obs_dt=0.05, seed=SEED + 1, keep_frames=False)
            per = 2 * np.pi / p.omega
            o2 = P.run(p, st, t_end=2 * per, sample_dt=per / 16 if keep else 2 * per, obs_dt=0.05,
                       seed=SEED + 2, keep_frames=True)
            break
        except FloatingPointError as e:
            print(f"  {e}；dt 減半重跑", flush=True)
            p = p.with_(dt=p.dt / 2)
    else:
        raise RuntimeError(f"rho0={rho} eps={eps} 三次都發散")
    t = np.concatenate([o1["t_obs"], o2["t_obs"][1:]])
    r = np.concatenate([o1["r"], o2["r"][1:]])
    nu = np.concatenate([o1["nu"], o2["nu"][1:]])
    phi = np.concatenate([o1["phi"], o2["phi"][1:]])
    h = len(r) // 2
    rm, numean = r[h:].mean(), nu[h:].mean()
    cls = classify(rm, numean)
    wall = o1["wall"] + o2["wall"]
    line = (f"{rho:5.2f} {eps:5.1f} {rm:.3f} {r[h:].std():.3f} {numean:.3f} {nu[h:].var():.4f} "
            f"{phi[h:].mean():.4f} {(phi[h:].max() - phi[h:].min()) / 2:.4f}  {cls}  {p.dt:g}  {wall:.0f}")
    fr = slice(None) if keep else slice(-1, None)
    np.savez_compressed(OUT / f"rho{rho:.2f}_eps{eps:g}.npz", t=t.astype(np.float32), r=r.astype(np.float32),
                        nu=nu.astype(np.float32), phi=phi.astype(np.float32), L=o2["L"], dt=p.dt,
                        t_frame=o2["t_frame"][fr], x=o2["x"][fr], y=o2["y"][fr], theta=o2["theta"][fr])
    return line


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = [ln.split() for ln in LOG.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    a = np.array([[float(v) for v in x[:8]] for x in rows])
    cls = [x[8] for x in rows]
    plt.rcParams["font.family"] = "Microsoft YaHei"
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.3), dpi=110)
    marks = dict(C="o", A="s", W="D", D="^")
    for ax, col, name, cmap, vmax in [(axs[0], 2, r"$\langle r\rangle$", "plasma", 1), (axs[1], 4, r"$\langle\nu\rangle$", "viridis", 1),
                                       (axs[2], 5, r"Var($\nu$)", "magma", None)]:
        for m in marks:
            k = np.array([c == m for c in cls])
            if k.any():
                sc = ax.scatter(a[k, 0], a[k, 1], c=a[k, col], cmap=cmap, vmin=0, vmax=vmax or a[:, col].max(),
                                marker=marks[m], s=120, edgecolors="k", linewidths=0.4)
        fig.colorbar(sc, ax=ax, shrink=0.85)
        ax.set_title(name)
        ax.set_xlabel(r"密度 $\rho_0$")
        ax.set_ylabel(r"同步強度 $\varepsilon$")
        ax.set_xticks(RHOS)
        ax.set_yticks(EPSS)
    axs[0].text(0.01, -0.22, "○ 同步轉動 C   □ 卡住 A   ◇ 圖樣／波 W   △ 無序 D（N=4000，40 圈後半段）",
                transform=axs[0].transAxes, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG)
    print(FIG)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None, help="ρ0:ε …")
    ap.add_argument("--plot", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.plot:
        plot()
        return
    if not LOG.exists():
        LOG.write_text(f"# {time.strftime('%Y-%m-%d %H:%M')} N={N} periods={PERIODS} seed={SEED} "
                       f"{P.params(1.4)}\n" + HEAD, encoding="utf-8")
    if a.only:
        pts = [(float(s.split(":")[0]), float(s.split(":")[1])) for s in a.only]
    else:
        pts = [(r, 10) for r in RHOS] + [(r, e) for e in EPSS if e != 10 for r in RHOS]
    done = done_points()
    t0 = time.time()
    for i, (rho, eps) in enumerate(pts):
        if (round(rho, 2), round(float(eps), 1)) in done:
            continue
        line = one(rho, eps)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print(f"[{i + 1}/{len(pts)} {time.time() - t0:6.0f} s] {line}", flush=True)
    plot()


if __name__ == "__main__":
    main()
