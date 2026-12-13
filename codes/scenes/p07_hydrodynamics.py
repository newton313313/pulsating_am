"""
p07_hydrodynamics.py —— P07 流體力學（P07Hydrodynamics）

粗粒化 A = Σ e^{iθ}（局部的箭頭相加）→ 式 (7) 逐項上色 → 規範對稱：相位一起轉 Φ，同步不變、重疊會變（c 項打破）
→ 均勻解 R² = α/g_r、ψ' = Ω − cF(ψ)：Ω 變號（CW → CCW）與又一塊搓衣板 → 本系列自訂參數的流體相圖（四區）。
數據：codes\\data\\prod\\p06_turb.npz（粗粒化示範）、p07_map.npz（相圖）；其餘由 utils.pam 解析算。
執行（在 combkit\\ 內）：python tools/render_check.py <codes>/scenes/p07_hydrodynamics.py P07Hydrodynamics --config <codes>/custom_config.yml --tile 480
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "combkit"))   # 和本專案並排的 projects\combkit

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from manimlib import *  # noqa: E402,F403

from combkit.draw.scene_base import ChuScene  # noqa: E402
from combkit.draw.styles import zh, mixed  # noqa: E402
from utils import pam as P  # noqa: E402
from utils import pam_draw as PD  # noqa: E402
from utils import pam_sound as PS  # noqa: E402
from utils import pam_voice as PV  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"
CG_FRAME_PERIOD = 52.0           # 粗粒化示範：p06_turb 第 52 圈
CG_BOX = (44.0, 30.0, 3.0)       # 方格 (x0, y0, 邊長)
CG_VIEW = 8.0                    # 拉近窗口的邊長
WB = [(2.0, 1.3), (2.0, 1.38)]   # 搓衣板示範：(ε̄, ρ0)，前者 CW、後者 A
CODE = {"D": 0, "CW": 1, "CCW": 2, "A": 3}


def wrap(d):
    return (d + np.pi) % TAU - np.pi


def hydro_params():
    z = np.load(DATA / "prod" / "p07_map.npz")
    h = P.Hydro(omega=float(z["omega"]), lam=float(z["lam"]), D=float(z["D"]), c0=float(z["c0"]), n=float(z["n"]),
                noise=float(z["noise"]))
    return h, z["rho"], z["eb"], z["label"]


def cg_patch():
    d = PD._npz("p06_turb")
    i = int(np.argmin(abs(d["t_frame"] / TAU - CG_FRAME_PERIOD)))
    x, y, th = d["x"][i].astype(float), d["y"][i].astype(float), d["theta"][i].astype(float)
    x0, y0, s = CG_BOX
    m = (x >= x0) & (x < x0 + s) & (y >= y0) & (y < y0 + s)
    order = np.argsort(th[m])
    return i, th[m][order], float(abs(np.exp(1j * th[m]).mean()))


def wb_traj(eb, rho0, h, t_end, n=4000, psi0=0.0):
    """ψ' = Ω − cF(ψ) 從 ψ = psi0 積分（RK4）；回傳 t、ψ。"""
    R2, Om = P.hydro_homog(eb, rho0, h.D_th, h.omega)
    R = np.sqrt(R2)
    c = h.c(rho0)

    def f(p):
        return Om - c * P.hydro_F(p, R, eb, h)
    t = np.linspace(0, t_end, n + 1)
    dt = t[1] - t[0]
    ps = np.full(n + 1, float(psi0))
    for k in range(n):
        p = ps[k]
        k1 = f(p)
        k2 = f(p + dt / 2 * k1)
        k3 = f(p + dt / 2 * k2)
        k4 = f(p + dt * k3)
        ps[k + 1] = p + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return t, ps, f


