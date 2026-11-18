"""
pam_draw.py —— pulsating_am 的畫圖工具：調色盤、相位色、粒子／流體影片片段、色輪、單顆會呼吸的粒子。

    from utils import pam_draw as PD
    PD.DRIVE, PD.REPEL, PD.SYNC, PD.NOISE, PD.HYDRO, PD.GOOD, PD.WAVE, PD.BG     調色盤（hex，和導讀同色）
    PD.REGION = {"C":…, "A":…, "W":…, "K":…, "D":…, "CW":…, "CCW":…}             相圖各區的顏色
    PD.phase_hex(theta)                      相位 → "#RRGGBB"（和粒子畫面同一個色環）

    # 粒子影片：從 codes\\data\\prod\\<name>.npz（或 p05\\…npz）的幀做成 mp4（快取在 codes\\data\\clips\\），場景用 VideoMobject 播
    path = PD.clip("p06_turb", p0=46, p1=60, period_sec=1.4286, size=720, crop=None, defects=False)
    vid  = PD.video(path, height=6)          # VideoMobject；scene.play(vid.animate_set_time(vid.get_duration()), run_time=…)
    path = PD.hydro_clip("p08_hydro", t0=0, t1=60, sec_per_unit=0.25, kind="phase"|"amp")
    path = PD.still("p03_sync", frame=-1)    # 單張 PNG（ImageMobject 用）
    PD.clip_info("p06_turb")                 # 可用的圈數範圍（dense 段）等

    PD.phase_wheel(radius)                   VGroup：色環（相位 0 在右、逆時針）
    PD.wheel_pointer(wheel, theta_tracker)   跟著 θ 轉的指針（Line，有 updater）
    PD.breathing_disc(theta_tracker, r0, lam)  半徑 r0(1+λ sinθ)/(1+λ)、顏色 = 相位色的圓（有 updater）

時間換算：粒子的模擬時間以「自由轉一圈 2π/ω」為單位（p0、p1 是圈數）；period_sec 是畫面上一圈幾秒（預設 1.4286 = 84 BPM 兩拍）。
幀與幀之間內插（θ 線性、位置取最短的週期位移），所以畫面 30 fps 很順；要求的範圍必須落在 dense 段（每圈 24 幀）。
做 mp4 很慢（N=16000、720²：每幀約 0.3–0.6 秒）——第一次 render 會停在這裡，之後讀快取。
"""
from __future__ import annotations

import hashlib
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from utils import pam as P  # noqa: E402
from utils import pam_raster as PR  # noqa: E402

DATA = HERE / "data"
CLIPS = DATA / "clips"
TWO_PI = 2 * np.pi

# ---------------------------------------------------------------- 調色盤（notes\guide\pam_導讀.tex 導言區）
BG = "#12151C"
DRIVE = "#F2B640"     # 驅動 ω
REPEL = "#FF6B5A"     # 排斥
SYNC = "#3EC8B4"      # 同步
NOISE = "#5B6573"     # 噪音、座標軸
HYDRO = "#EDE6D6"     # 流體場 A、一般文字
GOOD = "#9BC53D"      # 核對相等
WAVE = "#B39DDB"      # 波／圖樣區
REGION = {"D": "#8FB8DE", "K": "#8FB8DE", "CW": "#F28C38", "C": "#F28C38", "CCW": "#7FD8B0",
          "A": "#E46F9A", "W": WAVE}


def phase_hex(theta):
    c = PR.phase_rgb(float(theta))
    return "#%02X%02X%02X" % tuple(int(round(255 * v)) for v in c)


# ---------------------------------------------------------------- 數據
_CACHE = {}


def _npz(name):
    """讀一次就整個放進記憶體（NpzFile 每次 d["x"] 都會重新解壓整個陣列，逐幀讀會非常慢）。"""
    if name in _CACHE:
        return _CACHE[name]
    for sub in ("prod", "p05"):
        f = DATA / sub / f"{name}.npz"
        if f.exists():
            with np.load(f) as z:
                _CACHE[name] = {k: z[k] for k in z.files}
            return _CACHE[name]
    raise FileNotFoundError(f"找不到 {name}.npz（codes\\data\\prod 或 p05）")


