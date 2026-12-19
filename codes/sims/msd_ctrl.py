"""
msd_ctrl.py —— P09 用的「會呼吸 vs. 不呼吸」對照模擬（在 codes\\ 執行）

    python -X utf8 sims\\msd_ctrl.py              跑全部（輸出已存在的跳過）
    python -X utf8 sims\\msd_ctrl.py 1.7          只跑 ρ0 = 1.7 的兩組

會呼吸（active）：pam.params(ρ0, ε = 10)，和 P01–P08 同一組自訂參數。
不呼吸（passive）：ε = 0、ω ≈ 0、μθ = 0、Dθ = 0 → 相位凍結在初值，每顆粒子的大小固定（初值隨機，所以大小有 ±5% 的差異）。
兩組的初始位置、亂數種子都一樣（init seed = 1、run seed = 2，和 2026-12-13 的 %TEMP%\\msd\\ctrl.py 相同）。

輸出 codes\\data\\msd\\ctrl_<ρ0>_<mode>.npz（不進 git）：
  t_frame、x、y、theta   前 SPARSE 圈每 1/4 圈一幀，最後 DENSE 圈每圈 24 幀（pam_draw.clip 用）
  t、nu、r、phi          每 0.05 的時間序列
  L、N、rho0、mode
"""
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from utils import pam as P  # noqa: E402

TWO_PI = 2 * np.pi
RHOS = [1.4, 1.6, 1.7, 1.8]
MODES = ["active", "passive"]
N = 4000
SPARSE = 56          # 圈
DENSE = 4            # 圈
FPP = 24             # dense 段每圈幀數
OUT = HERE / "data" / "msd"


def make_params(rho, mode):
    if mode == "active":
        return P.params(rho0=rho, eps=10.0)
    return P.params(rho0=rho, eps=0.0, omega=1e-9, mu_th=0.0, D_th=0.0)


def one(rho, mode):
    path = OUT / f"ctrl_{rho:.1f}_{mode}.npz"
    if path.exists():
        print("略過（已存在）：", path.name)
        return
    p = make_params(rho, mode)
    st = P.init_state(p, N=N, seed=1)
    t0 = time.time()
    a = P.run(p, st, t_end=SPARSE * TWO_PI, sample_dt=TWO_PI / 4, seed=2)
    b = P.run(p, st, t_end=DENSE * TWO_PI, sample_dt=TWO_PI / FPP, seed=3)
    cat = {k: np.concatenate([a[k], b[k][1:]]) for k in ("t_frame", "x", "y", "theta", "t_obs", "nu", "r", "phi")}
    np.savez_compressed(path, t_frame=cat["t_frame"], x=cat["x"], y=cat["y"], theta=cat["theta"],
                        t=cat["t_obs"], nu=cat["nu"], r=cat["r"], phi=cat["phi"],
                        L=a["L"], N=N, rho0=rho, mode=mode)
    print(f"{path.name}：{len(cat['t_frame'])} 幀，<ν> = {cat['nu'][len(cat['nu']) // 3:].mean():.3f}，"
          f"{time.time() - t0:.0f} 秒", flush=True)


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    rhos = [float(a) for a in argv] or RHOS
    for rho in rhos:
        for mode in MODES:
            one(rho, mode)


if __name__ == "__main__":
    main(sys.argv[1:])