def wb_period(eb, rho0, h):
    R2, Om = P.hydro_homog(eb, rho0, h.D_th, h.omega)
    psi = np.linspace(0, TAU, 20001)
    v = Om - h.c(rho0) * P.hydro_F(psi, np.sqrt(R2), eb, h)
    return float(getattr(np, "trapezoid", getattr(np, "trapz", None))(1 / v, psi))   # numpy 2.x 改名 trapezoid


def check_math():
    h, rho, eb, lab = hydro_params()
    assert h.D_th == 1.0 and h.omega == 2.0 and h.c0 == 0.0025 and h.n == 20 and h.lam == 0.05
    assert lab.shape == (241, 241) and abs(rho[0] - 0.5) < 1e-12 and abs(eb[-1] - 15) < 1e-12
    fr = [round(100 * float(np.mean(lab == v))) for v in range(4)]
    assert fr == [12, 17, 34, 37], fr
    for i, j in [(10, 10), (60, 120), (120, 60), (200, 200), (30, 180)]:
        assert CODE[P.hydro_state(eb[i], rho[j], h)[0]] == lab[i, j]
    R2, Om = P.hydro_homog(4.0, 1.0, 1.0, 2.0)
    assert abs(R2 - 1) < 1e-12 and abs(Om - 1) < 1e-12
    R2, Om = P.hydro_homog(8.0, 1.0, 1.0, 2.0)
    assert abs(R2 - 0.75) < 1e-12 and abs(Om + 1) < 1e-12
    assert abs(P.hydro_homog(6.0, 1.0, 1.0, 2.0)[1]) < 1e-12
    assert P.hydro_homog(2.0, 1.0, 1.0, 2.0)[0] == 0.0           # ε̄ρ0 = 2Dθ：剛好還沒有序
    assert P.hydro_state(*WB[0], h)[0] == "CW" and P.hydro_state(*WB[1], h)[0] == "A"
    T = wb_period(*WB[0], h)
    t, ps, _ = wb_traj(*WB[0], h, 2.2 * T)
    assert abs(np.interp(TAU, ps, t) - T) < 1e-3 * T             # 數值積分的週期 = ∫dψ/ψ'
    t, ps, f = wb_traj(*WB[1], h, 40.0, psi0=TAU)
    assert abs(f(ps[-1])) < 1e-6 and 0 < ps[-1] < TAU            # A：停在 ψ' = 0（凹槽裡）
    _, th, r = cg_patch()
    assert len(th) >= 10 and r > 0.8, (len(th), r)


# ---------------------------------------------------------------- 2 粗粒化與式 (7)
def arrow_chain(thetas, center, box):
    pts = [np.zeros(3)]
    for th in thetas:
        pts.append(pts[-1] + np.array([np.cos(th), np.sin(th), 0.0]))
    pts = np.array(pts)
    lo, hi = pts.min(0), pts.max(0)
    s = min(box[0] / max(hi[0] - lo[0], 1e-6), box[1] / max(hi[1] - lo[1], 1e-6), 0.5)
    pts = (pts - (lo + hi) / 2) * s + np.array(center)
    arrows = VGroup(*[Arrow(pts[k], pts[k + 1], buff=0, thickness=2.5, fill_color=PD.phase_hex(th))
                      for k, th in enumerate(thetas)])
    res = Arrow(pts[0], pts[-1], buff=0, thickness=5.0, fill_color=PD.HYDRO)
    return arrows, res


EQ_TERMS = [  # (Tex, 顏色, 字幕, 念法)
    (r"\Big(\frac{\bar\varepsilon\rho_0}{2}-D_\theta\Big)A", PD.SYNC, "線性增長：同步夠強，A 才會長大", None),
    (r"+\mathrm{i}\omega A", PD.DRIVE, "驅動：讓 A 的相位一直轉", None),
    (r"+D\nabla^2 A", PD.HYDRO, "擴散：鄰近的 A 互相拉平", None),
    (r"-\frac{\bar\varepsilon^2}{4(2D_\theta-\mathrm{i}\omega)}|A|^2A", PD.SYNC, "飽和：A 不會無限長大", None),
    (r"-\mathrm{i}c\,A\,F[A]", PD.REPEL, "c 項：排斥帶來的，跟著相位本身變", None),
    (r"+\sqrt{\rho_0 D_\theta}\,\Lambda", PD.NOISE, "最後是噪音", None),
]


