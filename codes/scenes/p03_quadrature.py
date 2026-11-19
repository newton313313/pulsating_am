"""
p03_quadrature.py —— P03 擠不下：φ 與 ν 相差四分之一拍（P03Quadrature）；場景卡見 notes\\plan.md §7。
執行（在 combkit\\ 內）：python tools/render_check.py <codes>/scenes/p03_quadrature.py P03Quadrature --config <codes>/custom_config.yml --tile 480
數據：codes\\data\\prod\\p03_sync.npz（ρ0 = 1.4、ε = 10、隨機初值）、p03_plane.npz（同一點、平面波初值）。
畫面上的數字都從這兩個 npz 算出（統計後半段 20 圈），在 check_math() 裡核對。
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
from utils import pam_draw as PD  # noqa: E402
from utils import pam_sound as PS  # noqa: E402
from utils import pam_voice as PV  # noqa: E402

BEAT2 = 1.4286
P0, P1 = 36.05, 39.95          # 片段（圈；dense 段）


def _stats(name):
    d = PD._npz(name)
    t, phi, nu = d["t"], d["phi"], d["nu"]
    m = t > t[-1] / 2
    ts, ph, nv = t[m], phi[m], nu[m]
    # 基頻擬合：φ = A cos(w t − a) + c，ν = B cos(w t − b) + e
    F = np.fft.rfft((ph - ph.mean()) * np.hanning(len(ph)))
    w0 = 2 * np.pi * (np.argmax(np.abs(F[1:])) + 1) / (ts[-1] - ts[0] + 0.05)
    best = None
    for w in np.linspace(0.9 * w0, 1.1 * w0, 801):
        A = np.c_[np.cos(w * ts), np.sin(w * ts), np.ones_like(ts)]
        c = np.linalg.lstsq(A, ph, rcond=None)[0]
        res = ((A @ c - ph) ** 2).sum()
        if best is None or res < best[0]:
            best = (res, w, c)
    _, w, c = best
    A = np.c_[np.cos(w * ts), np.sin(w * ts), np.ones_like(ts)]
    cv = np.linalg.lstsq(A, nv, rcond=None)[0]
    pf, pv = math.atan2(c[1], c[0]), math.atan2(cv[1], cv[0])
    lag = ((pf - pv - math.pi) % (2 * math.pi)) / (2 * math.pi)     # ν 最低 → φ 最高（圈）
    return dict(t=t, phi=phi, nu=nu, w=w, pf=pf, pv=pv, lag=lag,
                phi_bar=float(ph.mean()), nu_bar=float(nv.mean()), r_bar=float(d["r"][m].mean()),
                amp_phi=float(np.sqrt(2) * ph.std() / ph.mean()), amp_nu=float(np.sqrt(2) * nv.std()),
                tf=d["t_frame"], theta=d["theta"])


@lru_cache(None)
def numbers():
    s, p = _stats("p03_sync"), _stats("p03_plane")
    return dict(s=s, p=p, T=2 * np.pi / s["nu_bar"], T0=2 * np.pi)


def check_math():
    n = numbers()
    s, p = n["s"], n["p"]
    assert abs(s["nu_bar"] - 0.919) < 5e-4 and abs(p["nu_bar"] - 0.931) < 5e-4, (s["nu_bar"], p["nu_bar"])
    assert abs(n["T"] - 6.84) < 0.005 and abs(n["T0"] - 6.28) < 0.005
    assert abs(2 * np.pi / s["w"] - n["T"]) < 0.1                        # 擬合的週期 ≈ 2π/⟨ν⟩
    assert abs(s["lag"] - 0.229) < 5e-4, s["lag"]
    assert abs(s["lag"] * 360 - 82) < 0.5
    assert abs(s["amp_phi"] - 0.0965) < 5e-4 and abs(p["amp_phi"] - 0.0014) < 5e-5, (s["amp_phi"], p["amp_phi"])
    assert abs(s["amp_nu"] - 0.33) < 0.005 and abs(p["amp_nu"] - 0.009) < 5e-4, (s["amp_nu"], p["amp_nu"])
    assert abs(s["r_bar"] - 0.99) < 0.005 and abs(p["r_bar"] - 0.13) < 0.005
    w = PD.why()["T3"]                                                     # 小測試（sims\why_diff.py T3）
    assert w["mu_th_weak"] == 0.4 and abs(w["K_weak"] - 0.202) < 1e-9 and abs(w["nu_weak"] - 0.970) < 1e-9
    assert abs(w["nu_base"] - s["nu_bar"]) < 5e-4                         # 基準和本幕的數據一致


# ---------------------------------------------------------------- 小工具
def plot_frame(xr, yr, w, h, center):
    (x0, x1), (y0, y1) = xr, yr
    o = np.array(center, float) - np.array([w / 2, h / 2, 0])

    def c2p(x, y):
        return o + np.array([(x - x0) / (x1 - x0) * w, (np.clip(y, y0, y1) - y0) / (y1 - y0) * h, 0])
    axes = VGroup(Line(c2p(x0, y0), c2p(x1, y0)), Line(c2p(x0, y0), c2p(x0, y1))).set_stroke(PD.NOISE, 2)
    return axes, c2p


def series_curve(c2p, t, y, t0, t1, color, width=3):
    m = (t >= t0) & (t <= t1)
    return VMobject().set_points_as_corners([c2p(a, b) for a, b in zip(t[m], y[m])]).set_stroke(color, width)


def phi_peaks(st, t0, t1):
    """φ 每次到最大的模擬時刻：擬合的相位給大概位置，再在 ±0.2 圈內找數據的最大值。"""
    T = 2 * np.pi / st["w"]
    k0 = math.floor((t0 * st["w"] - st["pf"]) / (2 * np.pi))
    out = []
    for k in range(k0, k0 + 20):
        tc = (st["pf"] + 2 * np.pi * k) / st["w"]
        m = (st["t"] >= tc - 0.2 * T) & (st["t"] <= tc + 0.2 * T)
        if not m.any():
            continue
        tp = float(st["t"][m][np.argmax(st["phi"][m])])
        if t0 <= tp <= t1:
            out.append(tp)
    return out


def plots(n, st, t0, t1):
    """右邊兩張圖：φ/⟨φ⟩ 與 ν。"""
    g = {}
    ax1, c1 = plot_frame((t0, t1), (0.88, 1.12), 7.0, 1.75, RIGHT * 2.95 + UP * 1.2)
    ax2, c2 = plot_frame((t0, t1), (0.4, 1.4), 7.0, 1.75, RIGHT * 2.95 + DOWN * 1.15)
    l1 = mixed("$\\varphi/\\langle\\varphi\\rangle$", font_size=26, color=PD.HYDRO).next_to(c1(t0, 1.12), UP, buff=0.08)
    l2 = mixed("$\\nu$", "（相位轉速 / ", "$\\omega$", "）", font_size=24, color=PD.DRIVE).next_to(c2(t0, 1.4), UP, buff=0.08)
    l2.align_to(l1, LEFT)
    one1 = DashedLine(c1(t0, 1.0), c1(t1, 1.0), color=PD.NOISE, stroke_width=1.5)
    one2 = DashedLine(c2(t0, 1.0), c2(t1, 1.0), color=PD.NOISE, stroke_width=1.5)
    y1 = VGroup(*[Tex(f"{v:.1f}", font_size=20).next_to(c1(t0, v), LEFT, buff=0.08) for v in (0.9, 1.0, 1.1)])
    y2 = VGroup(*[Tex(f"{v:.1f}", font_size=20).next_to(c2(t0, v), LEFT, buff=0.08) for v in (0.5, 1.0)])
    xl = zh("時間 →", 20, color=PD.NOISE).next_to(c2(t1, 0.4), DOWN, buff=0.1).shift(0.3 * LEFT)
    g.update(frame=VGroup(ax1, ax2, l1, l2, one1, one2, y1, y2, xl), c1=c1, c2=c2)
    g["phi"] = series_curve(c1, st["t"], st["phi"] / st["phi_bar"], t0, t1, PD.HYDRO)
    g["nu"] = series_curve(c2, st["t"], st["nu"], t0, t1, PD.DRIVE)
    return g


def cursor(g, tc):
    c1, c2 = g["c1"], g["c2"]
    ln = Line(c1(0, 1.12), c2(0, 0.4), stroke_color=PD.HYDRO, stroke_width=2)
    ln.add_updater(lambda m: m.put_start_and_end_on(c1(tc.get_value(), 1.12), c2(tc.get_value(), 0.4)))
    ln.update()
    return ln


# ---------------------------------------------------------------- 各段
def intro(self):
    q = zh("如果大家同步，整盒粒子一起脹、一起縮——擠得住嗎？", 36, color=PD.HYDRO)
    PS.cue(self, "question")
    self.play(FadeIn(q, shift=0.3 * UP), run_time=0.8)
    PV.say(self, "如果大家同步，整盒粒子會一起脹、一起縮。")
    PV.say(self, "盒子只有這麼大——擠得住嗎？")
    self.play(FadeOut(q), run_time=0.5)


def sync_state(self):
    n = numbers()
    st = n["s"]
    psec = 2 * BEAT2 * st["nu_bar"]          # 同步態一圈 = 四拍（放慢一倍，方便看曲線）
    t0, t1 = P0 * TAU, P1 * TAU
    vid = PD.video(PD.clip("p03_sync", P0, P1, period_sec=psec), height=4.5).move_to(LEFT * 4.55 + UP * 0.1)
    cfg = mixed("$\\rho_0=1.4$", "、", "$\\varepsilon=10$", "、同步態", font_size=24, color=PD.NOISE)
    cfg.next_to(vid, DOWN, buff=0.15)
    g = plots(n, st, t0, t1)
    tc = ValueTracker(t0)
    cur = cursor(g, tc)
    PV.say(self, "整片同步態：", "$\\rho_0=1.4$", "、", "$\\varepsilon=10$", "，四千顆粒子。", wait=False)
    self.play(FadeIn(vid), FadeIn(cfg), FadeIn(g["frame"]), run_time=0.8)
    self.play(ShowCreation(g["phi"]), ShowCreation(g["nu"]), run_time=1.2)
    PV.wait_voice(self)
    PV.say(self, "上面是堆積分率 ", "$\\varphi$", "，下面是相位的平均轉速 ", "$\\nu$", "。")
    # 心跳：φ 每次到最大；滴答：每四分之一圈（φ 最大那一下不重複）
    peaks = phi_peaks(st, t0, t1)
    for tp in peaks:
        PS.cue(self, "beat", at=(tp - t0) / TAU * psec)
    T = 2 * np.pi / st["w"]
    ticks = [tp + j * T / 4 for tp in [peaks[0] - T] + peaks for j in (1, 2, 3)]
    for tk in ticks:
        if t0 <= tk <= t1:
            PS.cue(self, "tick", at=(tk - t0) / TAU * psec, gain=-4.0)
    self.add(cur)
    dur = vid.get_duration()
    PV.say(self, "游標跟著畫面走。每次 ", "$\\varphi$", " 到最高，就是一聲心跳。", wait=False)
    self.play(vid.animate_set_time(dur), tc.animate.set_value(t1), run_time=dur, rate_func=linear)
    PV.wait_voice(self)
    PV.say(self, "$\\varphi$", " 一起漲落，擺動大約 ", f"${100 * st['amp_phi']:.1f}\\%$", "；", "$\\nu$", " 也跟著大起大落。")
    cur.clear_updaters()
    return vid, cfg, g, cur


def treadmill(self, vid, cfg, g, cur):
    n = numbers()
    st = n["s"]
    t0, t1 = P0 * TAU, P1 * TAU
    c1, c2 = g["c1"], g["c2"]
    w = st["w"]
    T = 2 * np.pi / w
    # 選畫面中間的一圈：φ 最高 tp、之前的 ν 最低 tn（擬合）
    k = math.floor(((t0 + t1) / 2 * w - st["pf"]) / (2 * np.pi)) + 1
    tp = (st["pf"] + 2 * np.pi * k) / w
    tn = tp - st["lag"] * T
    grow = Polygon(c1(tp - T / 2, 0.88), c1(tp, 0.88), c1(tp, 1.12), c1(tp - T / 2, 1.12),
                   fill_color=PD.REPEL, fill_opacity=0.16, stroke_width=0)
    grow2 = Polygon(c2(tp - T / 2, 0.4), c2(tp, 0.4), c2(tp, 1.4), c2(tp - T / 2, 1.4),
                    fill_color=PD.REPEL, fill_opacity=0.16, stroke_width=0)
    shr = Polygon(c1(tp, 0.88), c1(tp + T / 2, 0.88), c1(tp + T / 2, 1.12), c1(tp, 1.12),
                  fill_color=PD.SYNC, fill_opacity=0.16, stroke_width=0)
    shr2 = Polygon(c2(tp, 0.4), c2(tp + T / 2, 0.4), c2(tp + T / 2, 1.4), c2(tp, 1.4),
                   fill_color=PD.SYNC, fill_opacity=0.16, stroke_width=0)
    lg = zh("正在變大：擠", 22, color=PD.REPEL).next_to(c1(tp - T / 4, 1.12), UP, buff=0.06).shift(0.6 * LEFT)
    ls = zh("正在變小：鬆", 22, color=PD.SYNC).next_to(c1(tp + T / 4, 1.12), UP, buff=0.06).shift(0.6 * RIGHT)
    vp = DashedLine(c1(tp, 1.12), c2(tp, 0.4), color=PD.HYDRO, stroke_width=2)
    vn = DashedLine(c1(tn, 1.12), c2(tn, 0.4), color=PD.DRIVE, stroke_width=2)
    br = Brace(Line(c2(tn, 0.4), c2(tp, 0.4)), DOWN, buff=0.05).set_color(PD.HYDRO)
    brl = mixed(f"${st['lag']:.3f}$", " 圈", font_size=24, color=PD.HYDRO).next_to(br, DOWN, buff=0.06)
    eq6 = Tex(r"\nu-1\propto-\partial_\theta\varphi", font_size=34)
    eq6.set_color(PD.HYDRO)
    tag6 = zh("式 (6) 的要點", 20, color=PD.NOISE)
    box6 = VGroup(tag6, eq6).arrange(DOWN, buff=0.12).move_to(LEFT * 4.55 + UP * 1.2)
    PV.say(self, "用跑步機來想：", "$\\varphi$", " 正在變大時，大家一起擠，", wait=False)
    self.play(FadeOut(cur), FadeIn(grow), FadeIn(grow2), FadeIn(lg), run_time=0.8)
    PV.wait_voice(self)
    PV.say(self, "相位被拖慢，", "$\\nu<1$", "。", wait=False)
    self.play(Indicate(g["nu"], color=PD.REPEL, scale_factor=1.0), run_time=1.0)
    PV.wait_voice(self)
    PV.say(self, "$\\varphi$", " 正在變小時，壓力放開，轉得快，", "$\\nu>1$", "。", wait=False)
    self.play(FadeIn(shr), FadeIn(shr2), FadeIn(ls), run_time=0.8)
    PV.wait_voice(self)
    PS.cue(self, "eq", at=0.9)
    PV.say(self, "也就是說，", "$\\nu-1$", " 跟著 ", "$\\varphi$", " 的變化率走，方向相反。", wait=False)
    self.play(FadeOut(vid), FadeOut(cfg), FadeIn(box6), run_time=1.0)
    PV.wait_voice(self)
    PS.cue(self, "term", at=0.6)
    PV.say(self, "所以 ", "$\\nu$", " 最低的時刻，比 ", "$\\varphi$", " 最高早了大約四分之一圈。", wait=False)
    self.play(ShowCreation(vn), ShowCreation(vp), run_time=0.8)
    self.play(GrowFromCenter(br), FadeIn(brl), run_time=0.6)
    PV.wait_voice(self)
    PS.cue(self, "correct")
    PV.say(self, "模擬量到 ", f"${st['lag']:.3f}$", " 圈，約 ", f"${360 * st['lag']:.0f}^\\circ$", "；論文說是四分之一圈，", "$\\pi/2$", "。")
    nb = VGroup(mixed("$\\langle\\nu\\rangle=" + f"{st['nu_bar']:.3f}" + "$", font_size=26, color=PD.DRIVE),
                mixed("一圈 ", f"${n['T']:.2f}$", "（自由轉 ", f"${n['T0']:.2f}$", "）", font_size=24, color=PD.HYDRO))
    nb.arrange(DOWN, aligned_edge=LEFT, buff=0.12).next_to(box6, DOWN, buff=0.5)
    PV.say(self, "平均轉速 ", f"${st['nu_bar']:.3f}$", "：一圈要 ", f"${n['T']:.2f}$", "，比自由轉的 ",
           f"${n['T0']:.2f}$", " 慢。", wait=False)
    self.play(FadeIn(nb), run_time=0.6)
    PV.wait_voice(self)
    w = PD.why()["T3"]
    PV.say(self, "論文的平均轉速接近 1：本系列自訂的排斥回饋 ", "$\\mu_\\theta=0.7$", " 比較強。",
           speak="論文的平均轉速接近 1：本系列自訂的排斥回饋 mu theta 等於 0.7，比較強。")
    PV.say(self, "小測試改成 ", "$\\mu_\\theta=0.4$", f"：擺幅 {w['K_weak']:.2f}、平均 {w['nu_weak']:.2f}，就和論文相近。",
           speak=f"小測試改成 mu theta 等於 0.4：擺幅 {w['K_weak']:.2f}、平均 {w['nu_weak']:.2f}，就和論文相近。")
    self.play(*[FadeOut(m) for m in (grow, grow2, shr, shr2, lg, ls, vp, vn, br, brl, box6, nb)], run_time=0.6)


def plane_state(self, g):
    n = numbers()
    s, p = n["s"], n["p"]
    psec = 2 * BEAT2 * s["nu_bar"]
    t0, t1 = P0 * TAU, P1 * TAU
    vid = PD.video(PD.clip("p03_plane", P0, P1, period_sec=psec), height=4.5).move_to(LEFT * 4.55 + UP * 0.1)
    cfg = mixed("同一點，初值刻意設成平面波", font_size=22, color=PD.NOISE).next_to(vid, DOWN, buff=0.15)
    c1, c2 = g["c1"], g["c2"]
    phi_p = series_curve(c1, p["t"], p["phi"] / p["phi_bar"], t0, t1, PD.WAVE, 4)
    nu_p = series_curve(c2, p["t"], p["nu"], t0, t1, PD.WAVE, 4)
    PV.say(self, "同一個 ", "$\\rho_0$", "、同一個 ", "$\\varepsilon$", "，但初值刻意設成平面波。", wait=False)
    self.play(FadeIn(vid), FadeIn(cfg), g["phi"].animate.set_stroke(opacity=0.3), g["nu"].animate.set_stroke(opacity=0.3),
              run_time=0.8)
    PV.wait_voice(self)
    # 心跳：取 8 顆不同相位的粒子，各自 θ ≡ π/2（−10 dB，散開）
    tf, th = p["tf"], p["theta"]
    m = (tf >= t0 - 1) & (tf <= t1 + 1)
    ids = np.argsort(th[np.argmax(m)] % TAU)[:: th.shape[1] // 8][:8]
    hits = []
    for i in ids:
        hits += [h for h in PS.phase_hits(list(tf[m]), list(np.unwrap(th[m, i].astype(float))))]
    last = -1e9
    for h in sorted(hits):
        if t0 <= h <= t1 and h - last > 0.6:
            PS.cue(self, "beat", at=(h - t0) / TAU * psec, gain=-10.0)
            last = h
    dur = vid.get_duration()
    PV.say(self, "相位沿著一個方向錯開，顏色排成條紋，一路往前走。", wait=False)
    self.play(vid.animate_set_time(dur), ShowCreation(phi_p), ShowCreation(nu_p), run_time=dur, rate_func=linear)
    PV.wait_voice(self)
    rows = [
        [zh("擺動幅度", 20, color=PD.NOISE), zh("同步", 24, color=PD.HYDRO), zh("平面波", 24, color=PD.WAVE)],
        [Tex(r"\varphi", font_size=30), Tex(f"{100 * s['amp_phi']:.1f}\\%", font_size=28),
         Tex(f"{100 * p['amp_phi']:.2f}\\%", font_size=28)],
        [Tex(r"\nu", font_size=30), Tex(f"{s['amp_nu']:.2f}", font_size=28), Tex(f"{p['amp_nu']:.3f}", font_size=28)],
        [Tex(r"\langle\nu\rangle", font_size=28), Tex(f"{s['nu_bar']:.3f}", font_size=28),
         Tex(f"{p['nu_bar']:.3f}", font_size=28)],
    ]
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            cell.move_to(LEFT * 6.0 + RIGHT * (1.45 * j + (0.25 if j else 0)) + UP * (1.3 - 0.75 * i))
        row[2].set_color(PD.WAVE)
    tbl = VGroup(*[VGroup(*row) for row in rows])
    PV.say(self, "整盒的 ", "$\\varphi$", " 幾乎不擺了：擺動從 ", f"${100 * s['amp_phi']:.1f}\\%$", " 掉到 ",
           f"${100 * p['amp_phi']:.2f}\\%$", "。", wait=False)
    self.play(FadeOut(vid), FadeOut(cfg), FadeIn(tbl[0]), FadeIn(tbl[1]), run_time=0.8)
    PV.wait_voice(self)
    PV.say(self, "$\\nu$", " 也幾乎是常數，平均還略快一點：", f"${p['nu_bar']:.3f}$", " 對 ", f"${s['nu_bar']:.3f}$", "。",
           wait=False)
    self.play(FadeIn(tbl[2]), FadeIn(tbl[3]), run_time=0.8)
    PV.wait_voice(self)
    PV.say(self, "相位錯開，大家就不必同時變大。")
    PV.say(self, "這裡平面波是刻意種下的；它會不會自己長出來，留到 P05、P06。")
    PS.cue(self, "close")
    PV.say(self, "波是一種集體的讓步：鄰居錯開一點，大家就都能繼續轉。")
    self.wait(0.6)
    self.clear_stage()


class P03Quadrature(ChuScene):
    def construct(self):
        self.show_header("P03 擠不下：相差四分之一拍")
        check_math()
        intro(self)
        vid, cfg, g, cur = sync_state(self)
        treadmill(self, vid, cfg, g, cur)
        plane_state(self, g)