def why():
    """sims\\why_diff.py 小測試的結果（codes\\data\\why\\why.json）：和論文不同的原因。"""
    import json
    with open(DATA / "why" / "why.json", encoding="utf-8") as f:
        return json.load(f)


def clip_info(name):
    """dense 段的範圍（圈）、幀數、N、L 等。"""
    d = _npz(name)
    tf = d["t_frame"] / TWO_PI
    gap = np.diff(tf)
    dense = np.where(gap < 1 / 16)[0]
    a = float(tf[dense[0]]) if len(dense) else float(tf[-1])
    return dict(periods=(float(tf[0]), float(tf[-1])), dense=(a, float(tf[-1])), frames=len(tf),
                N=int(d["x"].shape[1]), L=float(d["L"]))


def _interp_frames(d, p0, p1, fps, period_sec):
    tf = d["t_frame"] / TWO_PI
    n = max(2, int(round((p1 - p0) * period_sec * fps)) + 1)
    ts = np.linspace(p0, p1, n)
    if ts[0] < tf[0] - 1e-6 or ts[-1] > tf[-1] + 1e-6:
        raise ValueError(f"範圍 {p0}–{p1} 圈超出數據 {tf[0]:.2f}–{tf[-1]:.2f}")
    L = float(d["L"])
    for t in ts:
        i = int(np.clip(np.searchsorted(tf, t) - 1, 0, len(tf) - 2))
        if tf[i + 1] - tf[i] > 1 / 16 + 1e-6:
            raise ValueError(f"{t:.2f} 圈附近只有稀疏幀（每 1/4 圈），請改用 dense 段：clip_info()")
        f = float(np.clip((t - tf[i]) / (tf[i + 1] - tf[i]), 0, 1))
        x0, y0 = d["x"][i].astype(float), d["y"][i].astype(float)
        dx = d["x"][i + 1] - x0
        dy = d["y"][i + 1] - y0
        dx -= L * np.round(dx / L)
        dy -= L * np.round(dy / L)
        th = (1 - f) * d["theta"][i] + f * d["theta"][i + 1]
        yield t, np.mod(x0 + f * dx, L), np.mod(y0 + f * dy, L), th