def beat_coarse(scene):
    PS.cue(scene, "question")
    PV.say(scene, "上萬顆粒子，能不能只用一個場來描述？")
    i, th, r = cg_patch()
    x0, y0, s = CG_BOX
    cx, cy = x0 + s / 2, y0 + s / 2
    H = 4.4
    c = LEFT * 3.6 + UP * 0.6
    img = ImageMobject(PD.still("p06_turb", frame=i, crop=(cx - CG_VIEW / 2, cy - CG_VIEW / 2, CG_VIEW))).set_height(H).move_to(c)
    box = Square(side_length=s / CG_VIEW * H, stroke_color=WHITE, stroke_width=4).move_to(c)
    scene.play(FadeIn(img), run_time=0.6)
    PS.cue(scene, "zoom")
    scene.play(ShowCreation(box), run_time=0.5)
    PV.say(scene, f"取一個小方格：裡面 {len(th)} 顆粒子", wait=False)
    arrows, res = arrow_chain(th, RIGHT * 3.3 + UP * 0.6, (4.6, 3.6))
    lag = 0.12
    n = len(th)
    PS.cue_series(scene, "dot", [2.0 * k * lag / (1 + lag * (n - 1)) for k in range(n)])
    scene.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=lag), run_time=2.0)
    PV.wait_voice(scene)
    lab = Tex(r"A=\sum_j e^{\mathrm{i}\theta_j}", font_size=40).next_to(res, DOWN, buff=0.35)
    val = mixed("$|A|/n=" + f"{r:.2f}" + "$", font_size=26, color=PD.HYDRO).next_to(lab, DOWN, buff=0.2)
    PV.say(scene, "箭頭相加成一根：這就是那一格的場 A", wait=False)
    PS.cue(scene, "merge")
    scene.play(GrowArrow(res), FadeIn(lab), FadeIn(val), run_time=0.9)
    PV.wait_voice(scene)
    PV.say(scene, "A 的長度說明多整齊，A 的方向就是局部的相位")
    scene.clear_stage()
    # 式 (7)
    lhs = Tex(r"\partial_t A=", font_size=40)
    terms = [Tex(t, font_size=40) for t, *_ in EQ_TERMS]
    l1 = VGroup(lhs, *terms[:3]).arrange(RIGHT, buff=0.15)
    l2 = VGroup(*terms[3:]).arrange(RIGHT, buff=0.15)
    eq = VGroup(l1, l2).arrange(DOWN, buff=0.45, aligned_edge=LEFT).move_to(UP * 1.2)
    l2.shift(RIGHT * (lhs.get_width() + 0.15))
    fdef = Tex(r"F[A]=\mathrm{Re}\,A+\frac{\bar\varepsilon\lambda}{4}\,\mathrm{Im}\frac{A^2}{2D_\theta-\mathrm{i}\omega}",
               font_size=32).next_to(eq, DOWN, buff=0.5)
    PV.say(scene, "粒子的方程粗粒化以後，得到論文的式 (7)", wait=False)
    PS.cue(scene, "eq", at=1.4)
    scene.play(Write(eq), run_time=1.6)
    PV.wait_voice(scene)
    for tm, (_, col, line, sp) in zip(terms, EQ_TERMS):
        PS.cue(scene, "term")
        PV.say(scene, line, wait=False, **({"speak": sp} if sp else {}))
        scene.play(tm.animate.set_color(col), run_time=0.5)
        if col == PD.REPEL:
            scene.play(FadeIn(fdef, shift=0.1 * UP), run_time=0.5)
        PV.wait_voice(scene)
    scene.clear_stage()


