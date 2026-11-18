"""
why_diff.py —— 小測試：本系列的模擬為什麼和論文不同（在 codes\\ 執行；2026-11-18 使用者要求）

    python -X utf8 sims\\why_diff.py            全部
    python -X utf8 sims\\why_diff.py T3 T4      只跑指定的

每個假說一組小模擬（N ≤ 8000、≤ 100 圈），結果附加到 codes\\data\\why\\why.txt，數列存 npz。

T1 低密度的 ε_b1 很高，是不是 40 圈內還沒粗化完？
   ρ0=0.8、ε=10：基準（N=4000、D=0.05、40 圈）⟨r⟩=0.48。
   a. 小盒子 N=1000、100 圈（粗化快）     b. N=4000、D=0.3（粒子跑得多、碰面多）
T2 邊界整體往高密度移，是不是自訂的 σ0 決定的？（論文沒給 σ0）
   堆積只看 ρ0 π σ0²：σ0=0.5、ρ0=1.5 的堆積 = σ0=0.45、ρ0=1.85 → 若會卡住，邊界位置就是 σ0 的選擇。
   （μθ 的影響階段 0 已有：μθ=1 時 1.6 就成波、μθ=1.5 時 1.6 卡住，見 codes\\data\\stage0\\s5.txt、s7.txt）
T3 同步態 ⟨ν⟩ 只有 0.92（論文約 1），是不是排斥回饋太強？
   單顆搓衣板 θ̇ = ω − K cosθ 的平均轉速 = √(ω²−K²)；本系列 ν 振幅 0.35 → 預測 0.937，論文 ν 振幅約 0.2 → 0.980。
   ρ0=1.4、ε=10、μθ=0.4（比 0.7 弱）：看 ν 振幅、⟨ν⟩、和 √(1−K²) 對不對得上；順便量 ν 最低到 φ 最高的時間（圈）。
T4 紊流裡缺陷對數幾乎不變（論文說不停生滅），是不是噪音太小？
   ρ0=1.7、ε=10、N=8000、30 圈，Dθ = 0.1（基準）與 0.3：數每 1/4 圈的缺陷對數，算「增加」的次數（新生的對）。
"""
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from utils import pam as P  # noqa: E402

OUT = HERE / "data" / "why"
TWO_PI = 2 * np.pi


def log(line):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "why.txt", "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def sim(rho, eps, N, periods, seed=1, frames_per_period=None, **kw):
    p = P.params(rho, float(eps), **kw)
    st = P.init_state(p, N, seed=seed, relax_steps=3000)
    T = periods * TWO_PI / p.omega
    sd = TWO_PI / p.omega / frames_per_period if frames_per_period else T
    o = P.run(p, st, t_end=T, sample_dt=sd, obs_dt=0.05, seed=seed + 1, keep_frames=bool(frames_per_period))
    return p, o


def half(o, k):
    a = o[k]
    return a[len(a) // 2:]


def T1():
    for tag, N, per, kw in [("a N=1000 100圈", 1000, 100, {}), ("b N=4000 D=0.3 40圈", 4000, 40, {"D": 0.3, "dt": 1e-3})]:
        p, o = sim(0.8, 10, N, per, **kw)
        r = o["r"]
        q = [r[int(len(r) * f) - 1] for f in (0.25, 0.5, 0.75, 1.0)]
        log(f"T1{tag}: ⟨r⟩後半={half(o, 'r').mean():.3f}  r 在 1/4、1/2、3/4、終點 = "
            + " ".join(f"{v:.2f}" for v in q) + f"  wall={o['wall']:.0f}s")
        np.savez_compressed(OUT / f"T1{tag[0]}.npz", t=o["t_obs"], r=r, nu=o["nu"])


def T2():
    p, o = sim(1.5, 10, 4000, 40, sigma0=0.5, dt=1e-3)
    log(f"T2 σ0=0.5 ρ0=1.5（堆積 {1.5 * math.pi * 0.25:.3f}，等於 σ0=0.45 的 ρ0={1.5 * 0.25 / 0.2025:.2f}）: "
        f"⟨r⟩={half(o, 'r').mean():.3f} ⟨ν⟩={half(o, 'nu').mean():.3f}  wall={o['wall']:.0f}s")


def lag_fraction(t, phi, nu, period):
    """ν 最低到其後第一個 φ 最高，平均是幾圈（只用後半段；局部極值）。"""
    h = len(t) // 2
    t, phi, nu = t[h:], phi[h:], nu[h:]
    k = 5
    imin = [i for i in range(k, len(nu) - k) if nu[i] == nu[i - k:i + k + 1].min()]
    imax = [i for i in range(k, len(phi) - k) if phi[i] == phi[i - k:i + k + 1].max()]
    lags = []
    for i in imin:
        later = [j for j in imax if j > i]
        if later:
            lags.append(t[later[0]] - t[i])
    T = np.mean(np.diff(t[imax])) if len(imax) > 2 else period
    return float(np.median(lags) / T), float(T)


def T3():
    for mu_th in (0.7, 0.4):
        p, o = sim(1.4, 10, 4000, 40, mu_th=mu_th)
        nu = half(o, "nu")
        K = (np.percentile(nu, 99) - np.percentile(nu, 1)) / 2
        f, T = lag_fraction(o["t_obs"], o["phi"], o["nu"], TWO_PI)
        phi = half(o, "phi")
        pa = (np.percentile(phi, 99) - np.percentile(phi, 1)) / 2 / phi.mean()
        log(f"T3 μθ={mu_th}: ν 振幅 K≈{K:.3f}  ⟨ν⟩={nu.mean():.3f}  √(1−K²)={math.sqrt(max(0, 1 - K * K)):.3f}  "
            f"週期 {T:.2f}（自由 6.28；2π/√(1−K²)={TWO_PI / math.sqrt(max(1e-9, 1 - K * K)):.2f}）  "
            f"ν最低→φ最高 {f:.3f} 圈  φ 振幅 {pa:.3f}  ⟨r⟩={half(o, 'r').mean():.3f}  wall={o['wall']:.0f}s")


def T4():
    for D_th in (0.1, 0.3):
        p, o = sim(1.7, 10, 8000, 30, frames_per_period=4, D_th=D_th)
        c = np.array([P.particle_defects(x, y, th, o["L"])[0] for x, y, th in zip(o["x"], o["y"], o["theta"])])
        tp = o["t_frame"] / TWO_PI
        k = tp > 5
        inc = int((np.diff(c[k]) > 0).sum())
        log(f"T4 Dθ={D_th}: 5 圈後缺陷對數 平均 {c[k].mean():.1f} 範圍 {c[k].min()}–{c[k].max()}  增加的次數 {inc}"
            f"（共 {k.sum()} 幀）  ⟨r⟩={half(o, 'r').mean():.3f} ⟨ν⟩={half(o, 'nu').mean():.3f}  wall={o['wall']:.0f}s")
        np.savez_compressed(OUT / f"T4_Dth{D_th}.npz", t=tp, ndef=c)


def main():
    names = sys.argv[1:] or ["T1", "T2", "T3", "T4"]
    log(f"# {time.strftime('%Y-%m-%d %H:%M')} 跑 {' '.join(names)}")
    for n in names:
        globals()[n]()


if __name__ == "__main__":
    main()