def _defect_marks(img, x, y, th, L, size, crop):
    """在影像上畫缺陷：+1 白圈、−1 黑圈（粗粒化格寬 2）。"""
    A = P.particle_field(x, y, th, L)
    q = P.defects(A)
    ng = A.shape[0]
    x0, y0, w = crop if crop is not None else (0.0, 0.0, L)
    k = size / w
    dr = ImageDraw.Draw(img)
    R = max(6, size // 60)
    for (iy, ix), s in np.ndenumerate(q):
        if s == 0:
            continue
        cx = ((ix + 1) * L / ng - x0) * k          # 方塊的右上角 = 繞圈的中心
        cy = size - ((iy + 1) * L / ng - y0) * k
        col = (255, 255, 255, 255) if s > 0 else (0, 0, 0, 255)
        dr.ellipse((cx - R, cy - R, cx + R, cy + R), outline=col, width=max(2, R // 3))
    return img


def _write_mp4(frames_iter, path, fps):
    import av
    tmp = path.with_suffix(".tmp.mp4")
    out = av.open(str(tmp), "w")
    st = None
    for img in frames_iter:
        if st is None:
            st = out.add_stream("libx264", rate=int(fps))
            st.width, st.height = img.size
            st.pix_fmt = "yuv420p"
            st.options = {"crf": "16", "preset": "medium"}
        fr = av.VideoFrame.from_image(img.convert("RGB"))
        for pk in st.encode(fr):
            out.mux(pk)
    for pk in st.encode():
        out.mux(pk)
    out.close()
    tmp.replace(path)
    return path


def _key(*args):
    return hashlib.md5(repr(args).encode()).hexdigest()[:10]


def clip(name, p0, p1, period_sec=1.4286, fps=30, size=720, crop=None, defects=False, ss=2, lam=0.05):
    """粒子 mp4（快取）。p0、p1：圈數（必須在 dense 段）；crop=(x0, y0, w) 拉近；回傳路徑（str）。"""
    CLIPS.mkdir(parents=True, exist_ok=True)
    path = CLIPS / f"{name}_{p0:g}-{p1:g}_{_key(name, p0, p1, period_sec, fps, size, crop, defects, ss, lam)}.mp4"
    if path.exists():
        return str(path)
    print(f"[pam_draw] 做影片 {path.name}（{(p1 - p0) * period_sec * fps:.0f} 幀，平行）…", flush=True)
    # 另開一個 python 行程平行畫幀（在 manimgl 裡直接開 multiprocessing 不安全）
    import json
    import subprocess
    args = json.dumps(dict(name=name, p0=p0, p1=p1, period_sec=period_sec, fps=fps, size=size, crop=crop,
                           defects=defects, ss=ss, lam=lam, path=str(path)))
    subprocess.run([sys.executable, str(Path(__file__)), "--build", args], check=True)
    return str(path)


def _render_one(a):
    x, y, th, L, lam, size, ss, crop, defects = a
    img = PR.particles(x, y, th, L, P.sigma(th, P.Params(lam=lam)), size=size, ss=ss, crop=crop)
    if defects:
        img = _defect_marks(img, x, y, th, L, size, crop)
    return img


def _build(a):
    from concurrent.futures import ProcessPoolExecutor
    import os
    d = _npz(a["name"])
    L = float(d["L"])
    crop = tuple(a["crop"]) if a["crop"] else None
    jobs = [(x, y, th, L, a["lam"], a["size"], a["ss"], crop, a["defects"])
            for _, x, y, th in _interp_frames(d, a["p0"], a["p1"], a["fps"], a["period_sec"])]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 4) - 2)) as ex:
        _write_mp4(ex.map(_render_one, jobs, chunksize=4), Path(a["path"]), a["fps"])


def still(name, frame=-1, size=720, crop=None, defects=False, lam=0.05):
    """單一幀 PNG（快取）。"""
    CLIPS.mkdir(parents=True, exist_ok=True)
    path = CLIPS / f"{name}_f{frame}_{_key(name, frame, size, crop, defects, lam)}.png"
    if path.exists():
        return str(path)
    d = _npz(name)
    L = float(d["L"])
    x, y, th = d["x"][frame].astype(float), d["y"][frame].astype(float), d["theta"][frame].astype(float)
    img = PR.particles(x, y, th, L, P.sigma(th, P.Params(lam=lam)), size=size, ss=2, crop=crop)
    if defects:
        img = _defect_marks(img, x, y, th, L, size, crop)
    img.convert("RGB").save(path)
    return str(path)


def _amp_rgb(a, amax):
    """|A| → 由背景色到象牙色。"""
    s = np.clip(a / amax, 0, 1)[..., None]
    bg = np.array([0x12, 0x15, 0x1C]) / 255
    hi = np.array([0xED, 0xE6, 0xD6]) / 255
    return bg * (1 - s) + hi * s


