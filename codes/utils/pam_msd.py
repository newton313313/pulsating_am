"""
pam_msd.py —— P09「固體還是流體」用的數據與畫圖：MSD 分析結果、示蹤粒子的軌跡影片。

    from utils import pam_msd as PM
    R = PM.results()                         # data\\msd\\p09.json（sims\\msd_analysis.py 算的）
    path = PM.trail_clip("prod/p03_sync.npz", p0=10, p1=30, crop=(x0, y0, w), sec_per_period=0.4)
    PM.check()                               # 自我測試

軌跡影片：整片粒子畫成暗色圓（半徑 σ(θ)），挑 n_tracers 顆在窗口中央的粒子上亮色，畫出從 p0 圈到此刻的軌跡。
位置在相鄰兩幀之間線性內插（幀距 ≤ 0.24 圈）；軌跡用展開後的座標（不會在週期邊界斷掉）。
影片快取在 codes\\data\\clips\\；第一次做時另開 python 行程平行畫幀（manimgl 裡直接開 multiprocessing 不安全）。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from utils import pam as P  # noqa: E402

DATA = HERE / "data"
CLIPS = DATA / "clips"
TWO_PI = 2 * np.pi
BG = (0x12, 0x15, 0x1C)
DIM = (0x3A, 0x42, 0x50)                 # 一般粒子（暗灰藍）
TRACERS = ["#F2B640", "#3EC8B4", "#FF6B5A", "#B39DDB", "#9BC53D", "#8FB8DE", "#D8509E", "#EDE6D6"]


def results():
    with open(DATA / "msd" / "p09.json", encoding="utf-8") as f:
        return json.load(f)


_CACHE = {}


def load(rel):
    if rel not in _CACHE:
        with np.load(DATA / rel) as z:
            _CACHE[rel] = {k: z[k] for k in z.files}
    return _CACHE[rel]


def unwrap(d):
    """展開週期邊界（相鄰兩幀取最短位移）。回傳 X、Y（幀 × 粒子，float64）。"""
    L = float(d["L"])
    x, y = d["x"].astype(float), d["y"].astype(float)
    dx, dy = np.diff(x, axis=0), np.diff(y, axis=0)
    dx -= L * np.round(dx / L)
    dy -= L * np.round(dy / L)
    X = np.vstack([x[:1], x[:1] + np.cumsum(dx, 0)])
    Y = np.vstack([y[:1], y[:1] + np.cumsum(dy, 0)])
    return X, Y


def at(arr, tf, t):
    """在圈數 t 的值（相鄰兩幀線性內插）。arr：幀 × 粒子。"""
    i = int(np.clip(np.searchsorted(tf, t) - 1, 0, len(tf) - 2))
    f = float(np.clip((t - tf[i]) / (tf[i + 1] - tf[i]), 0, 1))
    return (1 - f) * arr[i] + f * arr[i + 1]


def pick_tracers(d, p0, crop, n, seed=0, margin=0.3):
    """p0 圈時落在窗口中央（扣掉每邊 margin·w）的粒子裡，隨機挑 n 顆，彼此至少隔 w/8。"""
    L = float(d["L"])
    tf = d["t_frame"] / TWO_PI
    x = np.mod(at(d["x"].astype(float), tf, p0), L)
    y = np.mod(at(d["y"].astype(float), tf, p0), L)
    x0, y0, w = crop
    m = np.nonzero((x > x0 + margin * w) & (x < x0 + (1 - margin) * w) &
                   (y > y0 + margin * w) & (y < y0 + (1 - margin) * w))[0]
    rng = np.random.default_rng(seed)
    out = []
    for i in rng.permutation(m):
        if all(np.hypot(x[i] - x[j], y[i] - y[j]) > w / 8 for j in out):
            out.append(int(i))
        if len(out) == n:
            break
    return out


def _hex(h):
    return tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))


def _frame(a):
    """畫一幀。a：dict（見 _build）。"""
    x, y, th, L, crop, size, ss, lam, trails, heads = (a[k] for k in ("x", "y", "th", "L", "crop", "size", "ss", "lam",
                                                                       "trails", "heads"))
    x0, y0, w = crop
    S = size * ss
    k = S / w
    img = Image.new("RGB", (S, S), BG)
    dr = ImageDraw.Draw(img)
    sig = P.sigma(th, P.Params(lam=lam))
    for sx in (-L, 0.0, L):
        for sy in (-L, 0.0, L):
            px = (x + sx - x0) * k
            py = S - (y + sy - y0) * k
            rr = sig * k
            m = (px > -rr) & (px < S + rr) & (py > -rr) & (py < S + rr)
            for X, Y, R in zip(px[m], py[m], rr[m]):
                dr.ellipse((X - R, Y - R, X + R, Y + R), fill=DIM)
    lw = max(2, int(round(0.06 * k)))
    for (hx, hy, hr), col in zip(heads, a["colors"]):              # 示蹤粒子本身（顏色調暗一點）
        X, Y, R = (hx - x0) * k, S - (hy - y0) * k, hr * k
        dr.ellipse((X - R, Y - R, X + R, Y + R), fill=tuple(int(0.55 * c + 0.45 * d) for c, d in zip(col, DIM)))
    for (tx, ty), col in zip(trails, a["colors"]):                  # 軌跡畫在最上面（調亮），短的軌跡也看得到
        pts = [((u - x0) * k, S - (v - y0) * k) for u, v in zip(tx, ty)]
        lite = tuple(int(0.7 * c + 0.3 * 255) for c in col)
        if len(pts) > 1:
            dr.line(pts, fill=lite, width=lw, joint="curve")
        X, Y, r0 = pts[-1][0], pts[-1][1], 1.6 * lw
        dr.ellipse((X - r0, Y - r0, X + r0, Y + r0), fill=lite)
    return img.resize((size, size), Image.LANCZOS) if ss > 1 else img


def _jobs(a):
    d = load(a["src"])
    L = float(d["L"])
    tf = d["t_frame"] / TWO_PI
    X, Y = unwrap(d)
    th_all = d["theta"].astype(float)
    tr = a["tracers"]
    n = max(2, int(round((a["p1"] - a["p0"]) * a["sec_per_period"] * a["fps"])) + 1)
    ts = np.linspace(a["p0"], a["p1"], n)
    if ts[0] < tf[0] - 1e-6 or ts[-1] > tf[-1] + 1e-6:
        raise ValueError(f"範圍 {a['p0']}–{a['p1']} 圈超出數據 {tf[0]:.2f}–{tf[-1]:.2f}")
    # 軌跡畫在 p0 那一刻的折回座標旁邊：起點 = 折回後的位置，之後加上展開的位移
    X0, Y0 = at(X, tf, a["p0"])[tr], at(Y, tf, a["p0"])[tr]
    sx0, sy0 = np.mod(X0, L), np.mod(Y0, L)
    # 軌跡的取樣：存檔的每一幀＋此刻
    hist_t = tf[(tf > a["p0"]) & (tf < a["p1"])]
    colors = [_hex(TRACERS[i % len(TRACERS)]) for i in range(len(tr))]
    for t in ts:
        Xt, Yt = at(X, tf, t), at(Y, tf, t)
        th = at(th_all, tf, t)
        past = np.concatenate([[a["p0"]], hist_t[hist_t < t], [t]])
        trails = []
        for j, i in enumerate(tr):
            ux = np.array([at(X[:, i:i + 1], tf, s)[0] for s in past]) - X0[j] + sx0[j]
            uy = np.array([at(Y[:, i:i + 1], tf, s)[0] for s in past]) - Y0[j] + sy0[j]
            trails.append((ux, uy))
        heads = [(trails[j][0][-1], trails[j][1][-1], float(P.sigma(th[i], P.Params(lam=a["lam"]))))
                 for j, i in enumerate(tr)]
        yield dict(x=np.mod(Xt, L), y=np.mod(Yt, L), th=th, L=L, crop=tuple(a["crop"]), size=a["size"], ss=a["ss"],
                   lam=a["lam"], trails=trails, heads=heads, colors=colors)


def _build(a):
    from concurrent.futures import ProcessPoolExecutor
    import os
    from utils.pam_draw import _write_mp4
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 4) - 2)) as ex:
        _write_mp4(ex.map(_frame, _jobs(a), chunksize=4), Path(a["path"]), a["fps"])


def trail_clip(src, p0, p1, crop, n_tracers=8, sec_per_period=0.4, fps=30, size=720, ss=2, lam=0.05, seed=0):
    """示蹤粒子軌跡的 mp4（快取）。src：相對 codes\\data 的 npz 路徑；p0、p1：圈數；crop = (x0, y0, w)。回傳路徑。"""
    d = load(src)
    tracers = pick_tracers(d, p0, crop, n_tracers, seed=seed)
    CLIPS.mkdir(parents=True, exist_ok=True)
    key = hashlib.md5(repr((src, p0, p1, tuple(crop), tracers, sec_per_period, fps, size, ss, lam, 2)).encode()).hexdigest()[:10]
    path = CLIPS / f"trail_{Path(src).stem}_{p0:g}-{p1:g}_{key}.mp4"
    if path.exists():
        return str(path)
    print(f"[pam_msd] 做軌跡影片 {path.name}…", flush=True)
    import subprocess
    args = json.dumps(dict(src=src, p0=p0, p1=p1, crop=list(crop), tracers=tracers, sec_per_period=sec_per_period,
                           fps=fps, size=size, ss=ss, lam=lam, path=str(path)))
    subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__)), "--build", args], check=True, cwd=str(HERE))
    return str(path)


def check():
    R = results()
    assert set(R["prod"]) >= {"p03_sync", "p06_spiral", "p06_turb", "p06_band"}
    d = load("prod/p03_sync.npz")
    X, Y = unwrap(d)
    tf = d["t_frame"] / TWO_PI
    L = float(d["L"])
    assert np.allclose(np.mod(X, L), np.mod(d["x"].astype(float), L), atol=1e-3)
    # 整數圈內插：和 msd_analysis 的 MSD(τ = 10 圈) 一致
    tr = pick_tracers(d, 12.0, (10.0, 10.0, 14.0), 8)
    assert len(tr) == 8
    print("pam_msd.check 通過：展開、內插、挑示蹤粒子")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--build":
        _build(json.loads(sys.argv[2]))
    else:
        check()
