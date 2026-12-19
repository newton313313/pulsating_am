"""
msd_analysis.py —— P09「固體還是流體」的分析（在 codes\\ 執行；系統 python 即可）

    python -X utf8 sims\\msd_analysis.py           算全部，寫 data\\msd\\p09.json
    python -X utf8 sims\\msd_analysis.py --plot    另外畫 data\\msd\\p09_check.png（自己看用）

整理自 2026-12-13 的 %TEMP%\\msd\\msd.py、msd2.py、psi6.py（那時只是試算）。做法：
  1. 展開週期邊界：相鄰兩幀的位移取最短的那個（幀距 ≤ 1/4 圈，粒子一幀走不到 L/2）。
  2. 扣掉整體的質心漂移（每一幀減去所有粒子的平均位移）。
  3. 只用穩態：丟掉前 STEADY 圈。
  4. MSD(τ) = 對所有粒子、所有起點 t 的 |r(t+τ) − r(t)|² 平均；t、τ 都取整數圈（每圈同一個相位，濾掉一圈內的來回晃動；
     存檔的幀不一定剛好在整數圈，用相鄰兩幀線性內插，幀距 ≤ 0.24 圈）。
  5. 晚期斜率 α：log MSD 對 log τ，在 τ ∈ [TAU_FIT[0], TAU_FIT[1]] 圈做直線擬合。
  6. 鄰居保留：t 時刻每顆粒子的 6 個最近鄰，到 t+τ 還有幾個仍在它的 6 個最近鄰裡（平均成幾成；用最接近整數圈的幀）。
     固體（只晃不換位）保持 ≈ 1；流體會一直往下掉。
  7. 對照（sims\\msd_ctrl.py）：同一個 ρ0，會呼吸 vs. 不呼吸，比 τ = TAU_CMP 圈的位移平方。
     分段：第 10–20、20–30、…、50–60 圈各算一次（每段從段首到段尾、所有粒子平均），每段一個比值；
     報告「平均 ÷ 平均」與各段比值的最小、最大。（2026-12-19 發現：單一段的比值起伏很大，
     ρ0 = 1.7 從 0.8 到 2.8 倍都有；2026-12-13 筆記的「2.8 倍」只是剛好量到其中一段。）
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
OUT = DATA / "msd" / "p09.json"
TWO_PI = 2 * np.pi
SIGMA0 = 0.45
STEADY = 10          # 丟掉前 10 圈
TAU_FIT = (4, 16)    # 斜率擬合範圍（圈）
TAU_CMP = 10         # 對照比較的 τ（圈）
TAU_NB = 20          # 鄰居保留看的 τ（圈）

# 名稱 → (檔案, 標籤)
PROD = {
    "p03_sync":   ("prod/p03_sync.npz", "1.4 同步"),
    "p03_plane":  ("prod/p03_plane.npz", "1.4 平面波"),
    "p06_target": ("prod/p06_target.npz", "1.6 同心圓"),
    "p06_spiral": ("prod/p06_spiral.npz", "1.6 螺旋"),
    "p06_plane":  ("prod/p06_plane.npz", "1.7 平面波"),
    "p06_turb":   ("prod/p06_turb.npz", "1.7 紊流"),
    "p06_band":   ("prod/p06_band.npz", "1.8 卡住＋波帶"),
}
CTRL_RHOS = [1.4, 1.6, 1.7, 1.8]


def load(rel):
    with np.load(DATA / rel) as z:
        return {k: z[k] for k in z.files}


def unwrap(d):
    """回傳展開後、扣掉質心漂移的 X、Y（幀 × 粒子），以及 t_frame。"""
    L = float(d["L"])
    x, y = d["x"].astype(float), d["y"].astype(float)
    dx, dy = np.diff(x, axis=0), np.diff(y, axis=0)
    dx -= L * np.round(dx / L)
    dy -= L * np.round(dy / L)
    assert np.abs(dx).max() < 0.3 * L and np.abs(dy).max() < 0.3 * L
    X = np.vstack([x[:1], x[:1] + np.cumsum(dx, 0)])
    Y = np.vstack([y[:1], y[:1] + np.cumsum(dy, 0)])
    X -= X.mean(1, keepdims=True) - X[0].mean()         # 質心固定在第 0 幀的位置
    Y -= Y.mean(1, keepdims=True) - Y[0].mean()
    return X, Y, d["t_frame"].astype(float)


def strobe(X, Y, t):
    """每整數圈取一次位置（同一個相位；幀不一定剛好落在整數圈，用相鄰兩幀線性內插）。只取穩態。
    回傳 (Xs, Ys, 圈數, 最近的幀索引)。"""
    per = t / TWO_PI
    want = np.arange(STEADY, int(np.floor(per[-1] + 1e-6)) + 1).astype(float)
    i = np.clip(np.searchsorted(per, want) - 1, 0, len(per) - 2)
    f = np.clip((want - per[i]) / (per[i + 1] - per[i]), 0, 1)[:, None]
    assert np.all(per[i + 1] - per[i] < 0.3), "幀距太大"
    Xs = (1 - f) * X[i] + f * X[i + 1]
    Ys = (1 - f) * Y[i] + f * Y[i + 1]
    near = np.where(f[:, 0] < 0.5, i, i + 1)
    return Xs, Ys, want, near


def msd_curve(Xs, Ys, max_n=4000, seed=0):
    rng = np.random.default_rng(seed)
    sub = np.sort(rng.choice(Xs.shape[1], min(max_n, Xs.shape[1]), replace=False))
    Xs, Ys = Xs[:, sub], Ys[:, sub]
    n = len(Xs)
    taus = np.arange(1, n)
    m = np.array([((Xs[k:] - Xs[:-k]) ** 2 + (Ys[k:] - Ys[:-k]) ** 2).mean() for k in taus])
    return taus, m


def slope(taus, m):
    s = (taus >= TAU_FIT[0]) & (taus <= TAU_FIT[1])
    return float(np.polyfit(np.log(taus[s]), np.log(m[s]), 1)[0])


def neighbours_kept(d, idx, tau, n_origin=4, k=6, max_n=4000):
    """τ 圈後，原本 6 個最近鄰還剩幾成。用折回盒子內的座標（cKDTree 支援週期）。"""
    L = float(d["L"])
    N = d["x"].shape[1]
    rng = np.random.default_rng(1)
    who = rng.choice(N, min(max_n, N), replace=False)
    starts = np.linspace(0, len(idx) - 1 - tau, n_origin).astype(int)
    out = []

    def nb(i):
        P = np.c_[np.mod(d["x"][i], L), np.mod(d["y"][i], L)].astype(float)
        _, j = cKDTree(P, boxsize=L).query(P[who], k=k + 1)
        return j[:, 1:]
    for s in starts:
        a, b = nb(idx[s]), nb(idx[s + tau])
        out.append(np.mean([len(set(a[i]) & set(b[i])) / k for i in range(len(who))]))
    return float(np.mean(out))


def psi6(d, frame=-1):
    L = float(d["L"])
    P = np.c_[np.mod(d["x"][frame], L), np.mod(d["y"][frame], L)].astype(float)
    _, j = cKDTree(P, boxsize=L).query(P, k=7)
    dx = P[j[:, 1:], 0] - P[:, None, 0]
    dy = P[j[:, 1:], 1] - P[:, None, 1]
    dx -= L * np.round(dx / L)
    dy -= L * np.round(dy / L)
    s = np.exp(6j * np.arctan2(dy, dx)).mean(1)
    return float(np.abs(s).mean())


def windows(Xs, Ys, per, step=TAU_CMP):
    """不重疊的分段：每段 step 圈，段首到段尾的位移平方（所有粒子平均）。回傳 [(段首圈數, 值)]。"""
    out = []
    for a in range(0, len(per) - step, step):
        out.append((float(per[a]), float(((Xs[a + step] - Xs[a]) ** 2 + (Ys[a + step] - Ys[a]) ** 2).mean())))
    return out


def analyse(d, label):
    X, Y, t = unwrap(d)
    Xs, Ys, per, idx = strobe(X, Y, t)
    taus, m = msd_curve(Xs, Ys)
    r = dict(label=label, rho0=float(d["rho0"]), N=int(d["x"].shape[1]), periods=float(per[-1]),
             tau=taus.tolist(), msd=m.tolist(), alpha=slope(taus, m),
             rms_over_sigma0={str(k): float(np.sqrt(m[k - 1]) / SIGMA0) for k in (TAU_CMP, TAU_NB) if k <= len(m)},
             msd_at={str(k): float(m[k - 1]) for k in (TAU_CMP, TAU_NB) if k <= len(m)},
             psi6=psi6(d), windows=windows(Xs, Ys, per))
    if TAU_NB < len(idx):
        r["kept"] = neighbours_kept(d, idx, TAU_NB)
    nu = d.get("nu")
    if nu is not None:
        r["nu"] = float(np.mean(nu[len(nu) // 3:]))
    return r


def main(argv):
    res = dict(meta=dict(STEADY=STEADY, TAU_FIT=TAU_FIT, TAU_CMP=TAU_CMP, TAU_NB=TAU_NB, SIGMA0=SIGMA0), prod={}, ctrl={})
    for name, (rel, lab) in PROD.items():
        r = analyse(load(rel), lab)
        res["prod"][name] = r
        print(f"{lab:12s} {r['periods']:4.0f}圈 α={r['alpha']:.2f}  rms/σ0(τ={TAU_CMP})={r['rms_over_sigma0'].get(str(TAU_CMP), 0):.2f}"
              f"  rms/σ0(τ={TAU_NB})={r['rms_over_sigma0'].get(str(TAU_NB), float('nan')):.2f}"
              f"  鄰居保留={r.get('kept', float('nan')):.2f}  ψ6={r['psi6']:.2f}  ν={r.get('nu', 0):.2f}", flush=True)
    for rho in CTRL_RHOS:
        pair = {}
        for mode in ("active", "passive"):
            f = DATA / "msd" / f"ctrl_{rho:.1f}_{mode}.npz"
            if not f.exists():
                continue
            pair[mode] = analyse(load(f.relative_to(DATA)), f"{rho:.1f} {mode}")
        if len(pair) == 2:
            k = str(TAU_CMP)
            wa = np.array([v for _, v in pair["active"]["windows"]])
            wp = np.array([v for _, v in pair["passive"]["windows"]])
            pair["window_ratio"] = (wa / wp).tolist()
            pair["ratio"] = float(wa.mean() / wp.mean())
            pair["ratio_min"], pair["ratio_max"] = float((wa / wp).min()), float((wa / wp).max())
            pair["ratio_msd"] = pair["active"]["msd_at"][k] / pair["passive"]["msd_at"][k]   # 所有起點平均的 MSD 比
            res["ctrl"][f"{rho:.1f}"] = pair
            a, p = pair["active"], pair["passive"]
            print(f"對照 ρ0={rho:.1f}：分段比值 {np.round(pair['window_ratio'], 2)} → 平均÷平均 {pair['ratio']:.2f} 倍"
                  f"（{pair['ratio_min']:.2f}–{pair['ratio_max']:.2f}）；MSD({TAU_CMP}圈) 比 {pair['ratio_msd']:.2f}"
                  f"；α {a['alpha']:.2f} / {p['alpha']:.2f}；鄰居保留 {a.get('kept', float('nan')):.2f} / {p.get('kept', float('nan')):.2f}"
                  f"；ψ6 {a['psi6']:.2f} / {p['psi6']:.2f}", flush=True)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("寫入", OUT)
    if "--plot" in argv:
        plot(res)


def plot(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "Microsoft JhengHei"
    fig, ax = plt.subplots(1, 2, figsize=(12, 5))
    for r in res["prod"].values():
        ax[0].loglog(r["tau"], np.array(r["msd"]) / SIGMA0 ** 2, "o-", ms=3, label=f"{r['label']}  α={r['alpha']:.2f}")
    ax[0].axhline(1, color="k", ls=":")
    ax[0].set_xlabel("τ（圈）")
    ax[0].set_ylabel("MSD / σ0²")
    ax[0].legend(fontsize=8)
    for rho, pair in res["ctrl"].items():
        for mode, ls in (("active", "-"), ("passive", "--")):
            r = pair[mode]
            ax[1].loglog(r["tau"], np.array(r["msd"]) / SIGMA0 ** 2, ls, label=f"{rho} {mode}")
    ax[1].axhline(1, color="k", ls=":")
    ax[1].set_xlabel("τ（圈）")
    ax[1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(DATA / "msd" / "p09_check.png", dpi=110)
    print("畫圖", DATA / "msd" / "p09_check.png")


if __name__ == "__main__":
    main(sys.argv[1:])