# ---------------------------------------------------------------- 3 規範對稱
def phase_follow(phi, base):
    def upd(m):
        m.set_value(base + phi.get_value())
    return upd


def beat_gauge(scene):
    PV.say(scene, "先假設 ", "$c=0$", "：把所有相位一起轉一個角度 ", "$\\Phi$",
           speak="先假設 c 等於 0：把所有相位一起轉一個角度 大 phi")
    rule = Tex(r"A\to A\,e^{\mathrm{i}\Phi}", font_size=48).move_to(UP * 2.6)
    scene.play(Write(rule), run_time=0.8)
    phi = ValueTracker(0.0)
    bases = [0.0, 0.5, 1.0]
    d, r0, lam = 1.4, 0.8, 0.2
    centers = [LEFT * 4.8 + DOWN * 0.3 + RIGHT * d * k for k in range(3)]
    trs, discs = [], []
    for b, cc in zip(bases, centers):
        t = ValueTracker(b)
        t.add_updater(phase_follow(phi, b))
        scene.add(t)
        trs.append(t)
        discs.append(PD.breathing_disc(t, r0=r0, lam=lam, center=cc))
    wheel = PD.phase_wheel(1.25).move_to(RIGHT * 3.6 + DOWN * 0.3)
    ptrs = [PD.wheel_pointer(wheel, t, color=WHITE, stroke_width=3) for t in trs]

    def rad(t):
        return r0 * (1 + lam * np.sin(t)) / (1 + lam)
    a_num = DecimalNumber(d / (rad(bases[0]) + rad(bases[1])), num_decimal_places=2, font_size=34, color=PD.HYDRO)
    a_num.add_updater(lambda m: m.set_value(d / (rad(trs[0].get_value()) + rad(trs[1].get_value()))))
    a_row = VGroup(Tex(r"a=\frac{d}{\sigma_1+\sigma_2}=", font_size=34), a_num).arrange(RIGHT, buff=0.12)
    a_row.move_to(LEFT * 3.4 + DOWN * 2.0)
    note = mixed("示意：", "$\\lambda=0.2$", font_size=20, color=PD.NOISE).next_to(a_row, RIGHT, buff=0.5)
    scene.play(*[FadeIn(m) for m in discs], FadeIn(wheel), *[FadeIn(p) for p in ptrs], FadeIn(a_row), FadeIn(note),
               run_time=0.7)
    PV.say(scene, "相位差不變，所以同步項不變", wait=False)
    # 第一次開始重疊（a 降到 1 以下）的時刻
    rt = 7.0
    ss = np.linspace(0, 1, 2001)
    av = d / (rad(bases[0] + TAU * ss) + rad(bases[1] + TAU * ss))
    k = int(np.argmax(av < 1.0))
    PS.cue(scene, "rotate", at=0.0)
    PS.cue(scene, "rotate", at=3.0)
    if av[k] < 1.0 and k > 0:
        PS.cue(scene, "bump", at=rt * ss[k])
    scene.play(phi.animate.set_value(TAU), run_time=rt, rate_func=linear)
    PV.wait_voice(scene)
    PV.say(scene, "但粒子大小跟著相位變：轉一轉，重疊就不同了")
    PV.say(scene, "$c$", " 項來自排斥，它打破了這個對稱", speak="c 項來自排斥，它打破了這個對稱")
    for t in trs:
        t.clear_updaters()
    a_num.clear_updaters()
    scene.clear_stage()


