"""
production.py —— 場景要用的模擬數據（正式版，在 codes\\ 執行）

    python -X utf8 sims\\production.py              跑全部（輸出已存在的跳過，可中斷後續跑）
    python -X utf8 sims\\production.py p06_turb      只跑指定的
    python -X utf8 sims\\production.py --list        列出所有工作
    python -X utf8 sims\\production.py --test        每個工作縮小（N/8、3 圈），輸出到 data\\prod_test\\

階段 0（stage0_*.py）只存最後一幀；這裡存場景要的幀序列。參數沿用 pam.params()（本系列自訂，notes\\plan.md §10.1）。

輸出 codes\\data\\prod\\（不進 git，但要保留——以後的場景、導讀都讀這裡）：
  粒子：<name>.npz
    t、r、nu、phi           每 0.05 的時間序列
    t_frame、x、y、theta    幀（float32；theta 未取模）：前段每 1/4 圈一幀（稀疏，數缺陷用），最後 dense 圈每圈 24 幀（場景換幀用）
    L、dt、N、rho0、eps、mu_th、init、seed
  磁滯：hyst_rho<ρ0>.npz      eps、up_r（每個 ε 的 r 序列，ε 由小到大、狀態接續）、down_r（由大到小）
  流體：p07_map.npz           rho、eb、label（0 D、1 CW、2 CCW、3 A）
        p08_hydro.npz         t、A（complex64 幀）、ndef（每幀缺陷數）、參數
  prod.txt                  每個工作一行摘要；<name>.png 快速檢查用的截圖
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
from utils import pam_raster as PR  # noqa: E402
from sims.stage0_waves import init_theta  # noqa: E402

TWO_PI = 2 * np.pi
HYDRO = dict(omega=2.0, c0=0.0025, n=20, lam=0.05, D=10.0, noise=0.3)   # 階段 0 的 h5（對上 Fig. 4(a)）

# 粒子工作：名稱 → (ρ0, ε, N, init, 圈數, dense 圈數, 其他參數, 用途)
PART = {
    "p03_sync":   (1.4, 10, 4000, "random", 40, 4, {}, "P01-3、P03：同步態 φ、ν 與粒子畫面（Fig. 3 的取樣點）"),
    "p03_plane":  (1.4, 10, 4000, "planar", 40, 4, {}, "P03-4：同一點的平面波（振幅對照）"),
    "p06_plane":  (1.7, 10, 4000, "planar", 60, 14, {}, "P06：平面波（階段 0 的 w7）"),
    "p06_spiral": (1.6, 10, 16000, "spiral", 40, 14, {}, "P06：一對 ±1 螺旋（刻意設的初值；階段 0 的 w2 會互相靠近）"),
    "p06_target": (1.6, 10, 4000, "random", 40, 14, {"mu_th": 1.0}, "P06：同心圓（階段 0 的 s7_16，μθ=1）"),
    "p06_turb":   (1.7, 10, 16000, "random", 60, 14, {}, "P06、P08-4：缺陷紊流（階段 0 的 w5）"),
    "p06_band":   (1.8, 10, 16000, "random", 60, 14, {}, "P04-4、P06：卡住背景裡的波帶（階段 0 的 w6）"),
}
HYST = {"hyst_rho1.30": 1.3, "hyst_rho0.80": 0.8}      # P05-5：P(r) 與磁滯
HYST_EPS = list(range(0, 16))
HYST_PERIODS = 15
FPP = 24                                                 # dense 段每圈幀數
SEED = 1


def out_dir(test):
    d = HERE / "data" / ("prod_test" if test else "prod")
    d.mkdir(parents=True, exist_ok=True)
    return d


def log(d, line):
    with open(d / "prod.txt", "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def sheet(path, o, p, title, idx):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(12, 6), dpi=90)
    for i, j in enumerate(idx):
        ax = fig.add_axes([0.01 + 0.245 * i, 0.38, 0.235, 0.58])
        th = o["theta"][j]
        ax.imshow(PR.particles(o["x"][j], o["y"][j], th, o["L"], P.sigma(th, p), size=360, ss=1))
        ax.set_axis_off()
        ax.set_title(f"{o['t_frame'][j] * p.omega / TWO_PI:.1f} 圈", fontsize=8, fontfamily="Microsoft YaHei")
    ax = fig.add_axes([0.05, 0.07, 0.9, 0.25])
    tp = o["t_obs"] * p.omega / TWO_PI
    ax.plot(tp, o["r"], lw=0.8, label="r")
    ax.plot(tp, o["nu"], lw=0.5, label="nu")
    ax.plot(tp, o["phi"] / o["phi"].mean(), lw=0.5, label="phi/<phi>")
    ax.legend(fontsize=7, loc="upper right")
    ax.set_title(title, fontsize=8)
    fig.savefig(path)
    plt.close(fig)


def particle_job(name, test, d):
    rho, eps, N, init, periods, dense, kw, _ = PART[name]
    if test:
        N, periods, dense = N // 8, 3, 1
    p = P.params(rho, float(eps), **kw)
    per = TWO_PI / p.omega
    for attempt in range(3):
        try:
            L = math.sqrt(N / rho)
            st = P.init_state(p, N, seed=SEED, relax_steps=3000, theta=init_theta(init, L, m=2, seed=SEED))
            o = P.run(p, st, t_end=periods * per, sample_dt=per / FPP, obs_dt=0.05, seed=SEED + 1)
            break
        except FloatingPointError as e:
            print(f"  {e}；dt 減半重跑", flush=True)
            p = p.with_(dt=p.dt / 2)
    else:
        raise RuntimeError(f"{name} 三次都發散")
    tf = o["t_frame"]
    t_dense = tf[-1] - dense * per - 1e-9
    k = np.arange(len(tf))
    keep = (tf >= t_dense) | (k % (FPP // 4) == 0)
    h = len(o["r"]) // 2
    rm, num = o["r"][h:].mean(), o["nu"][h:].mean()
    np.savez_compressed(d / f"{name}.npz", t=o["t_obs"].astype(np.float32), r=o["r"].astype(np.float32),
                        nu=o["nu"].astype(np.float32), phi=o["phi"].astype(np.float32),
                        t_frame=tf[keep], x=o["x"][keep], y=o["y"][keep], theta=o["theta"][keep],
                        L=o["L"], dt=p.dt, N=N, rho0=rho, eps=eps, mu_th=p.mu_th, init=init, seed=SEED)
    n = int(keep.sum())
    sheet(d / f"{name}.png", o, p, f"{name}: rho0={rho} eps={eps} N={N} init={init} mu_th={p.mu_th}  "
          f"<r>={rm:.2f} <nu>={num:.2f}", [len(tf) // 3, len(tf) // 2, len(tf) - FPP // 2 - 1, len(tf) - 1])
    log(d, f"{name:12s} <r>={rm:.3f} <nu>={num:.3f} 幀={n} dt={p.dt:g} wall={o['wall']:.0f}s")


def hyst_job(name, test, d):
    rho = HYST[name]
    N, periods = (500, 2) if test else (4000, HYST_PERIODS)
    eps_list = HYST_EPS[::5] if test else HYST_EPS
    p = P.params(rho, 0.0)
    per = TWO_PI / p.omega
    t0 = time.time()
    res = {}
    for direction, seq in (("up", eps_list), ("down", eps_list[::-1])):
        st = P.init_state(p, N, seed=SEED, relax_steps=3000,
                          theta=(None if direction == "up" else init_theta("sync", math.sqrt(N / rho), seed=SEED)))
        rs = []
        for i, e in enumerate(seq):
            q = p.with_(eps=float(e))
            o = P.run(q, st, t_end=periods * per, obs_dt=0.05, seed=SEED + 10 + i, keep_frames=False)
            rs.append(o["r"].astype(np.float32))
            print(f"  {name} {direction} eps={e:2d} <r>={o['r'][len(o['r']) // 3:].mean():.3f}", flush=True)
        res[direction] = rs if direction == "up" else rs[::-1]
    np.savez_compressed(d / f"{name}.npz", eps=np.array(eps_list, float), up_r=np.array(res["up"]),
                        down_r=np.array(res["down"]), N=N, rho0=rho, periods=periods, obs_dt=0.05)
    up = [r[len(r) // 3:].mean() for r in res["up"]]
    dn = [r[len(r) // 3:].mean() for r in res["down"]]
    log(d, f"{name:12s} up " + " ".join(f"{v:.2f}" for v in up) + " | down " + " ".join(f"{v:.2f}" for v in dn)
        + f"  wall={time.time() - t0:.0f}s")


def map_job(name, test, d):
    h = P.Hydro(**HYDRO)
    n = 31 if test else 241
    rhos = np.linspace(0.5, 2.0, n)
    ebs = np.linspace(0.05, 15, n)
    code = {"D": 0, "CW": 1, "CCW": 2, "A": 3}
    lab = np.array([[code[P.hydro_state(eb, r, h)[0]] for r in rhos] for eb in ebs], np.int8)
    np.savez_compressed(d / f"{name}.npz", rho=rhos, eb=ebs, label=lab, **{k: v for k, v in HYDRO.items()})
    log(d, f"{name:12s} 網格 {n}x{n}，各區比例 " + " ".join(f"{k}={np.mean(lab == v):.2f}" for k, v in code.items()))


def hydro_job(name, test, d):
    h = P.Hydro(**HYDRO)
    rho, eb = 1.38, 8.0
    print("  均勻態：", P.hydro_state(eb, rho, h)[0], flush=True)
    o = P.hydro_run(eb, rho, h, n=32 if test else 128, size=100.0, t_end=10 if test else 300.0,
                    frame_dt=0.25, seed=SEED, progress=True)
    ndef = np.array([np.abs(P.defects(A)).sum() for A in o["A"]])
    np.savez_compressed(d / f"{name}.npz", t=o["t"], A=o["A"], ndef=ndef, size=o["size"], rho0=rho, eb=eb,
                        **{k: v for k, v in HYDRO.items()})
    log(d, f"{name:12s} rho0={rho} eb={eb} 幀={len(o['t'])} 缺陷數 最初 {ndef[0]} 最後 {ndef[-1]} "
        f"最多 {ndef.max()}  wall={o['wall']:.0f}s")


JOBS = {**{k: particle_job for k in PART}, **{k: hyst_job for k in HYST}, "p07_map": map_job, "p08_hydro": hydro_job}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.list:
        for k in JOBS:
            print(k, "—", PART[k][-1] if k in PART else "")
        return
    d = out_dir(a.test)
    for name in (a.names or list(JOBS)):
        if (d / f"{name}.npz").exists() and not a.test:
            print(f"{name} 已有，跳過")
            continue
        print(f"== {name}  {time.strftime('%H:%M:%S')}", flush=True)
        JOBS[name](name, a.test, d)


if __name__ == "__main__":
    main()
