"""
p06_waves.py —— P06 形變波（P06Waves）

四種波各約 11 秒（平面、螺旋、同心圓、缺陷紊流）→ 拉近螺旋中心，沿一圈數相位（繞一圈多 2π，拓撲荷 +1）
→ 紊流裡缺陷對數隨時間 → 拉近「七顆一朵」：七個相位在色輪上錯開。數據：codes\\data\\prod\\p06_*.npz（本系列自訂參數）。
執行（在 combkit\\ 內）：python tools/render_check.py <codes>/scenes/p06_waves.py P06Waves --config <codes>/custom_config.yml --tile 480
"""
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "combkit"))   # 和本專案並排的 projects\combkit

import numpy as np  # noqa: E402
from manimlib import *  # noqa: E402,F403

from combkit.draw.scene_base import ChuScene  # noqa: E402
from combkit.draw.styles import zh, mixed  # noqa: E402
from utils import pam as P  # noqa: E402
from utils import pam_draw as PD  # noqa: E402
from utils import pam_sound as PS  # noqa: E402
from utils import pam_voice as PV  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"
PER = 1.4286
# 四種波：(npz, 圈 p0, p1, 名稱, 缺陷標記, 字幕 1, 字幕 2)
WAVES = [
    ("p06_plane", 48.0, 55.7, "平面波", False),
    ("p06_spiral", 30.0, 37.7, "螺旋", True),
    ("p06_target", 31.8, 36.0, "同心圓", False),       # 2026-11-18 改：兩次圓環爆發（32.5、34.8 圈），半速播
    ("p06_turb", 50.0, 57.7, "缺陷紊流", True),
]
SPEED = {"p06_target": 2 * PER}   # 畫面上一圈幾秒（預設 PER）；同心圓每次只亮約半圈，放慢才看得清楚
SPIRAL_FRAME = 360            # p06_spiral 第 36.0 圈
SP_C = (30.0, 46.0)           # 那一幀的 +1 缺陷（粗粒化格點的角）
SP_CROP = (23.0, 39.0, 14.0)
RING_R, RING_N = 4.0, 16
FL_T0, FL_T1 = 52.0, 56.0     # 七顆一朵：p06_turb 第 52–56 圈
FL_NEAR = (31.3, 59.1)        # 一個 −1 缺陷旁邊


def wrap(d):
    return (d + np.pi) % TAU - np.pi


def frame_of(d, period):
    return int(np.argmin(abs(d["t_frame"] / TAU - period)))


def info(name):
    d = PD._npz(name)
    h = len(d["nu"]) // 2
    q = P.particle_defects(d["x"][-1], d["y"][-1], d["theta"][-1], float(d["L"]))
    return dict(rho=float(d["rho0"]), N=int(d["N"]), eps=int(d["eps"]), mu_th=float(d["mu_th"]), init=str(d["init"]),
                nu=float(d["nu"][h:].mean()), pairs=q)


def ring_phases():
    d = PD._npz("p06_spiral")
    L = float(d["L"])
    i = SPIRAL_FRAME
    x, y, th = d["x"][i].astype(float), d["y"][i].astype(float), d["theta"][i].astype(float)
    ang = np.linspace(0, TAU, RING_N, endpoint=False)
    ph = []
    for a in ang:
        px, py = SP_C[0] + RING_R * np.cos(a), SP_C[1] + RING_R * np.sin(a)
        dx = wrap((x - px) / L * TAU) * L / TAU
        dy = wrap((y - py) / L * TAU) * L / TAU
        ph.append(np.angle(np.exp(1j * th[dx ** 2 + dy ** 2 < 1.44]).mean()))
    ph = np.array(ph)
    steps = wrap(np.diff(np.r_[ph, ph[0]]))
    return ang, ph, steps


@lru_cache(None)
def turb_pairs():
    d = PD._npz("p06_turb")
    L = float(d["L"])
    tp = d["t_frame"] / TAU
    pairs = np.array([P.particle_defects(d["x"][k], d["y"][k], d["theta"][k], L)[0] for k in range(len(tp))])
    return tp, pairs