# ---------------------------------------------------------------- 4 均勻解
def beat_homog(scene):
    PV.say(scene, "只看均勻的解：令 ", "$A=Re^{\\mathrm{i}\\psi}$", speak="只看均勻的解：令 A 等於 R e 的 i psi 次方")
    e1 = Tex(r"\dot R=R\,(\alpha-g_r R^2)\quad\Rightarrow\quad R^2=\frac{\alpha}{g_r}", font_size=38)
    e2 = Tex(r"\alpha=\frac{\bar\varepsilon\rho_0}{2}-D_\theta,\qquad g_r=\frac{2D_\theta\,\bar\varepsilon^2}{4(4D_\theta^2+\omega^2)}",
             font_size=32)
    e3 = Tex(r"\dot\psi=\Omega-c\,F(\psi),\qquad \Omega=\omega\Big(\frac{3}{2}-\frac{\bar\varepsilon\rho_0}{4D_\theta}\Big)",
             font_size=38)
    g = VGroup(e1, e2, e3).arrange(DOWN, buff=0.35).move_to(UP * 1.5)
    PS.cue(scene, "eq", at=1.0)
    scene.play(Write(e1), run_time=1.2)
    PV.say(scene, "長度 ", "$R$", " 和相位 ", "$\\psi$", " 分開了", wait=False, speak="長度 R 和相位 psi 分開了")
    scene.play(FadeIn(e2), run_time=0.6)
    PS.cue(scene, "eq", at=1.0)
    scene.play(Write(e3), run_time=1.2)
    PV.wait_voice(scene)
    PV.say(scene, "有序的條件：", "$\\bar\\varepsilon\\rho_0>2D_\\theta$", "，", "$\\alpha$", " 才是正的",
           speak="有序的條件：epsilon bar rho 0 大於 2 D theta，alpha 才是正的")
    # Ω 變號
    scene.play(g.animate.scale(0.75).to_edge(UP, buff=0.75), run_time=0.6)
    wheel = PD.phase_wheel(1.1).move_to(LEFT * 3.6 + DOWN * 0.9)
    s = ValueTracker(0.0)
    T, k = 8.0, 1.5
    psi = ValueTracker(0.0)
    psi.add_updater(lambda m: m.set_value(k * T * (1.5 * s.get_value() - 1.5 * s.get_value() ** 2)))
    scene.add(psi)
    ptr = PD.wheel_pointer(wheel, psi)

    def eb():
        return 3.0 + 6.0 * s.get_value()
    vals = VGroup(*[DecimalNumber(0, num_decimal_places=2, font_size=34, color=PD.HYDRO) for _ in range(3)])
    vals[0].add_updater(lambda m: m.set_value(eb()))
    vals[1].add_updater(lambda m: m.set_value(P.hydro_homog(eb(), 1.0, 1.0, 2.0)[0]))
    vals[2].add_updater(lambda m: m.set_value(P.hydro_homog(eb(), 1.0, 1.0, 2.0)[1]))
    names = [Tex(r"\bar\varepsilon=", font_size=34), Tex(r"R^2=", font_size=34), Tex(r"\Omega=", font_size=34)]
    rows = VGroup(*[VGroup(n_, v_).arrange(RIGHT, buff=0.12) for n_, v_ in zip(names, vals)])
    rows.arrange(DOWN, aligned_edge=LEFT, buff=0.25).move_to(RIGHT * 0.6 + DOWN * 0.9)
    cond = mixed("$c=0$", "、", "$D_\\theta=1$", "、", "$\\omega=2$", "、", "$\\rho_0=1$", font_size=24, color=PD.NOISE)
    cond.next_to(rows, UP, buff=0.35).align_to(rows, LEFT)
    names_note = mixed("$\\Omega>0$", " 叫 CW，", "$\\Omega<0$", " 叫 CCW（沿用論文）", font_size=20, color=PD.NOISE)
    names_note.next_to(wheel, DOWN, buff=0.3)
    scene.play(FadeIn(wheel), FadeIn(ptr), FadeIn(rows), FadeIn(cond), FadeIn(names_note), run_time=0.6)
    PV.say(scene, "把 ", "$\\bar\\varepsilon$", " 從 3 調到 9：", "$\\bar\\varepsilon\\rho_0=6D_\\theta$", " 時轉向反過來",
           wait=False, speak="把 epsilon bar 從 3 調到 9：epsilon bar rho 0 等於 6 D theta 時轉向反過來")
    PS.cue(scene, "flip", at=T * 0.5)
    scene.play(s.animate.set_value(1.0), run_time=T, rate_func=linear)
    for m in (psi, *vals):
        m.clear_updaters()
    PV.wait_voice(scene)
    PV.say(scene, "這條線論文沒有寫出來，是本系列自己推的")
    chk = VGroup()
    for e in (4.0, 8.0):
        R2, Om = P.hydro_homog(e, 1.0, 1.0, 2.0)
        chk.add(Tex(rf"\bar\varepsilon={e:g}:\quad R^2={R2:g},\quad \Omega={Om:g}", font_size=32))
    chk.set_color(PD.GOOD)
    chk.arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to(RIGHT * 4.3 + DOWN * 0.9)
    PS.cue(scene, "correct")
    scene.play(FadeIn(chk), run_time=0.6)
    PV.say(scene, "兩個核對例，和直接積分式 (7) 的結果相同")
    scene.clear_stage()
    beat_washboard(scene)


