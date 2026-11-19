"""
p08_noisy_hydro.py —— P08 雜訊下的流體（P08NoisyHydro）

均勻態線性穩定（D 是實數，沒有 Benjamin–Feir 失穩）→ 式 (7) 的二維擬譜模擬加噪音：|A| 與相位 ψ、缺陷數
→ 並排 P06 的粒子缺陷紊流 → Discussion：沒有化學反應的反應–擴散、心臟的螺旋波。
數據：codes\\data\\prod\\p08_hydro.npz（本系列自訂參數）、p06_turb.npz。
執行（在 combkit\\ 內）：python tools/render_check.py <codes>/scenes/p08_noisy_hydro.py P08NoisyHydro --config <codes>/custom_config.yml --tile 480
"""
import sys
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
SPU = 0.3                       # 畫面秒／模擬時間
EARLY = (0.0, 40.0)             # 缺陷互相湮滅的那一段
LATE = (263.0, 300.0)           # 最後剩一對、一直旋轉
TURB = ("p06_turb", 50.0, 57.7)  # 和 P06 同一段粒子紊流


def hydro_data():
    z = np.load(DATA / "prod" / "p08_hydro.npz")
    h = P.Hydro(omega=float(z["omega"]), lam=float(z["lam"]), D=float(z["D"]), c0=float(z["c0"]), n=float(z["n"]),
                noise=float(z["noise"]))
    return z["t"], z["ndef"], float(z["rho0"]), float(z["eb"]), h


def first_two(t, nd):
    return float(t[np.argmax(nd <= 2)])


def check_math():
    t, nd, rho, eb, h = hydro_data()
    assert rho == 1.38 and eb == 8.0 and h.D == 10.0 and h.noise == 0.3 and h.D_th == 1.0
    assert P.hydro_state(eb, rho, h)[0] == "CCW" and P.hydro_state(eb, 1.45, h)[0] == "A"
    assert nd[0] == 5592 and nd[np.argmin(abs(t - 10))] == 4
    t2 = first_two(t, nd)
    assert abs(t2 - 18.25) < 1e-9 and np.all(nd[t >= t2] == 2) and t[-1] == 300.0
    assert np.all(np.diff(nd[t >= 2]) <= 0)                     # t ≥ 2 以後只減不增
    a, b = PD.clip_info(TURB[0])["dense"]
    assert a <= TURB[1] and TURB[2] <= b
    d = PD._npz(TURB[0])
    assert P.particle_defects(d["x"][-1], d["y"][-1], d["theta"][-1], float(d["L"])) == (5, 5)
    assert abs((LATE[1] - LATE[0]) * SPU - (TURB[2] - TURB[1]) * 1.4286) < 0.2


# ---------------------------------------------------------------- 1–2 線性穩定
def beat_stable(scene):
    PS.cue(scene, "question")
    PV.say(scene, "均勻態明明線性穩定，圖樣怎麼還會出現？")
    cgle = Tex(r"\partial_t A=A+(1+\mathrm{i}\alpha)\nabla^2A-(1+\mathrm{i}\beta)|A|^2A", font_size=40).move_to(UP * 2.2)
    bf = Tex(r"1+\alpha\beta<0", font_size=40)
    bf_l = zh("Benjamin–Feir 失穩：", font_size=26, color=PD.HYDRO)
    bf_row = VGroup(bf_l, bf).arrange(RIGHT, buff=0.2).next_to(cgle, DOWN, buff=0.45)
    ours = Tex(r"D\nabla^2A\quad\Rightarrow\quad\alpha=0\quad\Rightarrow\quad 1+\alpha\beta=1>0", font_size=40)
    ours_l = zh("式 (7)：擴散係數是實數", font_size=26, color=PD.HYDRO)
    ours_row = VGroup(ours_l, ours).arrange(RIGHT, buff=0.25).next_to(bf_row, DOWN, buff=0.6)
    PV.say(scene, "對照複 Ginzburg–Landau 方程", wait=False)
    PS.cue(scene, "eq", at=1.2)
    scene.play(Write(cgle), run_time=1.4)
    PV.wait_voice(scene)
    PV.say(scene, "那裡均勻態會失穩，條件是 ", "$1+\\alpha\\beta<0$", wait=False,
           speak="那裡均勻態會失穩，條件是 1 加 alpha beta 小於 0")
    scene.play(FadeIn(bf_row), run_time=0.6)
    PV.wait_voice(scene)
    PV.say(scene, "式 (7) 的擴散係數是實數：", "$\\alpha=0$", "，不可能失穩", wait=False,
           speak="式 7 的擴散係數是實數：alpha 等於 0，不可能失穩")
    PS.cue(scene, "term")
    scene.play(FadeIn(ours_row), run_time=0.6)
    PV.wait_voice(scene)
    cav = mixed("這是 ", "$c=0$", " 的論證；", "$c\\neq0$", " 時要另外驗證", font_size=24, color=PD.NOISE)
    cav.next_to(ours_row, DOWN, buff=0.5)
    scene.play(FadeIn(cav), run_time=0.4)
    PV.say(scene, "所以圖樣不是線性失穩長出來的，", wait=True)
    PV.say(scene, "靠的是雜訊加上非線性")
    scene.clear_stage()


