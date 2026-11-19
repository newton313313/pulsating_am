"""
p04_washboard.py —— P04 卡住：傾斜的搓衣板與 arrested 態（P04Washboard）；場景卡見 notes\\plan.md §7。
執行（在 combkit\\ 內）：python tools/render_check.py <codes>/scenes/p04_washboard.py P04Washboard --config <codes>/custom_config.yml --tile 480
θ' = ω − K cos θ（Adler 方程）：週期用 utils.pam.adler_period，軌跡在這裡用 RK4 積分；加噪音的那段用 Euler–Maruyama（固定種子）。
整片畫面：codes\\data\\prod\\p06_band.npz（ρ0 = 1.8、ε = 10）。畫面上的數字在 check_math() 裡核對。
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

OMEGA = 1.0
KS = (0.6, 0.9, 0.99)
NCYC = (3, 2, 1)               # 每個 K 滾幾個凹槽
K_STUCK = 1.2                  # 卡住的示意
K_NOISE, D_NOISE, SEED, T_NOISE = 1.15, 0.1, 2, 40.0
SEC = 0.2                      # 畫面秒／模擬時間
BAND = ("p06_band", 49.0, 53.5, 1.6)     # 名稱、圈、圈、每圈畫面秒


def rk4(K, th0, t_end, dt=0.002):
    f = lambda th: OMEGA - K * math.cos(th)  # noqa: E731
    n = int(round(t_end / dt))
    ts = np.linspace(0, n * dt, n + 1)
    th = np.empty(n + 1)
    th[0] = th0
    for k in range(n):
        x = th[k]
        k1 = f(x)
        k2 = f(x + dt / 2 * k1)
        k3 = f(x + dt / 2 * k2)
        k4 = f(x + dt * k3)
        th[k + 1] = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return ts, th


@lru_cache(None)
def numbers():
    n = {"T": [P.adler_period(OMEGA, K) for K in KS], "T0": P.adler_period(OMEGA, 0.0)}
    n["runs"] = [rk4(K, np.pi / 2, c * T) for K, c, T in zip(KS, NCYC, n["T"])]
    # 卡住
    ts, th = rk4(K_STUCK, np.pi / 2, 30.0)
    tgt = -math.acos(OMEGA / K_STUCK) + 2 * np.pi
    n["star"] = math.degrees(tgt - 2 * np.pi)
    n["stuck"] = (ts, th)
    n["t_stop"] = float(ts[np.argmax(np.abs(th - tgt) < 0.01)])
    n["T_stuck"] = P.adler_period(OMEGA, K_STUCK)
    # 噪音：Euler–Maruyama
    rng = np.random.default_rng(SEED)
    dt = 0.002
    m = int(round(T_NOISE / dt))
    x = -math.acos(OMEGA / K_NOISE)
    TT, TH = [0.0], [x]
    for k in range(m):
        x += (OMEGA - K_NOISE * math.cos(x)) * dt + math.sqrt(2 * D_NOISE * dt) * rng.standard_normal()
        if (k + 1) % 10 == 0:
            TT.append((k + 1) * dt)
            TH.append(x)
    TT, TH = np.array(TT), np.array(TH)
    n["noise"] = (TT, TH)
    n["kicks"] = PS.phase_hits(list(TT), list(TH), level=np.pi)      # 越過凹槽之間的中點（往前）
    # 整片：ρ0 = 1.8 的波帶
    d = PD._npz(BAND[0])
    tf, thf = d["t_frame"] / (2 * np.pi), d["theta"]
    i, j = np.argmin(abs(tf - 51.0)), np.argmin(abs(tf - 52.0))
    v = (thf[j] - thf[i]) / (2 * np.pi * (tf[j] - tf[i]))
    i0, j0 = np.argmin(abs(tf - 49.0)), np.argmin(abs(tf - 50.0))
    v0 = (thf[j0] - thf[i0]) / (2 * np.pi * (tf[j0] - tf[i0]))
    n["frac_band"], n["frac_calm"] = float((v > 0.5).mean()), float((v0 > 0.5).mean())
    n["rho_band"], n["N_band"] = float(d["rho0"]), int(thf.shape[1])
    return n


def check_math():
    n = numbers()
    assert [round(T, 3) for T in n["T"][:2]] == [7.854, 14.415] and abs(n["T"][2] - 44.54) < 5e-3, n["T"]
    assert abs(n["T0"] - 6.283) < 5e-4
    for (ts, th), c in zip(n["runs"], NCYC):                        # RK4 和解析週期一致
        assert abs(th[-1] - (np.pi / 2 + 2 * np.pi * c)) < 1e-3, th[-1]
    assert n["T_stuck"] == math.inf and abs(n["star"] + 33.6) < 0.05, n["star"]
    assert math.sin(math.radians(n["star"])) < 0 < math.cos(math.radians(n["star"]))
    assert 0 < n["t_stop"] < 25, n["t_stop"]
    assert len(n["kicks"]) == 3, n["kicks"]
    assert abs(n["frac_band"] - 0.28) < 0.005 and abs(n["frac_calm"] - 0.10) < 0.005, (n["frac_band"], n["frac_calm"])
    assert abs(n["rho_band"] - 1.8) < 1e-9 and n["N_band"] == 16000


# ---------------------------------------------------------------- 搓衣板
B = np.array([0.0, 0.0, 0.0])         # 珠子固定在畫面上的位置；搓衣板跟著它捲動
SX, SY, W = 0.8, 0.25, 2.3 * np.pi


def V(th, K):
    return -OMEGA * th + K * np.sin(th)


def board(thb, Kt):
    def pts():
        tb, K = thb.get_value(), Kt.get_value()
        u = np.linspace(-W, W, 241)
        return [B + np.array([SX * a, SY * (V(tb + a, K) - V(tb, K)), 0]) for a in u]
    curve = VMobject().set_points_smoothly(pts()).set_stroke(PD.HYDRO, 4)
    curve.add_updater(lambda m: m.set_points_smoothly(pts()))
    # 每個凹槽的記號（θ ≡ 0：最平的地方），跟著捲動
    marks = VGroup(*[Dot(radius=0.05, fill_color=PD.NOISE) for _ in range(6)])

    def upd(m):
        tb, K = thb.get_value(), Kt.get_value()
        k0 = math.ceil((tb - W) / TAU)
        for i, d in enumerate(m.submobjects):
            a = TAU * (k0 + i) - tb
            d.set_opacity(1.0 if abs(a) <= W else 0.0)
            a = float(np.clip(a, -W, W))
            d.move_to(B + np.array([SX * a, SY * (V(tb + a, K) - V(tb, K)) - 0.12, 0]))
        return m
    marks.add_updater(upd)
    upd(marks)
    bead = Circle(radius=0.26)

    def ub(m):
        th = thb.get_value()
        m.become(Circle(radius=0.26, fill_color=PD.phase_hex(th), fill_opacity=1, stroke_color=PD.HYDRO,
                        stroke_width=2).move_to(B + 0.3 * UP))
        return m
    bead.add_updater(ub)
    ub(bead)
    hand = Line(B + 0.3 * UP, B + 0.3 * UP + 0.2 * RIGHT, stroke_color=PD.BG, stroke_width=3)
    hand.add_updater(lambda m: m.put_start_and_end_on(
        B + 0.3 * UP, B + 0.3 * UP + 0.2 * np.array([math.cos(thb.get_value()), math.sin(thb.get_value()), 0])))
    return VGroup(curve, marks, bead, hand)


def run_traj(self, thb, ts, th, sec=SEC, extra=()):
    """珠子照 (ts, th) 走；回傳畫面秒數。"""
    tt = ValueTracker(0.0)
    thb.add_updater(lambda m: m.set_value(float(np.interp(tt.get_value(), ts, th))))
    self.add(thb)
    rt = float(ts[-1]) * sec
    self.play(tt.animate.set_value(float(ts[-1])), *extra, run_time=rt, rate_func=linear)
    thb.clear_updaters()
    thb.set_value(float(th[-1]))
    return rt


# ---------------------------------------------------------------- 各段
def intro(self):
    q = zh("再擠一點，粒子會不會乾脆不轉了？", 40, color=PD.HYDRO)
    PS.cue(self, "question")
    self.play(FadeIn(q, shift=0.3 * UP), run_time=0.8)
    PV.say(self, "再擠一點，粒子會不會乾脆不轉了？")
    self.play(FadeOut(q), run_time=0.5)


def washboard(self):
    n = numbers()
    thb = ValueTracker(np.pi / 2)
    Kt = ValueTracker(KS[0])
    bd = board(thb, Kt)
    eq = Tex(r"\dot\theta=\omega-K\cos\theta", font_size=40).move_to(LEFT * 4.3 + UP * 2.55)
    eq.set_color(PD.HYDRO)
    eqv = Tex(r"=-\frac{dV}{d\theta},\quad V(\theta)=-\omega\theta+K\sin\theta", font_size=32)
    eqv.next_to(eq, RIGHT, buff=0.2)
    PS.cue(self, "eq", at=0.9)
    PV.say(self, "把「被鄰居頂住」簡化成一項：", "$K\\cos\\theta$", "。", wait=False)
    self.play(Write(eq), run_time=1.0)
    PV.wait_voice(self)
    PV.say(self, "$K$", " 越大，脹大時被頂得越兇。這是 Adler 方程。")
    PS.cue(self, "eq", at=0.9)
    PV.say(self, "它像一顆珠子，在傾斜的搓衣板上往下滾。", wait=False)
    self.play(FadeIn(eqv), FadeIn(bd), run_time=1.0)
    PV.wait_voice(self)
    PV.say(self, "傾斜來自 ", "$\\omega$", "，波浪來自 ", "$K$", "。畫面跟著珠子走。")
    rows = VGroup(*[mixed(f"$K={K:g}$", "：週期 ", f"${T:.3f}$" if K < 0.95 else f"${T:.2f}$", font_size=26,
                          color=PD.HYDRO) for K, T in zip(KS, n["T"])])
    free = mixed("自由轉 ", f"${n['T0']:.3f}$", font_size=24, color=PD.NOISE)
    tbl = VGroup(free, *rows).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to(RIGHT * 4.9 + UP * 1.1)
    self.play(FadeIn(free), run_time=0.4)
    texts = [("$K=0.6$", "：每滾過一個凹槽，滴答一聲。"),
             ("$K=0.9$", "：波浪變深，滴答變稀。"),
             ("$K=0.99$", "：幾乎躺平，要很久才滾過一格。")]
    for i, (K, c, (ts, th)) in enumerate(zip(KS, NCYC, n["runs"])):
        if i:
            self.play(Kt.animate.set_value(K), run_time=0.8)
        hits = PS.phase_hits(list(ts), list(th), level=np.pi / 2 + 1e-9)
        for h in hits:
            PS.cue(self, "tick", at=h * SEC)
        PV.say(self, *texts[i], wait=False)
        self.play(FadeIn(rows[i]), run_time=0.4)
        run_traj(self, thb, ts, th)
        PV.wait_voice(self)
    PV.say(self, "快卡住時越轉越慢：週期從 ", f"${n['T'][0]:.3f}$", " 拉長到 ", f"${n['T'][2]:.2f}$", "。")
    self.play(FadeOut(tbl), run_time=0.4)
    return thb, Kt, bd, eq, eqv


def arrested(self, thb, Kt, bd, eq, eqv):
    n = numbers()
    PV.say(self, "如果 ", "$K>\\omega$", " 呢？", wait=False)
    self.play(Kt.animate.set_value(K_STUCK), run_time=1.0)
    PV.wait_voice(self)
    ts, th = n["stuck"]
    PS.cue(self, "stuck", at=n["t_stop"] * SEC)
    kl = mixed(f"$K={K_STUCK:g}$", "（示意）", font_size=26, color=PD.HYDRO).move_to(RIGHT * 4.9 + UP * 1.5)
    PV.say(self, "搓衣板出現真正的凹槽，珠子滾進去，就停了。", wait=False)
    self.play(FadeIn(kl), run_time=0.4)
    run_traj(self, thb, ts, th)
    PV.wait_voice(self)
    star = VGroup(
        Tex(r"\cos\theta^*=\omega/K", font_size=32),
        Tex(r"\theta^*=" + f"{n['star']:.1f}" + r"^\circ", font_size=32),
        Tex(r"\sin\theta^*<0,\quad\cos\theta^*>0", font_size=30),
    ).arrange(DOWN, aligned_edge=LEFT, buff=0.18).move_to(LEFT * 4.4 + DOWN * 1.45)
    for m in star:
        m.set_color(PD.REPEL)
    PV.say(self, "停在 ", "$\\cos\\theta^*=\\omega/K$", "，這裡 ", f"$\\theta^*={n['star']:.1f}^\\circ$", "。", wait=False)
    self.play(FadeIn(star[0]), FadeIn(star[1]), run_time=0.6)
    PV.wait_voice(self)
    PV.say(self, "比平均小，又正在脹大——正想長大，卻被擠住。", wait=False)
    self.play(FadeIn(star[2]), run_time=0.6)
    PV.wait_voice(self)
    PV.say(self, "這就是 arrested 態：大家都不轉了，脈動停止。")
    ueff = Tex(r"U_{\mathrm{eff}}=(\partial_\varphi U)\,\varphi,\qquad -\omega\sum_i\theta_i", font_size=32)
    ueff.set_color(PD.HYDRO).move_to(LEFT * 3.9 + DOWN * 1.3)
    tag = zh("論文的整片版本", 20, color=PD.NOISE).next_to(ueff, DOWN, buff=0.12)
    PS.cue(self, "eq", at=0.9)
    PV.say(self, "論文對整片粒子也寫出同樣的圖像：一個有效位能，加上傾斜。", wait=False)
    self.play(FadeOut(star), FadeIn(ueff), FadeIn(tag), run_time=1.0)
    PV.wait_voice(self)
    self.play(FadeOut(kl), FadeOut(ueff), FadeOut(tag), run_time=0.5)


def noisy(self, thb, Kt, bd, eq, eqv):
    n = numbers()
    PV.say(self, "加上噪音：珠子在凹槽裡抖，偶爾被踢過一格。", wait=False)
    self.play(Kt.animate.set_value(K_NOISE), run_time=0.8)
    PV.wait_voice(self)
    cfg = mixed(f"$K={K_NOISE:g}$", "、", f"$D_\\theta={D_NOISE:g}$", "（示意）", font_size=24, color=PD.NOISE)
    cfg.move_to(RIGHT * 4.9 + UP * 1.5)
    cnt = Integer(0, font_size=34).set_color(PD.DRIVE)
    cl = zh("被踢過：", 26, color=PD.DRIVE)
    cbox = VGroup(cl, cnt).arrange(RIGHT, buff=0.15).next_to(cfg, DOWN, buff=0.3)
    ts, th = n["noise"]
    kicks = n["kicks"]
    for k in kicks:
        PS.cue(self, "noise", at=k * SEC)
    tt = ValueTracker(0.0)
    cnt.add_updater(lambda m: m.set_value(sum(1 for k in kicks if k <= tt.get_value())))
    thb.add_updater(lambda m: m.set_value(float(np.interp(tt.get_value(), ts, th))))
    self.add(thb)
    self.play(FadeIn(cfg), FadeIn(cbox), run_time=0.4)
    PV.say(self, "每被踢過一次，就短暫地轉了一圈，然後又卡住。", wait=False)
    self.play(tt.animate.set_value(float(ts[-1])), run_time=float(ts[-1]) * SEC, rate_func=linear)
    PV.wait_voice(self)
    cnt.clear_updaters()
    thb.clear_updaters()
    for m in bd:
        m.clear_updaters()
    self.play(*[FadeOut(m) for m in (bd, eq, eqv, cfg, cbox)], run_time=0.6)


def band(self):
    n = numbers()
    name, p0, p1, ps = BAND
    vid = PD.video(PD.clip(name, p0, p1, period_sec=ps), height=5.0).move_to(LEFT * 3.4 + UP * 0.35)
    info = VGroup(
        mixed("$\\rho_0=1.8$", "、", "$\\varepsilon=10$", font_size=26, color=PD.HYDRO),
        mixed(f"$N={n['N_band']}$", "（本系列模擬）", font_size=24, color=PD.NOISE),
        mixed("平靜時在轉：", f"${100 * n['frac_calm']:.0f}\\%$", font_size=26, color=PD.HYDRO),
        mixed("波帶經過：", f"${100 * n['frac_band']:.0f}\\%$", font_size=26, color=PD.DRIVE),
    ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to(RIGHT * 3.6 + UP * 0.4)
    PS.cue(self, "zoom")
    PV.say(self, "整片粒子也一樣：", "$\\rho_0=1.8$", "，大部分卡住，", wait=False)
    self.play(FadeIn(vid), FadeIn(info[0]), FadeIn(info[1]), run_time=0.8)
    PV.wait_voice(self)
    dur = vid.get_duration()
    PV.say(self, "卻有一條波帶在卡住的背景裡跑，像被一路踢過去。", wait=False)
    self.play(vid.animate_set_time(dur), FadeIn(info[2]), FadeIn(info[3]), run_time=dur, rate_func=linear)
    PV.wait_voice(self)
    PV.say(self, "平靜時只有 ", f"${100 * n['frac_calm']:.0f}\\%$", " 的粒子在轉，波帶經過時升到 ",
           f"${100 * n['frac_band']:.0f}\\%$", "。")
    PV.say(self, "本系列在 ", f"$\\rho_0={n['rho_band']:.1f}$", " 已大片卡住；論文的卡住區也從這附近開始。")
    PS.cue(self, "close")
    PV.say(self, "卡住和轉動的邊界，幾乎只看密度，不太看同步。")
    self.wait(0.6)
    self.clear_stage()


class P04Washboard(ChuScene):
    def construct(self):
        self.show_header("P04 卡住：傾斜的搓衣板")
        check_math()
        intro(self)
        parts = washboard(self)
        arrested(self, *parts)
        noisy(self, *parts)
        band(self)