def beat_washboard(scene):
    h = hydro_params()[0]
    top = VGroup(mixed("粒子（P04）：", "$\\dot\\theta=\\omega-K\\cos\\theta$", font_size=30, color=PD.HYDRO),
                 mixed("流體：", "$\\dot\\psi=\\Omega-c\\,F(\\psi)$", font_size=30, color=PD.HYDRO)).arrange(RIGHT, buff=1.2)
    top.move_to(UP * 2.7)
    PV.say(scene, "有 ", "$c$", " 時，", "$\\psi$", " 的方程和 P04 的珠子是同一個樣子",
           speak="有 c 時，psi 的方程和 P04 的珠子是同一個樣子")
    scene.play(FadeIn(top), run_time=0.6)
    PV.say(scene, "又是一塊傾斜的搓衣板", wait=False)
    panels = []
    rt = 7.0
    T = wb_period(*WB[0], h)
    for k, (e, rho) in enumerate(WB):
        t_end = 2.2 * T
        t, ps, f = wb_traj(e, rho, h, t_end, psi0=0.0 if k == 0 else TAU)
        grid = np.linspace(0, 4 * np.pi, 801)
        v = f(grid)
        V = -np.r_[0.0, np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(grid))]
        Vn = (V - V.min()) / (V.max() - V.min())
        ax = Axes(x_range=(0, 4 * np.pi, np.pi), y_range=(0, 1, 0.5), width=5.4, height=2.8,
                  axis_config=dict(stroke_color=PD.NOISE, stroke_width=2, include_tip=False))
        ax.move_to(LEFT * 3.4 * (1 - 2 * k) + DOWN * 0.15)
        curve = VMobject(stroke_color=PD.HYDRO, stroke_width=3).set_points_as_corners(
            [ax.c2p(a, b) for a, b in zip(grid, Vn)])
        cls = P.hydro_state(e, rho, h)[0]
        ttl = mixed(f"$\\bar\\varepsilon={e:g}$", "，", f"$\\rho_0={rho:g}$", "：",
                    "CW 一直轉" if cls == "CW" else "A 卡住", font_size=24, color=PD.REGION[cls])
        ttl.next_to(ax, UP, buff=0.2)
        xt = Tex(r"\psi", font_size=30).next_to(ax.c2p(4 * np.pi, 0), RIGHT, buff=0.1)
        bead = Dot(radius=0.11, fill_color=PD.REGION[cls])
        panels.append(dict(ax=ax, curve=curve, ttl=ttl, xt=xt, bead=bead, t=t, ps=ps, grid=grid, Vn=Vn, cls=cls))
    scene.play(*[FadeIn(VGroup(p["ax"], p["curve"], p["ttl"], p["xt"])) for p in panels], run_time=0.6)
    tr = ValueTracker(0.0)          # 0 → 1：模擬時間 0 → t_end（兩塊板子用同一個比例）

    def bead_upd(p):
        def upd(m):
            tt = tr.get_value() * p["t"][-1]
            ps_ = float(np.interp(tt, p["t"], p["ps"]))
            ps_ = float(np.clip(ps_, 0, 4 * np.pi))
            m.move_to(p["ax"].c2p(ps_, float(np.interp(ps_, p["grid"], p["Vn"]))) + UP * 0.11)
        return upd
    for p in panels:
        p["bead"].add_updater(bead_upd(p))
        scene.add(p["bead"])
    # CW：每滾過一個凹槽（ψ 增加 2π）一聲 tick；A：停下的時刻 stuck
    p0, p1 = panels
    ticks = [rt * float(np.interp(TAU * m, p0["ps"], p0["t"])) / p0["t"][-1] for m in (1, 2) if p0["ps"][-1] > TAU * m]
    PS.cue_series(scene, "tick", ticks)
    v1 = np.gradient(p1["ps"], p1["t"])
    k_stop = int(np.argmax(np.abs(v1) < 0.02 * np.abs(v1).max()))
    PS.cue(scene, "stuck", at=rt * p1["t"][k_stop] / p1["t"][-1])
    scene.play(tr.animate.set_value(1.0), run_time=rt, rate_func=linear)
    for p in panels:
        p["bead"].clear_updaters()
    PV.wait_voice(scene)
    PV.say(scene, "密度高一點，", "$c$", " 就大得把凹槽撐出來：整片一起卡住",
           speak="密度高一點，c 就大得把凹槽撐出來：整片一起卡住")
    note = zh("縱軸各自縮放；兩塊板用同一個時間比例", font_size=20, color=PD.NOISE).move_to(DOWN * 2.3)
    scene.play(FadeIn(note), run_time=0.4)
    scene.wait(0.8)
    scene.clear_stage()