def flower():
    d = PD._npz("p06_turb")
    L = float(d["L"])
    i = frame_of(d, FL_T0)
    x, y = d["x"][i].astype(float), d["y"][i].astype(float)
    dx = wrap((x - FL_NEAR[0]) / L * TAU) * L / TAU
    dy = wrap((y - FL_NEAR[1]) / L * TAU) * L / TAU
    c = int(np.argmin(dx ** 2 + dy ** 2))
    dx = wrap((x - x[c]) / L * TAU) * L / TAU
    dy = wrap((y - y[c]) / L * TAU) * L / TAU
    nn = np.argsort(dx ** 2 + dy ** 2)[:7]
    k0, k1 = frame_of(d, FL_T0), frame_of(d, FL_T1)
    tp = d["t_frame"][k0:k1 + 1] / TAU
    th = np.unwrap(d["theta"][k0:k1 + 1][:, nn].astype(float), axis=0)
    spread = float(np.degrees(max(abs(wrap(th[0, a] - th[0, b])) for a in range(7) for b in range(7))))
    return i, (float(x[c]), float(y[c])), dx[nn], dy[nn], tp, th, spread


def sync_spread():
    d = PD._npz("rho1.40_eps10")
    L = float(d["L"])
    x, y, th = d["x"][-1].astype(float), d["y"][-1].astype(float), d["theta"][-1].astype(float)
    dx = wrap((x - 20.0) / L * TAU) * L / TAU
    dy = wrap((y - 20.0) / L * TAU) * L / TAU
    c = int(np.argmin(dx ** 2 + dy ** 2))
    dx = wrap((x - x[c]) / L * TAU) * L / TAU
    dy = wrap((y - y[c]) / L * TAU) * L / TAU
    nn = np.argsort(dx ** 2 + dy ** 2)[:7]
    return float(np.degrees(max(abs(wrap(th[a] - th[b])) for a in nn for b in nn)))