# ---------------------------------------------------------------- 3 擬譜模擬
def run_pair(scene, vids, dur, lines):
    t0 = scene.get_time()
    for v in vids:
        v.play_from(0)
    for parts, kw in lines:
        PV.say(scene, *parts, wait=False, **kw)
    left = t0 + dur - scene.get_time()
    if left > 0.02:
        scene.wait(left)
    for v in vids:
        v.clear_updaters()


def beat_sim(scene):
    t, nd, rho, eb, h = hydro_data()
    PV.say(scene, "直接解式 (7)：二維、週期邊界、加噪音")
    par = mixed(f"$\\rho_0={rho:g}$", "、", f"$\\bar\\varepsilon={eb:g}$", "、", f"$D={h.D:g}$", "、噪音倍數 ",
                f"${h.noise:g}$", "（本系列自訂）", font_size=24, color=PD.HYDRO).move_to(UP * 3.0 + RIGHT * 0.8)
    amp = PD.video(PD.hydro_clip("p08_hydro", *EARLY, sec_per_unit=SPU, kind="amp"), height=4.4).move_to(LEFT * 3.3 + UP * 0.2)
    pha = PD.video(PD.hydro_clip("p08_hydro", *EARLY, sec_per_unit=SPU, kind="phase"), height=4.4).move_to(RIGHT * 3.3 + UP * 0.2)
    la = Tex(r"|A|", font_size=34).next_to(amp, UP, buff=0.15)
    lp = mixed("相位 ", "$\\psi$", "（白圈 ", "$+1$", "、黑圈 ", "$-1$", "）", font_size=24, color=PD.HYDRO).next_to(pha, UP, buff=0.15)
    VGroup(la, lp).set_y(amp.get_top()[1] + 0.25)
    par.set_y(amp.get_top()[1] + 0.75)
    tnum = DecimalNumber(0, num_decimal_places=1, font_size=30, color=PD.HYDRO)
    nnum = Integer(int(nd[0]), font_size=30, color=PD.HYDRO)

    def t_now():
        return EARLY[0] + amp.get_time() / SPU
    tnum.add_updater(lambda m: m.set_value(t_now()))
    nnum.add_updater(lambda m: m.set_value(int(nd[min(np.searchsorted(t, t_now()), len(t) - 1)])))
    row = VGroup(Tex("t=", font_size=30), tnum, zh("缺陷數", font_size=26, color=PD.HYDRO), nnum).arrange(RIGHT, buff=0.15)
    row[2].shift(RIGHT * 0.4)
    row[3].shift(RIGHT * 0.4)
    row.move_to(LEFT * 3.3 + DOWN * 2.4)
    state = zh("均勻態是 CCW，靠近卡住區的邊界", font_size=22, color=PD.REGION["CCW"]).move_to(RIGHT * 3.3 + DOWN * 2.4)
    scene.play(FadeIn(par), FadeIn(amp), FadeIn(pha), FadeIn(la), FadeIn(lp), FadeIn(row), FadeIn(state), run_time=0.6)
    dur = (EARLY[1] - EARLY[0]) * SPU
    PS.bed(scene, "hydro_bed", duration=dur + 0.5)
    m = (t >= 2) & (t <= EARLY[1])
    ch = [float(t[k]) for k in np.nonzero(np.diff(nd))[0] + 1 if 2 <= t[k] <= EARLY[1]]
    PS.cue_series(scene, "defect", [(x - EARLY[0]) * SPU for x in ch], max_n=12)
    t2 = first_two(t, nd)
    run_pair(scene, [amp, pha], dur, [
        (["隨機的小初值：一開始到處是缺陷"], {}),
        (["缺陷成對互相湮滅，越來越少"], {}),
        ([f"到 ", f"$t={t2:g}$", " 只剩一對"], dict(speak=f"到 t 等於 {t2:g} 只剩一對")),
    ])
    tnum.clear_updaters()
    nnum.clear_updaters()
    PV.wait_voice(scene)
    PV.say(scene, "論文說缺陷會不停地成對出生、湮滅", color=WHITE)
    PV.say(scene, f"本系列這組參數沒有重現：之後到 ", "$t=300$", " 一直只有這一對",
           speak="本系列這組參數沒有重現：之後到 t 等於 300 一直只有這一對")
    scene.clear_stage()