def hydro_clip(name, t0, t1, sec_per_unit=0.25, fps=30, size=720, kind="phase", defects=True):
    """流體場 A 的 mp4（快取）：kind="phase" 用相位色環、"amp" 用 |A|。t0、t1：模擬時間；sec_per_unit：畫面秒／模擬時間。
    幀之間不內插（取最近的一幀；數據每 0.25 一幀）。defects：phase 圖上畫 +1 白圈、−1 黑圈。"""
    CLIPS.mkdir(parents=True, exist_ok=True)
    path = CLIPS / f"{name}_{kind}_{t0:g}-{t1:g}_{_key(name, t0, t1, sec_per_unit, fps, size, kind, defects)}.mp4"
    if path.exists():
        return str(path)
    d = _npz(name)
    T, A = d["t"], d["A"]
    n = max(2, int(round((t1 - t0) * sec_per_unit * fps)) + 1)
    amax = float(np.percentile(np.abs(A[len(A) // 2:]), 99))

    def gen():
        for t in np.linspace(t0, t1, n):
            i = int(np.clip(np.searchsorted(T, t), 0, len(T) - 1))
            F = A[i]
            rgb = PR.phase_rgb(np.angle(F)) if kind == "phase" else _amp_rgb(np.abs(F), amax)
            img = Image.fromarray((np.flipud(rgb) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
            if defects and kind == "phase":
                q = P.defects(F)
                ng = F.shape[0]
                dr = ImageDraw.Draw(img)
                R = max(6, size // 60)
                for (iy, ix), s in np.ndenumerate(q):
                    if s:
                        cx, cy = (ix + 1) * size / ng, size - (iy + 1) * size / ng
                        col = (255, 255, 255) if s > 0 else (0, 0, 0)
                        dr.ellipse((cx - R, cy - R, cx + R, cy + R), outline=col, width=max(2, R // 3))
            yield img
    print(f"[pam_draw] 做影片 {path.name}（{n} 幀）…", flush=True)
    return str(_write_mp4(gen(), path, fps))


# ---------------------------------------------------------------- manim 物件（import manimlib 放在函式裡，讓上面的函式不需要 manim）
def video(path, height=6.0):
    from manimlib import VideoMobject
    return VideoMobject(path, height=height)


def phase_wheel(radius=1.0, width=0.18, n=72):
    from manimlib import VGroup, AnnularSector
    g = VGroup()
    for k in range(n):
        a = TWO_PI * k / n
        g.add(AnnularSector(inner_radius=radius - width, outer_radius=radius, angle=TWO_PI / n * 1.02,
                            start_angle=a, fill_color=phase_hex(a + np.pi / n), fill_opacity=1, stroke_width=0))
    return g


def wheel_pointer(wheel, theta_tracker, color=HYDRO, stroke_width=4):
    from manimlib import Line
    c = wheel.get_center().copy()
    r = wheel.get_width() / 2 * 0.78

    def upd(m):
        th = theta_tracker.get_value()
        m.put_start_and_end_on(c, c + r * np.array([math.cos(th), math.sin(th), 0]))
        return m
    ln = Line(c, c + r * np.array([1.0, 0, 0]), color=color, stroke_width=stroke_width)
    ln.add_updater(upd)
    upd(ln)
    return ln


def breathing_disc(theta_tracker, r0=1.0, lam=0.2, center=None):
    """半徑 r0(1+λ sinθ)/(1+λ)（最大是 r0）、顏色 = phase_hex(θ)。"""
    from manimlib import Circle, ORIGIN
    c = np.array(center if center is not None else ORIGIN, float)

    def upd(m):
        th = theta_tracker.get_value()
        r = r0 * (1 + lam * math.sin(th)) / (1 + lam)
        m.become(Circle(radius=r, fill_color=phase_hex(th), fill_opacity=1, stroke_width=0).move_to(c))
        return m
    disc = Circle(radius=r0)
    disc.add_updater(upd)
    upd(disc)
    return disc


def check():
    assert phase_hex(0) == "#F2B640", phase_hex(0)
    assert abs(PR.phase_rgb(TWO_PI) - PR.phase_rgb(0)).max() < 1e-12
    info = clip_info("p06_turb")
    assert info["dense"][1] - info["dense"][0] >= 13.9, info
    d = _npz("p03_sync")
    fr = list(_interp_frames(d, 39.0, 39.1, 30, 1.4286))
    assert len(fr) == 5
    print("pam_draw.check 通過：色環、dense 段、內插")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--build":
        import json
        _build(json.loads(sys.argv[2]))
    else:
        check()