def check_math():
    w = PD.why()["T4"]                                                     # 小測試（sims\why_diff.py T4）
    assert w["Dth"] == [0.1, 0.3] and w["births"] == [0, 0] and w["periods"] == 30
    for name, p0, p1, _, _ in WAVES:
        a, b = PD.clip_info(name)["dense"]
        assert a <= p0 and p1 <= b, (name, a, b)
    I = {n: info(n) for n, *_ in WAVES}
    assert I["p06_plane"]["init"] == "planar" and I["p06_plane"]["pairs"] == (0, 0)
    assert round(I["p06_plane"]["nu"], 2) == 0.66 and I["p06_plane"]["rho"] == 1.7 and I["p06_plane"]["N"] == 4000
    S = PD._npz("rho1.70_eps10")
    assert round(float(S["nu"][len(S["nu"]) // 2:].mean()), 2) == 0.31
    assert I["p06_spiral"]["init"] == "spiral" and I["p06_spiral"]["pairs"] == (1, 1) and I["p06_spiral"]["N"] == 16000
    assert I["p06_target"]["init"] == "random" and I["p06_target"]["mu_th"] == 1.0 and I["p06_target"]["pairs"] == (0, 0)
    assert I["p06_turb"]["init"] == "random" and I["p06_turb"]["N"] == 16000 and I["p06_turb"]["pairs"] == (5, 5)
    assert all(v["eps"] == 10 for v in I.values())
    # 螺旋中心那一幀：+1 缺陷在 SP_C，一圈相位多 2π
    d = PD._npz("p06_spiral")
    q = P.defects(P.particle_field(d["x"][SPIRAL_FRAME], d["y"][SPIRAL_FRAME], d["theta"][SPIRAL_FRAME], float(d["L"])))
    ng = q.shape[0]
    pos = [((ix + 1) * 100.0 / ng, (iy + 1) * 100.0 / ng, s) for (iy, ix), s in np.ndenumerate(q) if s]
    assert (SP_C[0], SP_C[1], 1) in pos and len(pos) == 2
    _, _, steps = ring_phases()
    assert abs(steps.sum() - TAU) < 1e-9 and np.abs(steps).max() < np.radians(60)
    tp, pairs = turb_pairs()
    assert pairs[0] == 385 and pairs[-1] == 5 and pairs[tp > 25.1].max() == 5 and pairs[(tp > 5) & (tp < 10)].max() == 9
    assert np.all(np.diff(pairs[tp > 5]) <= 0)         # 5 圈以後只減不增：只看到湮滅
    *_, spread = flower()
    assert 55 < spread < 75, spread
    assert sync_spread() < 15


# ---------------------------------------------------------------- 2 四種波
def wave_panel(name, title, I, extra):
    t = zh(title, font_size=40, color=PD.WAVE)
    rows = [mixed(f"$\\rho_0={I['rho']:.1f}$", "，", f"$N={I['N']}$", font_size=24, color=PD.HYDRO),
            mixed(f"$\\varepsilon={I['eps']}$", "，", f"$\\mu_\\theta={I['mu_th']:.1f}$", font_size=24, color=PD.HYDRO),
            zh("初值刻意設定" if I["init"] != "random" else "隨機初值", font_size=24,
               color=PD.DRIVE if I["init"] != "random" else PD.HYDRO)]
    rows += extra
    g = VGroup(t, *rows).arrange(DOWN, aligned_edge=LEFT, buff=0.22)
    g.move_to(RIGHT * 4.3 + UP * 0.6).align_to(RIGHT * 1.75, LEFT)
    return g


def play_clip(scene, vid, dur, lines):
    """影片用 updater 跟著場景時間播；播放時依序念 lines（每項是 (parts, kw)）。"""
    t0 = scene.get_time()
    vid.play_from(0)
    for parts, kw in lines:
        PV.say(scene, *parts, wait=False, **kw)
    left = t0 + dur - scene.get_time()
    if left > 0.02:
        scene.wait(left)
    vid.clear_updaters()


def beat_waves(scene):
    PS.cue(scene, "question")
    PV.say(scene, "沒有化學反應，波從哪裡來？")
    I = {n: info(n) for n, *_ in WAVES}
    S = PD._npz("rho1.70_eps10")
    nu_hom = float(S["nu"][len(S["nu"]) // 2:].mean())
    durs = [(p1 - p0) * SPEED.get(n, PER) for n, p0, p1, _, _ in WAVES]
    PS.bed(scene, "wave_bed", duration=sum(durs) + 4 * 1.2 + 2.0)
    extras = {
        "p06_plane": [mixed("$\\langle\\nu\\rangle=" + f"{I['p06_plane']['nu']:.2f}" + "$", font_size=24, color=PD.GOOD),
                      mixed("均勻態 ", "$\\langle\\nu\\rangle=" + f"{nu_hom:.2f}" + "$", font_size=24, color=PD.NOISE)],
        "p06_spiral": [mixed("白圈 ", "$+1$", "、黑圈 ", "$-1$", font_size=22, color=PD.HYDRO)],
        "p06_target": [mixed("$\\langle\\nu\\rangle=" + f"{I['p06_target']['nu']:.2f}" + "$", font_size=24, color=PD.HYDRO)],
        "p06_turb": [zh(f"最後 {I['p06_turb']['pairs'][0]} 對缺陷", font_size=24, color=PD.HYDRO)],
    }
    lines = {
        "p06_plane": [(["平面波：初值刻意設成沿 ", "$x$", " 方向轉兩圈"], dict(speak="平面波：初值刻意設成沿 x 方向轉兩圈")),
                      (["有波時大家轉得比較快：", "$\\langle\\nu\\rangle$", f" 是 {I['p06_plane']['nu']:.2f}，均勻態只有 {nu_hom:.2f}"],
                       dict(speak=f"有波時大家轉得比較快：nu 的平均是 {I['p06_plane']['nu']:.2f}，均勻態只有 {nu_hom:.2f}"))],
        "p06_spiral": [(["螺旋：初值刻意種了一對正負缺陷"], {}),
                       (["40 圈裡兩個缺陷都停在原處，不停放出螺旋波"], {})],
        "p06_target": [(["同心圓：隨機初值，", "$\\mu_\\theta$", " 改成 1（本系列自訂）"],
                        dict(speak="同心圓：隨機初值，mu theta 改成 1，本系列自訂")),
                       (["之後每兩圈多冒出一個圓環波，往外擴散（半速）"], {})],
        "p06_turb": [(["缺陷紊流：16000 顆、隨機初值，自己長出來"], {}),
                     (["白圈、黑圈是正負缺陷，它們一直在動"], {})],
    }
    vid = panel = None
    for (name, p0, p1, title, dfl), dur in zip(WAVES, durs):
        new = PD.video(PD.clip(name, p0, p1, defects=dfl, period_sec=SPEED.get(name, PER)),
                       height=5.6).move_to(LEFT * 2.6 + UP * 0.45)
        newp = wave_panel(name, title, I[name], extras[name])
        PS.cue(scene, "wave")
        if vid is None:
            scene.play(FadeIn(new), FadeIn(newp), run_time=0.6)
        else:
            scene.play(FadeOut(vid), FadeOut(panel), FadeIn(new), FadeIn(newp), run_time=0.6)
        vid, panel = new, newp
        play_clip(scene, vid, dur, lines[name])
    PV.wait_voice(scene)
    scene.play(FadeOut(vid), FadeOut(panel), run_time=0.5)


# ---------------------------------------------------------------- 3 螺旋中心繞一圈、缺陷對數
def beat_winding(scene):
    PS.cue(scene, "zoom")
    H = 5.0
    c = LEFT * 3.0 + UP * 0.35
    img = ImageMobject(PD.still("p06_spiral", frame=SPIRAL_FRAME, crop=SP_CROP, defects=True)).set_height(H).move_to(c)
    x0, y0, w = SP_CROP

    def to_screen(px, py):
        return c + np.array([((px - x0) / w - 0.5) * H, ((py - y0) / w - 0.5) * H, 0.0])
    PV.say(scene, "拉近螺旋的中心：白圈就是那個缺陷", wait=False)
    scene.play(FadeIn(img, scale=0.8), run_time=0.8)
    ang, ph, steps = ring_phases()
    ctr = to_screen(*SP_C)
    rad = RING_R / w * H
    ring = Circle(radius=rad, stroke_color=WHITE, stroke_width=2.5).move_to(ctr)
    arrows = VGroup()
    for a, p in zip(ang, ph):
        q = ctr + rad * np.array([np.cos(a), np.sin(a), 0])
        v = 0.32 * np.array([np.cos(p), np.sin(p), 0])
        arrows.add(Arrow(q - v, q + v, buff=0, thickness=3.0, fill_color=WHITE))
    wheel = PD.phase_wheel(1.15).move_to(RIGHT * 3.6 + UP * 0.9)
    cum = np.r_[0.0, np.cumsum(steps)]                 # 沿圈累積的相位變化
    tr = ValueTracker(0.0)                             # 0 → RING_N

    def local_phase():
        s = tr.get_value()
        k = int(min(np.floor(s), RING_N - 1))
        return ph[0] + cum[k] + (s - k) * steps[k]
    th_tr = ValueTracker(float(ph[0]))
    ptr = PD.wheel_pointer(wheel, th_tr)
    th_tr.add_updater(lambda m: m.set_value(local_phase()))
    walker = Dot(radius=0.1, fill_color=PD.DRIVE)
    walker.add_updater(lambda m: m.move_to(ctr + rad * np.array([np.cos(TAU * tr.get_value() / RING_N),
                                                                    np.sin(TAU * tr.get_value() / RING_N), 0])))
    deg = DecimalNumber(0, num_decimal_places=0, font_size=40, color=PD.HYDRO)
    deg.add_updater(lambda m: m.set_value(np.degrees(local_phase() - ph[0])))
    deg_lab = VGroup(zh("累積的相位變化", font_size=24, color=PD.HYDRO), VGroup(deg, Tex(r"{}^\circ", font_size=40)).arrange(RIGHT, buff=0.05))
    deg_lab.arrange(DOWN, buff=0.15).move_to(RIGHT * 3.6 + DOWN * 1.2)
    PV.wait_voice(scene)
    PV.say(scene, "沿著一圈取 16 個位置，每根箭頭是那裡的局部相位", wait=False)
    PS.cue_series(scene, "dot", [0.4 + 0.08 * k for k in range(RING_N)])
    scene.play(ShowCreation(ring), LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.15), run_time=1.6)
    scene.add(th_tr)
    scene.play(FadeIn(wheel), FadeIn(ptr), FadeIn(walker), FadeIn(deg_lab), run_time=0.6)
    PV.wait_voice(scene)
    PV.say(scene, "繞著走一圈，看色輪上的指針", wait=False)
    PS.cue(scene, "wind", at=6.0 - 0.3)
    scene.play(tr.animate.set_value(RING_N), run_time=6.0, rate_func=linear)
    for m in (th_tr, walker, deg):
        m.clear_updaters()
    deg.set_value(round(np.degrees(cum[-1])))
    res = mixed("繞一圈多了 ", "$2\\pi$", "：拓撲荷 ", "$+1$", font_size=30, color=PD.GOOD).move_to(RIGHT * 3.6 + DOWN * 2.15)
    PS.cue(scene, "correct")
    scene.play(FadeIn(res), run_time=0.5)
    PV.say(scene, "回到起點，相位多轉了 ", "$2\\pi$", "：這就是拓撲荷 ", "$+1$",
           speak="回到起點，相位多轉了 2 pi：這就是拓撲荷 正 1")
    PV.say(scene, "另一個缺陷反過來轉，荷是 ", "$-1$", speak="另一個缺陷反過來轉，荷是 負 1")
    scene.clear_stage()


def beat_pairs(scene):
    tp, pairs = turb_pairs()
    ax = Axes(x_range=(0, 60, 10), y_range=(0, 3, 1), width=9.0, height=3.6,
              axis_config=dict(stroke_color=PD.NOISE, stroke_width=2, include_tip=False)).move_to(UP * 0.5 + RIGHT * 0.3)
    xl = VGroup(*[Tex(f"{v}", font_size=22).next_to(ax.c2p(v, 0), DOWN, buff=0.1) for v in range(0, 61, 10)])
    yl = VGroup(*[Tex(f"{10 ** v}", font_size=22).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in range(3)])
    xt = zh("圈", font_size=24, color=PD.HYDRO).next_to(ax.c2p(60, 0), RIGHT, buff=0.15)
    yt = zh("缺陷對數（對數刻度）", font_size=24, color=PD.HYDRO).next_to(ax.c2p(0, 3), UP, buff=0.15)
    pts = [ax.c2p(a, np.log10(b)) for a, b in zip(tp, pairs)]
    curve = VMobject(stroke_color=PD.WAVE, stroke_width=3).set_points_as_corners(pts)
    PV.say(scene, "缺陷紊流裡，缺陷的對數怎麼隨時間變？", wait=False)
    scene.play(FadeIn(ax), FadeIn(xl), FadeIn(yl), FadeIn(xt), FadeIn(yt), run_time=0.6)
    # ShowCreation 的進度和曲線長度成正比：用長度換算每次對數改變（湮滅）的時刻
    seg = np.linalg.norm(np.diff(np.array(pts), axis=0), axis=1)
    frac = np.r_[0.0, np.cumsum(seg)] / seg.sum()
    rt = 6.0
    ch = np.nonzero(np.diff(pairs))[0] + 1
    PS.cue_series(scene, "defect", [rt * frac[k] for k in ch], max_n=12)
    scene.play(ShowCreation(curve), run_time=rt, rate_func=linear)
    a0 = mixed(f"{pairs[0]} 對", font_size=24, color=PD.HYDRO).next_to(pts[0], RIGHT, buff=0.15)
    a1 = mixed(f"{pairs[-1]} 對", font_size=24, color=PD.HYDRO).next_to(pts[-1], UP, buff=0.15)
    scene.play(FadeIn(a0), FadeIn(a1), run_time=0.4)
    PV.wait_voice(scene)
    PV.say(scene, f"最初幾圈：{pairs[0]} 對很快成對湮滅，剩下幾對")
    PV.say(scene, f"25 圈以後一直是 {pairs[-1]} 對：缺陷在動，但沒有新的成對出生")
    PV.say(scene, "論文說缺陷不停成對生滅；本系列 60 圈內只看到湮滅")
    PV.say(scene, "小測試把相位噪音加大三倍，30 圈內也沒有新生的缺陷對；原因還沒找到")
    scene.clear_stage()


# ---------------------------------------------------------------- 4 七顆一朵
def follow(tr, tp, col):
    def upd(m):
        m.set_value(float(np.interp(tr.get_value(), tp, col)))
    return upd


def beat_flower(scene):
    i, (cx, cy), ddx, ddy, tp, th, spread = flower()
    w = 5.0
    H = 4.8
    c = LEFT * 3.2 + UP * 0.35
    img = ImageMobject(PD.still("p06_turb", frame=i, crop=(cx - w / 2, cy - w / 2, w))).set_height(H).move_to(c)
    rings = VGroup(*[Circle(radius=0.45 / w * H, stroke_color=WHITE, stroke_width=3).move_to(
        c + np.array([ddx[k] / w * H, ddy[k] / w * H, 0])) for k in range(7)])
    PS.cue(scene, "zoom")
    PV.say(scene, "再拉近到「七顆一朵」：一顆粒子和六個鄰居", wait=False)
    scene.play(FadeIn(img, scale=0.8), run_time=0.8)
    scene.play(ShowCreation(rings), run_time=0.8)
    PV.wait_voice(scene)
    wheel = PD.phase_wheel(1.4).move_to(RIGHT * 3.4 + UP * 0.6)
    tr = ValueTracker(float(tp[0]))
    ptrs = VGroup()
    for k in range(7):
        t_k = ValueTracker(float(th[0, k]))
        t_k.add_updater(follow(tr, tp, th[:, k]))
        scene.add(t_k)
        ptrs.add(PD.wheel_pointer(wheel, t_k, color=WHITE, stroke_width=3))
    lab = zh(f"七個相位最多差 {spread:.0f} 度", font_size=26, color=PD.HYDRO).next_to(wheel, DOWN, buff=0.35)
    lab2 = zh(f"同步態的一朵只差 {sync_spread():.0f} 度", font_size=22, color=PD.NOISE).next_to(lab, DOWN, buff=0.15)
    scene.play(FadeIn(wheel), FadeIn(ptrs), FadeIn(lab), FadeIn(lab2), run_time=0.7)
    PV.say(scene, "七個相位在色輪上錯開，不再擠成一根指針", wait=False)
    rt = (FL_T1 - FL_T0) * PER
    hits = []
    for k in range(7):
        hits += PS.phase_hits(list((tp - FL_T0) * PER), list(th[:, k]))
    PS.cue_series(scene, "beat", hits, gain=-8.0, min_gap=0.1)
    scene.play(tr.animate.set_value(FL_T1), run_time=rt, rate_func=linear)
    PV.wait_voice(scene)
    PV.say(scene, "畫面定格；指針是這七顆接下來 4 圈的相位：心跳也散開了")
    scene.clear_stage()
    PS.cue(scene, "close")
    PV.say(scene, "波是同步與排斥拔河的和局。", color=PD.SYNC)
    scene.wait(0.6)


class P06Waves(ChuScene):
    def construct(self):
        self.show_header("P06 形變波")
        check_math()
        beat_waves(self)
        beat_winding(self)
        beat_pairs(self)
        beat_flower(self)