# ---------------------------------------------------------------- 4 並排粒子紊流
def beat_compare(scene):
    hv = PD.video(PD.hydro_clip("p08_hydro", *LATE, sec_per_unit=SPU, kind="phase"), height=4.6).move_to(LEFT * 3.3 + UP * 0.3)
    pv = PD.video(PD.clip(*TURB, defects=True), height=4.6).move_to(RIGHT * 3.3 + UP * 0.3)
    lh = mixed("流體：", f"$t={LATE[0]:g}$", "–", f"${LATE[1]:g}$", font_size=24, color=PD.HYDRO).next_to(hv, UP, buff=0.18)
    lpv = mixed("粒子（P06）：第 ", f"${TURB[1]:g}$", "–", f"${TURB[2]:g}$", " 圈", font_size=24, color=PD.HYDRO).next_to(pv, UP, buff=0.18)
    PS.cue(scene, "zoom")
    scene.play(FadeIn(hv), FadeIn(pv), FadeIn(lh), FadeIn(lpv), run_time=0.6)
    dur = max(hv.get_duration(), pv.get_duration())
    PS.bed(scene, "hydro_bed", duration=dur + 0.5)
    run_pair(scene, [hv, pv], dur, [
        (["左：流體剩下一對螺旋，一直旋轉，缺陷慢慢漂移"], {}),
        (["右：粒子裡 5 對缺陷，到處移動"], {}),
    ])
    PV.wait_voice(scene)
    PV.say(scene, "論文說：流體版只有會動的缺陷，沒有不動的螺旋")
    PV.say(scene, "粒子卻有不動的螺旋（P06）：密度起伏可能是關鍵")
    PV.say(scene, "式 (7) 只有相位場，把密度的起伏略掉了")
    scene.clear_stage()


# ---------------------------------------------------------------- 5 Discussion
def heart_curve():
    def f(s):
        return 0.11 * np.array([16 * np.sin(s) ** 3, 13 * np.cos(s) - 5 * np.cos(2 * s) - 2 * np.cos(3 * s) - np.cos(4 * s), 0])
    return ParametricCurve(f, t_range=(0, TAU, 0.02)).set_stroke(width=0).set_fill(PD.REPEL, 0.9)


def heart_upd(base, tr, beats, center):
    def upd(m):
        x = tr.get_value()
        s = 1 + 0.14 * sum(np.exp(-((x - b) / 0.08) ** 2) for b in beats)
        m.become(base.copy().scale(s).move_to(center))
    return upd


def beat_discussion(scene):
    PV.say(scene, "換個角度：把相位 ", "$\\theta$", " 當成化學反應的座標", speak="換個角度：把相位 theta 當成化學反應的座標")
    lin = Tex(r"\bar\varepsilon=c=0:\quad\partial_t A=(-D_\theta+\mathrm{i}\omega)A+D\nabla^2A+\sqrt{\rho_0D_\theta}\,\Lambda",
              font_size=36).move_to(UP * 2.3)
    PV.say(scene, "$\\omega$", " 像單分子反應：每顆粒子自己一直往前轉", speak="omega 像單分子反應：每顆粒子自己一直往前轉")
    PS.cue(scene, "eq", at=1.0)
    PV.say(scene, "沒有同步也沒有排斥時，式 (7) 是線性的", wait=False)
    scene.play(Write(lin), run_time=1.4)
    PV.wait_voice(scene)
    PV.say(scene, "同步與排斥，扮演了反應–擴散裡非線性反應的角色")
    PV.say(scene, "所以這是沒有化學反應的反應–擴散")
    scene.play(FadeOut(lin), run_time=0.4)
    center = LEFT * 3.2 + UP * 0.2
    base = heart_curve().move_to(center)
    rng = np.random.default_rng(7)
    reg = [0.4 + 0.8 * k for k in range(5)]
    irr = list(reg[-1] + np.cumsum(rng.uniform(0.22, 0.75, 9)))
    beats = reg + irr
    tr = ValueTracker(0.0)
    heart = base.copy()
    heart.add_updater(heart_upd(base, tr, beats, center))
    t1 = zh("規律", font_size=26, color=PD.SYNC)
    t2 = zh("顫動", font_size=26, color=PD.REPEL)
    lab = VGroup(t1, t2).arrange(RIGHT, buff=2.0).next_to(base, DOWN, buff=0.5)
    PV.say(scene, "心臟的細胞也會脹縮、同步、互相推擠", wait=False)
    scene.play(FadeIn(heart), FadeIn(t1), run_time=0.5)
    total = beats[-1] + 0.6
    for b in beats:
        PS.cue(scene, "beat", at=b, gain=0.0 if b in reg else -3.0)
    PS.cue(scene, "noise", at=reg[-1] + 0.3, gain=-4.0)
    scene.play(tr.animate.set_value(reg[-1] + 0.4), run_time=reg[-1] + 0.4, rate_func=linear)
    PV.say(scene, "心臟裡的螺旋波一旦碎成紊流，就和纖維性顫動有關", wait=False)
    scene.play(FadeIn(t2), tr.animate.set_value(total), run_time=total - reg[-1] - 0.4, rate_func=linear)
    heart.clear_updaters()
    PV.wait_voice(scene)
    scene.clear_stage()
    PS.cue(scene, "close")
    PV.say(scene, "只要會脹縮、會同步、會互相推，就能有波。", color=PD.SYNC)
    scene.wait(0.6)


class P08NoisyHydro(ChuScene):
    def construct(self):
        self.show_header("P08 雜訊下的流體")
        check_math()
        beat_stable(self)
        beat_sim(self)
        beat_compare(self)
        beat_discussion(self)