# ---------------------------------------------------------------- 5 流體相圖
def region_png(lab, v, color):
    out = DATA / "clips" / f"p07_region_{v}.png"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
        img = np.zeros(lab.shape + (4,), np.uint8)
        img[lab == v] = (*rgb, 235)
        Image.fromarray(np.flipud(img)).resize((482, 482), Image.NEAREST).save(out)
    return str(out)


def mini_axes(xr, yr, W, H, center):
    """不經過原點的座標軸（ManimGL 的 Axes 會把 y 軸畫在 x = 0）。"""
    o = np.array(center, float) - np.array([W / 2, H / 2, 0])

    def c2p(x, y):
        return o + np.array([(x - xr[0]) / (xr[1] - xr[0]) * W, (y - yr[0]) / (yr[1] - yr[0]) * H, 0])
    g = VGroup(Line(c2p(xr[0], yr[0]), c2p(xr[1], yr[0])), Line(c2p(xr[0], yr[0]), c2p(xr[0], yr[1])))
    g.set_stroke(PD.NOISE, 2)
    return g, c2p


def beat_map(scene):
    h, rho, eb, lab = hydro_params()
    ax, c2p = mini_axes((0.5, 2.0), (0.0, 15.0), 6.0, 4.4, LEFT * 2.3 + UP * 0.15)
    xl = VGroup(*[Tex(f"{v:g}", font_size=22).next_to(c2p(v, 0), DOWN, buff=0.1) for v in (0.5, 1.0, 1.5, 2.0)])
    yl = VGroup(*[Tex(f"{v}", font_size=22).next_to(c2p(0.5, v), LEFT, buff=0.1) for v in (0, 5, 10, 15)])
    xt = Tex(r"\rho_0", font_size=30).next_to(c2p(2.0, 0), RIGHT, buff=0.15)
    yt = Tex(r"\bar\varepsilon", font_size=30).next_to(c2p(0.5, 15), UP, buff=0.15)
    PV.say(scene, "最後畫出整張流體相圖：每一點用均勻解分類", wait=False)
    scene.play(FadeIn(VGroup(ax, xl, yl, xt, yt)), run_time=0.6)
    lo, hi = c2p(rho[0], eb[0]), c2p(rho[-1], eb[-1])
    names = {"D": "D 無序", "CW": "CW 轉動", "CCW": "CCW 反向轉動", "A": "A 卡住"}
    legend = VGroup()
    imgs = []
    for key in ("D", "CW", "CCW", "A"):
        v = CODE[key]
        im = ImageMobject(region_png(lab, v, PD.REGION[key]))
        im.stretch_to_fit_width(hi[0] - lo[0]).stretch_to_fit_height(hi[1] - lo[1]).move_to((lo + hi) / 2)
        imgs.append(im)
        pct = round(100 * float(np.mean(lab == v)))
        legend.add(VGroup(Square(0.28, fill_color=PD.REGION[key], fill_opacity=0.95, stroke_width=0),
                          zh(f"{names[key]}  {pct}%", font_size=22, color=PD.HYDRO)).arrange(RIGHT, buff=0.18))
    legend.arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to(RIGHT * 4.3 + UP * 1.3)
    PV.wait_voice(scene)
    for im, lg in zip(imgs, legend):
        PS.cue(scene, "region")
        scene.play(FadeIn(im), FadeIn(lg, shift=0.1 * RIGHT), run_time=0.8)
        scene.wait(0.3)
    rr = np.linspace(0.5, 2.0, 200)
    l2 = VMobject(stroke_color=WHITE, stroke_width=3).set_points_smoothly(
        [c2p(r, 2.0 / r) for r in rr if 2.0 / r <= 15])
    l6 = DashedVMobject(VMobject().set_points_smoothly([c2p(r, 6.0 / r) for r in rr if 6.0 / r <= 15]),
                        num_dashes=30).set_stroke(WHITE, 2.5)
    k2 = Tex(r"\bar\varepsilon\rho_0=2", font_size=24).move_to(c2p(1.75, 2.0 / 1.75) + UP * 0.32)
    k6 = Tex(r"\bar\varepsilon\rho_0=6", font_size=24).move_to(c2p(0.62, 6.0 / 0.62) + RIGHT * 0.75)
    PV.say(scene, "實線是有序的邊界；虛線是 ", "$c=0$", " 時轉向反過來的線",
           wait=False, speak="實線是有序的邊界；虛線是 c 等於 0 時轉向反過來的線")
    scene.play(ShowCreation(l2), ShowCreation(l6), FadeIn(k2), FadeIn(k6), run_time=1.2)
    PV.wait_voice(scene)
    par = VGroup(zh("參數（本系列自訂）：", font_size=20, color=PD.NOISE),
                 mixed("$D_\\theta=1$", "、", "$\\omega=2$", "、", "$\\lambda=0.05$", font_size=20, color=PD.HYDRO),
                 mixed("$c=0.0025\\,\\rho_0^{20}$", font_size=20, color=PD.HYDRO)).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
    par.next_to(legend, DOWN, buff=0.45).align_to(legend, LEFT)
    scene.play(FadeIn(par), run_time=0.5)
    PV.say(scene, "$c$", " 隨密度很快變大，所以高密度是一大片卡住區", speak="c 隨密度很快變大，所以高密度是一大片卡住區")
    PV.say(scene, "四區的排列，和論文 Fig. 4(a) 很像")
    PV.say(scene, "但 ", "$c$", " 的形式是我們自己挑的，只是讓邊界位置相近",
           speak="但 c 的形式是我們自己挑的，只是讓邊界位置相近")
    scene.clear_stage()
    PS.cue(scene, "close")
    PV.say(scene, "微觀的搓衣板，在流體裡又出現一次。", color=PD.SYNC)
    scene.wait(0.6)


class P07Hydrodynamics(ChuScene):
    def construct(self):
        self.show_header("P07 流體力學")
        check_math()
        beat_coarse(self)
        beat_gauge(self)
        beat_homog(self)
        beat_map(self)
