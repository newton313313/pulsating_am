"""
p02_two_rules.py —— P02 兩條規則：推開與對齊（P02TwoRules）；場景卡見 notes\\plan.md §7。
執行（在 combkit\\ 內）：python tools/render_check.py <codes>/scenes/p02_two_rules.py P02TwoRules --config <codes>/custom_config.yml --tile 480
畫面上的數字由 utils.pam（kuramoto_pair、rates_brute、U）算出，在 check_math() 裡核對。
小模擬（2 顆、7 顆）都在這裡用 pam.rates_brute 積分，位置固定（μ = 0），參數是本系列自訂的示意值。
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "combkit"))   # 和本專案並排的 projects\combkit

from manimlib import *  # noqa: E402,F403

from combkit.draw.scene_base import ChuScene  # noqa: E402
from combkit.draw.styles import zh, mixed  # noqa: E402
from utils import pam as P  # noqa: E402
from utils import pam_draw as PD  # noqa: E402
from utils import pam_sound as PS  # noqa: E402
from utils import pam_voice as PV  # noqa: E402

BEAT2 = 1.4286


def _mix(h1, h2, t):
    a = np.array([int(h1[i:i + 2], 16) for i in (1, 3, 5)])
    b = np.array([int(h2[i:i + 2], 16) for i in (1, 3, 5)])
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in (1 - t) * a + t * b)


NOISE_TXT = _mix(PD.NOISE, PD.HYDRO, 0.45)   # 噪音項：石板灰調亮一點，深底上讀得清楚
EPS_SLOW = 0.08                 # 兩顆對齊的示意動畫（放慢）
PAIR_D, PAIR_LAM = 0.84, 0.2    # 兩顆緊貼的示意：距離固定、λ 放大
FL_D, FL_EPS, FL_SEED = 0.82, 0.3, 2   # 七顆一朵：λ = 0.05（本系列值）、ε = 0.3（示意）
FL_T1, FL_T2 = 12.0, 28.0       # 0–T1 無噪音，T1–T2 加噪音
FL_SEC = 0.45                   # 七顆一朵：每單位模擬時間的畫面秒數


def _pair_rate(theta, d, q):
    st = P.State(np.array([5.0, 5.0 + d]), np.array([5.0, 5.0]), np.array([theta, theta]), 20.0)
    return float(P.rates_brute(q, st)[2][0])


@lru_cache(None)
def numbers():
    n = {}
    n["k05"] = math.degrees(float(P.kuramoto_pair(2 * np.pi / 3, 1.0, 0.5)))
    n["k1"] = math.degrees(float(P.kuramoto_pair(2 * np.pi / 3, 1.0, 1.0)))
    # 兩顆緊貼、同相：θ' = ω − μθ ∂θU（同步項為 0）
    q = P.Params(lam=PAIR_LAM, mu=0.0, eps=1.0)
    g = np.linspace(0, 2 * np.pi, 721)
    v = np.array([_pair_rate(t, PAIR_D, q) for t in g])
    n.update(g=g, v=v, vmin=float(v.min()), vmax=float(v.max()),
             gmin=math.degrees(g[v.argmin()]), gmax=math.degrees(g[v.argmax()]))
    # 整合 θ(t)（3 圈）
    dt, th, T, TH = 0.002, -np.pi / 2, [0.0], [-np.pi / 2]
    while th < -np.pi / 2 + 3 * 2 * np.pi:
        th += dt * np.interp(th % (2 * np.pi), g, v)
        T.append(T[-1] + dt)
        TH.append(th)
    n.update(pT=np.array(T), pTH=np.array(TH))
    n["sig_max2"] = float(2 * P.sigma(np.pi / 2, q))     # a = 1 時的距離
    # 七顆一朵
    p = P.Params(mu=0.0, eps=FL_EPS)
    ang = np.arange(6) * np.pi / 3
    x = np.r_[5.0, 5.0 + FL_D * np.cos(ang)]
    y = np.r_[5.0, 5.0 + FL_D * np.sin(ang)]
    rng = np.random.default_rng(FL_SEED)
    th = rng.uniform(0, 2 * np.pi, 7)
    dt, TT, TH = 2e-3, [], []
    for k in range(int(round(FL_T2 / dt)) + 1):
        if k % 10 == 0:
            TT.append(k * dt)
            TH.append(th.copy())
        v7 = P.rates_brute(p, P.State(x, y, th, 20.0))[2]
        th = th + v7 * dt + (np.sqrt(2 * p.D_th * dt) * rng.standard_normal(7) if k * dt >= FL_T1 else 0.0)
    TT, TH = np.array(TT), np.array(TH)
    r = np.abs(np.exp(1j * TH).mean(1))
    i1 = np.searchsorted(TT, FL_T1)
    n.update(fT=TT, fTH=TH, fr=r, fx=x - 5.0, fy=y - 5.0, r0=float(r[0]), r_t1=float(r[i1]),
             r_noise_min=float(r[i1:].min()), nu_fl=float((TH[-1].mean() - TH[i1].mean()) / (FL_T2 - FL_T1)),
             a_range=(float(FL_D / (2 * P.sigma(np.pi / 2, p))), float(FL_D / (2 * P.sigma(-np.pi / 2, p)))))
    return n


def check_math():
    n = numbers()
    assert abs(n["k05"] - 65.0) < 0.05 and abs(n["k1"] - 26.4) < 0.05, (n["k05"], n["k1"])
    assert abs(n["vmin"] - 0.844) < 5e-4 and abs(n["vmax"] - 1.156) < 5e-4, (n["vmin"], n["vmax"])
    assert 0 < n["gmin"] < 90 < n["gmax"] < 180                       # 脹大中變慢、縮小中變快
    assert abs(float(P.U(1.0 - 1e-12)) + 1.0) < 1e-9 and float(P.dU(1.0 - 1e-12)) < 1e-6
    assert abs(n["sig_max2"] - 0.9) < 1e-12
    assert n["r0"] < 0.2 and n["r_t1"] > 0.99 and n["r_noise_min"] < 0.95, (n["r0"], n["r_t1"], n["r_noise_min"])
    assert abs(n["nu_fl"] - 0.88) < 0.005, n["nu_fl"]
    assert n["a_range"][0] > 0.9 and n["a_range"][1] > 1.0   # 小時偶爾分開、大時一定碰到


# ---------------------------------------------------------------- 小工具
def disc_group(centers, get_thetas, q, scale):
    """一組會呼吸的圓：半徑 scale·σ(θ)（用 pam.sigma）、顏色 = 相位色；centers 可以是函數。"""
    g = VGroup(*[Circle(radius=0.3) for _ in range(len(get_thetas()))])

    def upd(m):
        ths = get_thetas()
        cs = centers() if callable(centers) else centers
        for c, t, ctr in zip(m.submobjects, ths, cs):
            c.become(Circle(radius=scale * float(P.sigma(t, q)), fill_color=PD.phase_hex(t), fill_opacity=0.92,
                            stroke_color=PD.BG, stroke_width=1.5).move_to(ctr))
        return m
    g.add_updater(upd)
    upd(g)
    return g


def wheel_dots(wheel, get_thetas, color=PD.HYDRO):
    c = wheel.get_center().copy()
    r = wheel.get_width() / 2 * 0.72
    g = VGroup(*[Dot(radius=0.07, fill_color=color) for _ in range(len(get_thetas()))])

    def upd(m):
        for d, t in zip(m.submobjects, get_thetas()):
            d.move_to(c + r * np.array([math.cos(t), math.sin(t), 0]))
        return m
    g.add_updater(upd)
    upd(g)
    return g


def cue_hits(self, hits, key="beat", gain=0.0, merge=0.12):
    """一串心跳：太近（同時）的合成一聲。"""
    last = -1e9
    for h in sorted(hits):
        if h - last >= merge:
            PS.cue(self, key, at=h, gain=gain)
            last = h


def plot_frame(xr, yr, w, h, center):
    """簡單的座標框（ManimGL 的 Axes 會把軸放在 0，範圍不含 0 時會跑掉）。回傳 (兩條軸, c2p)。"""
    (x0, x1), (y0, y1) = xr, yr
    o = np.array(center, float) - np.array([w / 2, h / 2, 0])

    def c2p(x, y):
        return o + np.array([(x - x0) / (x1 - x0) * w, (y - y0) / (y1 - y0) * h, 0])
    axes = VGroup(Line(c2p(x0, y0), c2p(x1, y0)), Line(c2p(x0, y0), c2p(x0, y1))).set_stroke(PD.NOISE, 2)
    return axes, c2p


def curve_of(c2p, xs, ys, color, width=4):
    return VMobject().set_points_smoothly([c2p(x, y) for x, y in zip(xs, ys)]).set_stroke(color, width)


def equation():
    parts = [Tex(r"\dot\theta_i="), Tex(r"\omega"), Tex(r"-\varepsilon\sum_j\sin(\theta_i-\theta_j)"),
             Tex(r"-\mu_\theta\sum_j\partial_{\theta_i}U(a_{ij})"), Tex(r"+\sqrt{2D_\theta}\,\eta_i")]
    for m, c in zip(parts, [PD.HYDRO, PD.DRIVE, PD.SYNC, PD.REPEL, NOISE_TXT]):
        m.set_color(c)
    eq = VGroup(*parts).scale(0.95).arrange(RIGHT, buff=0.12).move_to(UP * 2.55 + RIGHT * 0.4)
    tag = zh("式 (3)", 22, color=PD.NOISE).next_to(eq, LEFT, buff=0.35)
    return eq, tag


# ---------------------------------------------------------------- 各段
def intro(self):
    q = zh("兩個會脹縮的鄰居碰在一起，會發生什麼？", 40, color=PD.HYDRO)
    PS.cue(self, "question")
    self.play(FadeIn(q, shift=0.3 * UP), run_time=0.8)
    PV.say(self, "兩個會脹縮的鄰居碰在一起，會發生什麼？")
    PV.say(self, "論文只用兩條規則：推開，和對齊。")
    self.play(FadeOut(q), run_time=0.5)


def sync_only(self, eq, tag):
    n = numbers()
    self.play(FadeIn(tag), FadeIn(eq[0]), FadeIn(eq[1]), run_time=0.8)
    PS.cue(self, "term")
    PV.say(self, "相位的方程從 ", "$\\omega$", " 開始：每顆粒子各轉各的。")
    PS.cue(self, "term", at=0.6)
    PV.say(self, "加上同步項：相位差 ", "$\\theta_i-\\theta_j$", " 會被拉小。", wait=False)
    self.play(FadeIn(eq[2], shift=0.2 * LEFT), run_time=0.8)
    PV.wait_voice(self)

    tau = ValueTracker(0.0)
    d0 = 2 * np.pi / 3

    def thetas():
        t = tau.get_value()
        dl = float(P.kuramoto_pair(d0, EPS_SLOW, t))
        return [t + dl / 2, t - dl / 2]
    q = P.Params(lam=0.2)
    s = 1.5
    cs = [LEFT * 3.6 + LEFT * 0.66 + DOWN * 0.2, LEFT * 3.6 + RIGHT * 0.66 + DOWN * 0.2]
    discs = disc_group(cs, thetas, q, s)
    wheel = PD.phase_wheel(1.2).move_to(RIGHT * 1.3 + DOWN * 0.2)
    dots = wheel_dots(wheel, thetas)
    dl_lab = zh("相位差", 26, color=PD.SYNC)
    dl_num = DecimalNumber(120.0, num_decimal_places=1, font_size=34, unit="^\\circ")
    dl_num.set_color(PD.SYNC)
    dl_num.add_updater(lambda m: m.set_value(math.degrees(float(P.kuramoto_pair(d0, EPS_SLOW, tau.get_value())))))
    dl = VGroup(dl_lab, dl_num).arrange(RIGHT, buff=0.25).next_to(wheel, DOWN, buff=0.35)
    note = VGroup(
        mixed("$\\varepsilon=1$", "：", font_size=28, color=PD.HYDRO),
        mixed("$t=0.5$", " 剩 ", f"${n['k05']:.1f}^\\circ$", font_size=28, color=PD.HYDRO),
        mixed("$t=1$", " 剩 ", f"${n['k1']:.1f}^\\circ$", font_size=28, color=PD.HYDRO),
        mixed("動畫放慢：", "$\\varepsilon=0.08$", font_size=24, color=PD.NOISE),
    ).arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to(RIGHT * 4.9 + DOWN * 0.3)
    self.play(FadeIn(discs), FadeIn(wheel), FadeIn(dots), FadeIn(dl), run_time=0.8)
    # 模擬時間 → 畫面秒：平均相位一圈 = 兩拍
    sec = BEAT2 / TAU
    t_end = 6 * TAU
    ts = np.linspace(0, t_end, 4001)
    dls = P.kuramoto_pair(d0, EPS_SLOW, ts)
    hits = PS.phase_hits(ts, ts + dls / 2) + PS.phase_hits(ts, ts - dls / 2)
    cue_hits(self, [h * sec for h in hits], merge=0.05)
    t_sync = float(ts[np.argmax(np.degrees(dls) < 10.0)])
    PS.cue(self, "sync", at=t_sync * sec)
    PV.say(self, "先只開同步：兩顆從相差 120 度開始。聽心跳——", wait=False)
    self.play(tau.animate.set_value(t_end / 2), run_time=t_end / 2 * sec, rate_func=linear)
    PV.wait_voice(self)
    PV.say(self, "一前一後的兩聲越靠越近，最後合成一聲。", wait=False)
    self.play(tau.animate.set_value(t_end), run_time=t_end / 2 * sec, rate_func=linear)
    PV.wait_voice(self)
    PV.say(self, "若 ", "$\\varepsilon=1$", "，就快得多：", "$t=0.5$", " 就只剩 ", f"${n['k05']:.1f}$", " 度，", wait=False)
    self.play(FadeIn(note[0]), FadeIn(note[1]), run_time=0.6)
    PV.wait_voice(self)
    PV.say(self, "$t=1$", " 剩 ", f"${n['k1']:.1f}$", " 度。動畫刻意放慢到 ", "$\\varepsilon=0.08$", "。", wait=False)
    self.play(FadeIn(note[2]), FadeIn(note[3]), run_time=0.6)
    PV.wait_voice(self)
    for m in (discs, dots, dl_num):
        m.clear_updaters()
    self.play(*[FadeOut(m) for m in (discs, wheel, dots, dl, note)], run_time=0.6)


def contact_rule(self):
    a_def = Tex(r"a_{ij}=\frac{|\mathbf r_i-\mathbf r_j|}{\sigma_i+\sigma_j}", font_size=38)
    u_def = Tex(r"U(a)=U_0\left(a^{-12}-2a^{-6}\right),\quad a<1", font_size=34)
    u_def.set_color(PD.REPEL)
    r_eq = Tex(r"\dot{\mathbf r}_i=-\mu\sum_j\nabla_i U(a_{ij})+\sqrt{2D}\,\xi_i", font_size=34)
    tag1 = zh("式 (1)：位置", 22, color=PD.NOISE)
    left = VGroup(a_def, u_def, tag1, r_eq).arrange(DOWN, aligned_edge=LEFT, buff=0.35).move_to(LEFT * 3.9 + DOWN * 0.15)
    ax, c2p = plot_frame((0.85, 1.2), (-1.5, 2.5), 5.2, 3.6, RIGHT * 3.7 + DOWN * 0.3)
    xt = VGroup(*[Tex(f"{v_:.1f}", font_size=22).next_to(c2p(v_, -1.5), DOWN, buff=0.1) for v_ in (0.9, 1.0, 1.1)])
    yt = VGroup(*[Tex(f"{v_:d}", font_size=22).next_to(c2p(0.85, v_), LEFT, buff=0.1) for v_ in (-1, 0, 1, 2)])
    zero = DashedLine(c2p(0.85, 0), c2p(1.2, 0), color=PD.NOISE, stroke_width=1.5)
    xl = Tex("a", font_size=30).next_to(c2p(1.2, -1.5), RIGHT, buff=0.15)
    yl = Tex("U(a)", font_size=28).next_to(c2p(0.85, 2.5), UP, buff=0.1)
    x1 = VGroup(ax, xt, yt, zero)
    aa = np.linspace(0.85, 1.0, 121)
    curve = curve_of(c2p, aa, P.U(aa - 1e-12), PD.REPEL)
    flat = DashedLine(c2p(1.0, -1.0), c2p(1.2, -1.0), color=PD.HYDRO)
    nf = zh("a ≥ 1：沒有力", 22, color=PD.HYDRO).next_to(c2p(1.1, -1.0), UP, buff=0.12)
    shade = Polygon(c2p(0.85, -1.5), c2p(1.0, -1.5), c2p(1.0, 2.5), c2p(0.85, 2.5),
                    fill_color=PD.REPEL, fill_opacity=0.15, stroke_width=0)
    PV.say(self, "要碰到才有作用。用 ", "$a_{ij}$", " 量兩顆貼得多近：", wait=False)
    PS.cue(self, "eq", at=0.9)
    self.play(Write(a_def), run_time=1.0)
    PV.wait_voice(self)
    PV.say(self, "距離除以兩個半徑的和；", "$a<1$", " 就是重疊了。")
    PS.cue(self, "eq", at=0.9)
    PV.say(self, "重疊時有排斥位能 ", "$U(a)$", "，把兩顆推開。", wait=False)
    self.play(Write(u_def), FadeIn(xl), FadeIn(yl), FadeIn(x1), run_time=1.0)
    self.play(ShowCreation(curve), run_time=1.2)
    PV.wait_voice(self)
    PS.cue(self, "term")
    PV.say(self, "只有 ", "$a<1$", " 這一塊有力；同步項也只在這一塊作用。", wait=False)
    self.play(FadeIn(shade), ShowCreation(flat), FadeIn(nf), run_time=0.8)
    PV.wait_voice(self)
    PS.cue(self, "eq", at=0.9)
    PV.say(self, "位置也照這個力移動，再加上一點擾動：式 (1)。", wait=False)
    self.play(FadeIn(tag1), Write(r_eq), run_time=1.0)
    PV.wait_voice(self)
    self.play(*[FadeOut(m) for m in (left, xl, yl, x1, curve, flat, nf, shade)], run_time=0.6)


def repel_feedback(self, eq):
    n = numbers()
    q = P.Params(lam=PAIR_LAM)
    s = 2.0
    x0 = LEFT * 3.7 + DOWN * 0.3
    dT = ValueTracker(1.6)
    thT = ValueTracker(np.pi / 2)

    def centers():
        h = dT.get_value() / 2 * s
        return [x0 + LEFT * h, x0 + RIGHT * h]
    discs = disc_group(centers, lambda: [thT.get_value()] * 2, q, s)
    a_lab = Tex("a=", font_size=34)
    a_num = DecimalNumber(1.0, num_decimal_places=2, font_size=34)
    a_num.add_updater(lambda m: m.set_value(dT.get_value() / (2 * float(P.sigma(thT.get_value(), q)))))
    a_box = VGroup(a_lab, a_num).arrange(RIGHT, buff=0.12).move_to(x0 + DOWN * 1.75)
    PS.cue(self, "term", at=0.6)
    PV.say(self, "再加排斥項：它也會回頭影響相位。", wait=False)
    self.play(FadeIn(eq[3], shift=0.2 * LEFT), run_time=0.8)
    self.play(FadeIn(discs), FadeIn(a_box), run_time=0.6)
    PV.wait_voice(self)
    # 靠近：a = 1 時 bump，壓過頭後彈回 spring
    d_touch = n["sig_max2"]
    rt = 1.6
    PS.cue(self, "bump", at=PS.at_progress(rt, smooth, (1.6 - d_touch) / (1.6 - 0.80)))
    PV.say(self, "把兩顆推到一起：一碰到，排斥就把它們頂開。", wait=False)
    self.play(dT.animate.set_value(0.80), run_time=rt, rate_func=smooth)
    PS.cue(self, "spring")
    self.play(dT.animate.set_value(PAIR_D), run_time=0.6, rate_func=smooth)
    PV.wait_voice(self)
    # θ' 對 θ 的圖
    ax, c2p = plot_frame((0, TAU), (0.8, 1.2), 5.4, 3.2, RIGHT * 3.4 + DOWN * 0.35)
    xt = VGroup(*[Tex(s_, font_size=24).next_to(c2p(v_, 0.8), DOWN, buff=0.12)
                  for s_, v_ in [(r"\pi/2", PI / 2), (r"\pi", PI), (r"3\pi/2", 3 * PI / 2), (r"2\pi", TAU)]])
    yt = VGroup(*[Tex(f"{v_:.1f}", font_size=22).next_to(c2p(0, v_), LEFT, buff=0.1) for v_ in (0.8, 1.0, 1.2)])
    xl = Tex(r"\theta", font_size=30).next_to(c2p(TAU, 0.8), RIGHT, buff=0.15)
    yl = Tex(r"\dot\theta", font_size=30).next_to(c2p(0, 1.2), UP, buff=0.1)
    om = DashedLine(c2p(0, 1.0), c2p(TAU, 1.0), color=PD.DRIVE)
    oml = Tex(r"\omega", font_size=28).next_to(c2p(TAU, 1.0), RIGHT, buff=0.1)
    oml.set_color(PD.DRIVE)
    curve = curve_of(c2p, list(n["g"][::4]) + [n["g"][-1]], list(n["v"][::4]) + [n["v"][-1]], PD.REPEL)
    tau = ValueTracker(0.0)

    def th_now():
        return float(np.interp(tau.get_value(), n["pT"], n["pTH"]))
    dot = Dot(radius=0.08, fill_color=PD.HYDRO)
    dot.add_updater(lambda m: m.move_to(c2p(th_now() % TAU, float(np.interp(th_now() % TAU, n["g"], n["v"])))))
    slow = mixed("脹大中：", f"${n['vmin']:.3f}$", font_size=24, color=PD.HYDRO)
    slow.next_to(c2p(math.radians(n["gmin"]), n["vmin"]), RIGHT, buff=0.2)
    fast = mixed("縮小中：", f"${n['vmax']:.3f}$", font_size=24, color=PD.HYDRO)
    fast.next_to(c2p(math.radians(n["gmax"]), n["vmax"]), UP, buff=0.1)
    cfg = mixed("示意：", "$\\lambda=0.2$", "、距離固定 ", f"${PAIR_D}$", font_size=22, color=PD.NOISE)
    cfg.move_to(x0 + DOWN * 2.3)
    PV.say(self, "假設周圍把它們擠住，距離固定（本系列自訂示意）。", wait=False)
    self.play(FadeIn(ax), FadeIn(xt), FadeIn(yt), FadeIn(xl), FadeIn(yl), FadeIn(om), FadeIn(oml), FadeIn(cfg),
              run_time=0.8)
    self.play(ShowCreation(curve), run_time=1.2)
    PV.wait_voice(self)
    thT.add_updater(lambda m: m.set_value(th_now()))
    self.add(thT, dot)
    sec = 2 * BEAT2 / TAU          # 慢一點：一圈約四拍
    T_end = float(n["pT"][-1])
    hits = PS.phase_hits(list(n["pT"]), list(n["pTH"]))
    cue_hits(self, [h * sec for h in hits if h <= T_end / 3])
    PV.say(self, "脹大的時候被頂住，相位轉得比 ", "$\\omega$", " 慢；", wait=False)
    self.play(tau.animate.set_value(T_end / 3), FadeIn(slow), run_time=T_end / 3 * sec, rate_func=linear)
    PV.wait_voice(self)
    cue_hits(self, [h * sec - T_end / 3 * sec for h in hits[2:] if h > T_end / 3])
    PV.say(self, "縮小的時候被放開，轉得比 ", "$\\omega$", " 快。", wait=False)
    self.play(tau.animate.set_value(T_end), FadeIn(fast), run_time=T_end * 2 / 3 * sec, rate_func=linear)
    PV.wait_voice(self)
    PV.say(self, "沒碰到的那段，就照 ", "$\\omega$", " 轉。")
    for m in (discs, a_num, dot, thT):
        m.clear_updaters()
    self.play(*[FadeOut(m) for m in (discs, a_box, ax, xt, yt, xl, yl, om, oml, curve, dot, slow, fast, cfg)],
              run_time=0.6)


def flower(self, eq):
    n = numbers()
    p = P.Params()
    s = 1.55
    ctr = LEFT * 3.4 + DOWN * 0.35
    cs = [ctr + s * np.array([x, y, 0]) for x, y in zip(n["fx"], n["fy"])]
    tau = ValueTracker(0.0)

    def thetas():
        t = tau.get_value()
        return [float(np.interp(t, n["fT"], n["fTH"][:, i])) for i in range(7)]
    discs = disc_group(cs, thetas, p, s)
    wheel = PD.phase_wheel(1.15).move_to(RIGHT * 2.2 + DOWN * 0.2)
    dots = wheel_dots(wheel, thetas)
    r_lab = Tex("r=", font_size=34)
    r_num = DecimalNumber(n["r0"], num_decimal_places=2, font_size=34)
    r_num.add_updater(lambda m: m.set_value(float(np.interp(tau.get_value(), n["fT"], n["fr"]))))
    r_box = VGroup(r_lab, r_num).arrange(RIGHT, buff=0.12).set_color(PD.SYNC).next_to(wheel, DOWN, buff=0.35)
    info = VGroup(
        zh("七顆一朵", 30, color=PD.HYDRO),
        mixed("$\\lambda=0.05$", "、", "$\\varepsilon=0.3$", font_size=24, color=PD.NOISE),
        zh("位置固定（示意）", 22, color=PD.NOISE),
    ).arrange(DOWN, aligned_edge=LEFT, buff=0.18).move_to(RIGHT * 5.4 + UP * 0.9)
    PV.say(self, "主角登場：七顆一朵，一顆在中間、六個鄰居圍著。", wait=False)
    self.play(FadeIn(discs), FadeIn(wheel), FadeIn(dots), FadeIn(r_box), FadeIn(info), run_time=0.8)
    PV.wait_voice(self)
    PV.say(self, "$r$", " 量相位有多一致：1 是完全對齊，0 是各轉各的。")
    # 心跳：七顆各自 θ ≡ π/2（−6 dB）
    T1, T2 = FL_T1, FL_T2
    hitsA, hitsB = [], []
    for i in range(7):
        for h in PS.phase_hits(list(n["fT"]), list(n["fTH"][:, i])):
            (hitsA if h < T1 else hitsB).append(h)
    cue_hits(self, [h * FL_SEC for h in hitsA], gain=-6.0)
    PV.say(self, "兩條規則同時作用：先亂，很快就對齊。", wait=False)
    self.play(tau.animate.set_value(T1), run_time=T1 * FL_SEC, rate_func=linear)
    PV.wait_voice(self)
    PS.cue(self, "term", at=0.6)
    PS.cue(self, "noise", at=0.9)
    PV.say(self, "最後加上噪音：相位會被隨機地推一下。", wait=False)
    self.play(FadeIn(eq[4], shift=0.2 * LEFT), run_time=0.9)
    PV.wait_voice(self)
    cue_hits(self, [(h - T1) * FL_SEC for h in hitsB], gain=-6.0)
    nu = VGroup(zh("整朵花的轉速", 24, color=PD.HYDRO), mixed(f"$\\nu={n['nu_fl']:.2f}$", "（比 ", "$\\omega$", " 慢）",
                font_size=26, color=PD.HYDRO)).arrange(DOWN, aligned_edge=LEFT, buff=0.15).move_to(RIGHT * 5.4 + DOWN * 0.9)
    PV.say(self, "噪音讓 ", "$r$", " 偶爾掉下來，同步又把它拉回去。", wait=False)
    self.play(tau.animate.set_value((T1 + T2) / 2), run_time=(T2 - T1) / 2 * FL_SEC, rate_func=linear)
    PV.wait_voice(self)
    PV.say(self, "而排斥一直在扯後腿：整朵花轉得比 ", "$\\omega$", " 慢，", f"$\\nu={n['nu_fl']:.2f}$", "。",
           wait=False)
    self.play(tau.animate.set_value(T2), FadeIn(nu), run_time=(T2 - T1) / 2 * FL_SEC, rate_func=linear)
    PV.wait_voice(self)
    for m in (discs, dots, r_num):
        m.clear_updaters()
    PS.cue(self, "close")
    PV.say(self, "同步要大家一致，排斥不讓大家同時變大——這就是拔河。")
    self.wait(0.6)
    self.clear_stage()


class P02TwoRules(ChuScene):
    def construct(self):
        self.show_header("P02 兩條規則：推開與對齊")
        check_math()
        intro(self)
        eq, tag = equation()
        sync_only(self, eq, tag)
        contact_rule(self)
        repel_feedback(self, eq)
        flower(self, eq)
