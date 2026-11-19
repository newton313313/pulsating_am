"""
p01_breathing.py —— P01 會呼吸的粒子（P01BreathingParticles）；場景卡見 notes\\plan.md §7。
執行（在 combkit\\ 內）：python tools/render_check.py <codes>/scenes/p01_breathing.py P01BreathingParticles --config <codes>/custom_config.yml --tile 480
畫面上的數字都由 utils.pam 或 codes\\data\\prod\\p03_sync.npz 算出，在 check_math() 裡核對。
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

BEAT2 = 1.4286                       # 84 BPM 的兩拍
SYNC = ("p03_sync", 36.05, 39.95)    # dense 段（圈）


@lru_cache(None)
def numbers():
    q = P.Params(lam=0.2)
    rmin = float(P.sigma(-np.pi / 2, q) / P.sigma(np.pi / 2, q))
    p = P.params(1.4)
    lam = p.lam
    d = PD._npz("p03_sync")
    t, phi = d["t"], d["phi"]
    m = t > t[-1] / 2
    nu_bar = float(d["nu"][m].mean())
    # 每一幀的 φ（從 θ 直接算）與平均相位
    tf = d["t_frame"]
    th = d["theta"].astype(float)
    L = float(d["L"])
    phif = np.pi * (P.sigma(th, p) ** 2).sum(1) / L ** 2
    dense = np.where((tf / (2 * np.pi) >= SYNC[1]) & (tf / (2 * np.pi) <= SYNC[2]))[0]
    kmax = int(dense[np.argmax(phif[dense])])
    psi = np.unwrap(np.angle(np.exp(1j * th[dense]).mean(1)))
    return dict(
        rmin=rmin, amin=rmin ** 2,
        phimax=p.rho0 * np.pi * p.sigma0 ** 2, hexp=np.pi / (2 * np.sqrt(3)),
        lo=(1 - lam) ** 2 / (1 + lam ** 2 / 2), hi=(1 + lam) ** 2 / (1 + lam ** 2 / 2),
        mlo=float(phi[m].min() / phi[m].mean()), mhi=float(phi[m].max() / phi[m].mean()),
        nu_bar=nu_bar, kmax=kmax, phi_k=float(phif[kmax]),
        r_k=float(abs(np.exp(1j * th[kmax]).mean())),
        tf=tf[dense], psi=psi, rho0=p.rho0, sigma0=p.sigma0, N=int(th.shape[1]),
    )


def check_math():
    n = numbers()
    assert abs(n["rmin"] - 0.667) < 5e-4 and abs(n["amin"] - 0.444) < 5e-4, n["rmin"]
    assert abs(n["phimax"] - 0.891) < 5e-4 and abs(n["hexp"] - 0.907) < 5e-4
    assert abs(n["lo"] - 0.901) < 5e-4 and abs(n["hi"] - 1.101) < 5e-4
    assert abs(n["mlo"] - 0.90) < 0.005 and abs(n["mhi"] - 1.10) < 0.005, (n["mlo"], n["mhi"])
    assert n["phi_k"] < n["phimax"] and abs(n["phi_k"] - 0.890) < 5e-4, n["phi_k"]
    assert abs(n["r_k"] - 0.99) < 0.005 and n["N"] == 4000
    assert abs(n["nu_bar"] - 0.919) < 5e-4


def beat_hits(self, th0, cycles, period, gain=0.0):
    """單顆粒子 θ 從 th0 等速轉 cycles 圈（每圈 period 秒）：每次 θ ≡ π/2 一聲心跳。"""
    ts = np.linspace(0, cycles * period, 2001)
    for h in PS.phase_hits(ts, th0 + TAU * ts / period):
        PS.cue(self, "beat", at=h, gain=gain)


def spin(self, th, cycles, period, gain=0.0):
    beat_hits(self, th.get_value(), cycles, period, gain)
    self.play(th.animate.set_value(th.get_value() + TAU * cycles), run_time=cycles * period, rate_func=linear)


def intro(self):
    title = zh("會呼吸的粒子", 60, color=PD.HYDRO)
    sub = zh("Pulsating Active Matter（Zhang & Fodor, PRL 2023）", 26, color=PD.NOISE).next_to(title, DOWN, buff=0.4)
    PS.cue(self, "title")
    self.play(FadeIn(title, shift=0.3 * UP), FadeIn(sub), run_time=1.0)
    PS.cue(self, "question")
    PV.say(self, "細胞幾乎不移動，組織卻能傳出收縮波。")
    PV.say(self, "只靠「變大、變小」，就夠嗎？")
    self.play(FadeOut(title), FadeOut(sub), run_time=0.6)


def one_particle(self):
    n = numbers()
    period = 2 * BEAT2
    th = ValueTracker(-PI / 2)
    disc = PD.breathing_disc(th, r0=1.7, lam=0.2, center=LEFT * 3.4 + UP * 0.45)
    ring = Circle(radius=1.7, stroke_color=PD.NOISE, stroke_width=2).move_to(disc.get_center())
    ring.set_stroke(opacity=0.6)
    wheel = PD.phase_wheel(1.15).move_to(RIGHT * 3.2 + UP * 1.75)
    ptr = PD.wheel_pointer(wheel, th)
    wl = mixed("相位 ", "$\\theta$", font_size=26, color=PD.HYDRO).next_to(wheel, LEFT, buff=0.3)
    eq2 = Tex(r"\sigma(\theta)=\sigma_0\,\frac{1+\lambda\sin\theta}{1+\lambda}", font_size=42)
    eq2.move_to(RIGHT * 3.2 + DOWN * 0.35)
    tag2 = zh("式 (2)", 22, color=PD.NOISE).next_to(eq2, UP, buff=0.2)
    eqw = Tex(r"\dot\theta=\omega", font_size=40).next_to(eq2, DOWN, buff=0.35)
    eqw.set_color(PD.DRIVE)
    self.add(disc)
    self.play(FadeIn(ring), FadeIn(wheel), FadeIn(wl), run_time=0.8)
    self.add(ptr)
    PV.say(self, "先看一顆粒子：它的半徑跟著相位 ", "$\\theta$", " 脹縮。", wait=False)
    PS.cue(self, "inflate")
    spin(self, th, 2, period)
    PV.wait_voice(self)
    PV.say(self, "相位 ", "$\\theta$", " 以固定速度 ", "$\\omega$", " 前進，像時鐘的指針。", wait=False)
    PS.cue(self, "eq", at=0.9)
    self.play(FadeIn(tag2), Write(eq2), run_time=1.0)
    self.play(FadeIn(eqw), run_time=0.5)
    spin(self, th, 1, period)
    PV.wait_voice(self)
    PV.say(self, "長到最大是 ", "$\\theta=\\pi/2$", "，每次長到最大，就是一聲心跳。", wait=False)
    spin(self, th, 2, period)
    PV.wait_voice(self)
    box = VGroup(
        mixed("$\\lambda=0.2$", "（放大示意）", font_size=28, color=PD.HYDRO),
        mixed("最小半徑 ＝ ", f"${n['rmin']:.3f}$", " 倍最大半徑", font_size=28, color=PD.HYDRO),
        mixed("最小面積 ＝ ", f"${n['amin']:.3f}$", " 倍最大面積", font_size=28, color=PD.HYDRO),
    ).arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to(RIGHT * 3.2 + DOWN * 2.0)
    PV.say(self, "取 ", "$\\lambda=0.2$", " 放大來看：最小半徑是最大的 ", f"${n['rmin']:.3f}$", " 倍，", wait=False)
    self.play(FadeOut(eqw), FadeIn(box[0]), FadeIn(box[1]), run_time=0.8)
    spin(self, th, 1, period)
    PV.wait_voice(self)
    PV.say(self, "面積只剩 ", f"${n['amin']:.3f}$", " 倍——脹縮得很明顯。", wait=False)
    self.play(FadeIn(box[2]), run_time=0.6)
    spin(self, th, 1, period)
    PV.wait_voice(self)
    for m in (disc, ptr):
        m.clear_updaters()
    self.clear_stage()


def packing(self):
    n = numbers()
    img = ImageMobject(PD.still("p03_sync", frame=n["kmax"])).set_height(5.0).move_to(LEFT * 3.4 + UP * 0.35)
    frame = SurroundingRectangle(img, buff=0.02, color=PD.NOISE, stroke_width=2)
    self.play(FadeIn(img), FadeIn(frame), run_time=0.8)
    PV.say(self, "把 ", f"${n['N']}$", " 顆這樣的粒子關進盒子，密度 ", f"$\\rho_0={n['rho0']:.1f}$", "。")
    q = zh("大家同時長到最大，塞得下嗎？", 34, color=PD.DRIVE).move_to(RIGHT * 3.4 + UP * 2.2)
    PS.cue(self, "squeeze")
    PV.say(self, "先猜猜看：如果大家同時長到最大，塞得下嗎？", wait=False)
    self.play(FadeIn(q, shift=0.2 * DOWN), run_time=0.8)
    PV.wait_voice(self, extra=1.2)
    eq4 = Tex(r"\varphi=\frac{1}{L^2}\sum_i\pi\sigma_i^2", font_size=40).move_to(RIGHT * 3.4 + UP * 1.0)
    tag4 = zh("式 (4)　堆積分率", 22, color=PD.NOISE).next_to(eq4, UP, buff=0.15)
    eqm = Tex(r"\varphi_{\max}=\rho_0\pi\sigma_0^2=" + f"{n['phimax']:.3f}", font_size=40)
    eqm.set_color(PD.HYDRO).next_to(eq4, DOWN, buff=0.35)
    PS.cue(self, "eq", at=0.9)
    PV.say(self, "堆積分率 ", "$\\varphi$", "：粒子面積的總和占盒子的比例。", wait=False)
    self.play(FadeOut(q), FadeIn(tag4), Write(eq4), run_time=1.0)
    PV.wait_voice(self)
    PS.cue(self, "reveal", at=0.3)
    PV.say(self, "全部長到最大時，", "$\\varphi=" + f"{n['phimax']:.3f}" + "$", "。", wait=False)
    self.play(FadeIn(eqm, shift=0.2 * UP), run_time=0.8)
    PV.wait_voice(self)
    nl = NumberLine(x_range=[0.86, 0.9201, 0.01], width=5.6, include_numbers=True,
                    decimal_number_config=dict(num_decimal_places=2, font_size=22))
    nl.set_color(PD.NOISE).move_to(RIGHT * 3.4 + DOWN * 1.3)
    m1 = Triangle(fill_color=PD.HYDRO, fill_opacity=1, stroke_width=0).scale(0.12).rotate(PI)
    m1.next_to(nl.n2p(n["phimax"]), UP, buff=0.05)
    m2 = Triangle(fill_color=PD.REPEL, fill_opacity=1, stroke_width=0).scale(0.12).rotate(PI)
    m2.next_to(nl.n2p(n["hexp"]), UP, buff=0.05)
    l1 = Tex(f"{n['phimax']:.3f}", font_size=26).next_to(m1, UP, buff=0.08)
    l1.set_color(PD.HYDRO)
    l2 = zh(f"六角最密 {n['hexp']:.3f}", 22, color=PD.REPEL).next_to(m2, UP, buff=0.08).shift(0.5 * RIGHT)
    PV.say(self, "六角形最密的排法是 ", f"${n['hexp']:.3f}$", "——只差一點點就塞不下。", wait=False)
    self.play(FadeIn(nl), FadeIn(m1), FadeIn(l1), run_time=0.8)
    PS.cue(self, "term")
    self.play(FadeIn(m2), FadeIn(l2), run_time=0.6)
    PV.wait_voice(self)
    PV.say(self, "最大半徑 ", f"$\\sigma_0={n['sigma0']:.2f}$", " 是本系列自訂，故意讓它逼近最密堆積。")
    note = mixed("左圖是模擬裡最擠的一刻：", f"$\\varphi={n['phi_k']:.3f}$", font_size=24, color=PD.HYDRO)
    note.move_to(RIGHT * 3.4 + DOWN * 2.3)
    PV.say(self, "左圖是模擬中最擠的一刻，", f"$\\varphi={n['phi_k']:.3f}$", "，幾乎頂到上限。", wait=False)
    self.play(FadeIn(note), run_time=0.6)
    PV.wait_voice(self)
    self.clear_stage()


def small_amplitude(self):
    n = numbers()
    psec = BEAT2 * n["nu_bar"]          # 每「自由轉一圈」的畫面秒數：同步態一圈剛好兩拍
    vid = PD.video(PD.clip(SYNC[0], SYNC[1], SYNC[2], period_sec=psec), height=5.0)
    vid.move_to(LEFT * 3.4 + UP * 0.35)
    wheel = PD.phase_wheel(0.55).move_to(RIGHT * 1.2 + UP * 2.3)
    wl = zh("顏色 ＝ 相位", 22, color=PD.HYDRO).next_to(wheel, RIGHT, buff=0.25)
    lam = mixed("論文的振幅：", "$\\lambda=0.05$", font_size=30, color=PD.HYDRO)
    rng = mixed("$\\varphi/\\langle\\varphi\\rangle$", "：", f"${n['lo']:.3f}$", " 到 ", f"${n['hi']:.3f}$",
                font_size=30, color=PD.HYDRO)
    meas = mixed("模擬實測：", f"${n['mlo']:.2f}$", " 到 ", f"${n['mhi']:.2f}$", font_size=28, color=PD.GOOD)
    txt = VGroup(lam, rng, meas).arrange(DOWN, aligned_edge=LEFT, buff=0.35).move_to(RIGHT * 3.6 + UP * 0.2)
    look = zh("看顏色，不看大小", 34, color=PD.DRIVE).move_to(RIGHT * 3.6 + DOWN * 1.9)
    self.add(vid)
    self.play(FadeIn(wheel), FadeIn(wl), FadeIn(lam), run_time=0.6)
    # 心跳：平均相位每越過 π/2 一聲（−6 dB：「看顏色，不看大小」）
    t0 = SYNC[1] * TAU
    hits = PS.phase_hits(list(n["tf"]), list(n["psi"]))
    for h in hits:
        PS.cue(self, "beat", at=(h - t0) / TAU * psec, gain=-6.0)
    dur = vid.get_duration()
    PV.say(self, "但論文裡的脹縮小得多：", "$\\lambda=0.05$", "。", wait=False)
    self.play(vid.animate_set_time(dur), run_time=dur, rate_func=linear)
    PV.wait_voice(self)
    PV.say(self, "就算大家完全同步，", "$\\varphi$", " 也只在平均值的 ", f"${n['lo']:.3f}$", " 到 ",
           f"${n['hi']:.3f}$", " 倍之間。", wait=False)
    self.play(FadeIn(rng), run_time=0.6)
    PV.wait_voice(self)
    PS.cue(self, "correct")
    PV.say(self, "模擬量到的是 ", f"${n['mlo']:.2f}$", " 到 ", f"${n['mhi']:.2f}$", "，和預期一致。", wait=False)
    self.play(FadeIn(meas), run_time=0.6)
    PV.wait_voice(self)
    PV.say(self, "大小的變化肉眼幾乎看不出來，", wait=False)
    self.play(FadeIn(look, shift=0.2 * UP), run_time=0.6)
    PV.wait_voice(self)
    PV.say(self, "所以之後的整片畫面：看顏色，不看大小。")
    self.clear_stage()


def closing(self):
    th = ValueTracker(-PI / 2)
    disc = PD.breathing_disc(th, r0=1.3, lam=0.2, center=LEFT * 2.0 + UP * 0.5)
    wheel = PD.phase_wheel(1.0).move_to(RIGHT * 2.0 + UP * 0.5)
    ptr = PD.wheel_pointer(wheel, th)
    self.play(FadeIn(disc), FadeIn(wheel), run_time=0.6)
    self.add(ptr)
    PS.cue(self, "close")
    PV.say(self, "每顆粒子是一個小時鐘，指針決定它的大小。", wait=False)
    self.play(th.animate.set_value(th.get_value() + TAU), run_time=2 * BEAT2, rate_func=linear)
    PV.wait_voice(self, extra=0.6)
    for m in (disc, ptr):
        m.clear_updaters()
    self.clear_stage()


class P01BreathingParticles(ChuScene):
    def construct(self):
        self.show_header("P01 會呼吸的粒子")
        check_math()
        intro(self)
        one_particle(self)
        packing(self)
        small_amplitude(self)
        closing(self)
