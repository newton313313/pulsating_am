"""
p09_solid_fluid.py —— P09 固體還是流體？（P09SolidOrFluid，2026-12-19 加拍）

問題：波傳的是相位，粒子自己走多遠？→ 示蹤粒子軌跡（ρ0 = 1.4 vs 1.8）→ MSD 與 log–log 斜率 → 四條 MSD 曲線
→ 鄰居還剩幾成 → 會呼吸 vs. 不呼吸（相位凍結）的對照 → 還不知道的事。
數據：codes\\data\\msd\\p09.json（sims\\msd_analysis.py）；對照 codes\\data\\msd\\ctrl_*.npz（sims\\msd_ctrl.py）；
已存軌跡 codes\\data\\prod\\*.npz。全部是本系列自訂參數的模擬（notes\\plan.md §10.1）。
執行（在 codes\\ 內）：manimgl main.py P09SolidOrFluid -w -m
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "combkit"))   # 和本專案並排的 projects\combkit

import numpy as np  # noqa: E402
from manimlib import *  # noqa: E402,F403

from combkit.draw.scene_base import ChuScene  # noqa: E402
from combkit.draw.styles import zh, mixed  # noqa: E402
from utils import pam_draw as PD  # noqa: E402
from utils import pam_msd as PM  # noqa: E402
from utils import pam_sound as PS  # noqa: E402
from utils import pam_voice as PV  # noqa: E402

TAU_NB = 20                     # 軌跡、鄰居保留看的圈數
SPP = 0.5                       # 軌跡影片：畫面上一圈幾秒
P0 = 10.0                       # 從第 10 圈（穩態）開始追
TRAIL_W = 12.0                  # 窗口寬（模擬長度單位；粒子直徑 0.9）
LEFT_SRC = ("prod/p03_sync.npz", (20.0, 20.0, TRAIL_W))
RIGHT_SRC = ("prod/p06_band.npz", (40.0, 40.0, TRAIL_W))
CTRL_RHO = "1.8"                # 對照的軌跡用 1.8：每一段的比值都 > 3，最清楚
CTRL_P = (40.0, 56.0)           # 對照的軌跡：第 40–56 圈（稀疏段的最後 16 圈）
CTRL_CROP = (18.0, 18.0, TRAIL_W)
CURVES = [("p03_sync", "1.4", PD.SYNC), ("p06_spiral", "1.6", PD.DRIVE),
          ("p06_turb", "1.7", PD.WAVE), ("p06_band", "1.8", PD.REPEL)]
OPEN_CLIP = ("p06_spiral", 30.0, 37.7)


def R():
    return PM.results()


def pct(x):
    return int(round(100 * x))


def check_math():
    r = R()
    meta, pr, ct = r["meta"], r["prod"], r["ctrl"]
    assert meta["TAU_NB"] == TAU_NB and meta["STEADY"] == P0 and meta["SIGMA0"] == 0.45
    s = pr["p03_sync"]
    assert 0.9 < s["alpha"] < 1.1                               # 正常擴散
    assert s["rms_over_sigma0"][str(TAU_NB)] > 3.5 and s["kept"] < 0.3
    for n in ("p06_spiral", "p06_turb", "p06_band"):
        assert pr[n]["rms_over_sigma0"][str(TAU_NB)] < 1.0, n   # 走不到一個半徑
        assert pr[n]["kept"] > 0.88, n                          # 九成的鄰居還在
        assert pr[n]["alpha"] < 0.8, n
    assert max(p["alpha"] for p in pr.values()) < 1.1           # 沒有超擴散
    kept = [pr[n]["kept"] for n, *_ in CURVES]
    assert all(np.diff(kept) > 0), kept                        # 越擠，鄰居留得越多
    assert set(ct) == {"1.4", "1.6", "1.7", "1.8"}, set(ct)
    assert 0.9 < ct["1.4"]["ratio_min"] and ct["1.4"]["ratio_max"] < 1.25     # 不擠時呼吸沒什麼差
    assert ct["1.8"]["ratio_min"] > 3.0                                      # 最擠時每一段都差很多
    for r_ in ("1.6", "1.7"):
        assert 1.3 < ct[r_]["ratio"] < 2.2 and ct[r_]["ratio_min"] < 1.2 < 2.2 < ct[r_]["ratio_max"]   # 平均約 1.7，但起伏大
    info = PD.clip_info(OPEN_CLIP[0])["dense"]
    assert info[0] <= OPEN_CLIP[1] and OPEN_CLIP[2] <= info[1]


def play_clips(scene, vids, dur, lines):
    """影片跟著場景時間播；同時依序念 lines。"""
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


def period_counter(p0, spp, clock_vid, font_size=28):
    num = DecimalNumber(p0, num_decimal_places=0, font_size=font_size, color=PD.HYDRO)
    num.add_updater(lambda m: m.set_value(p0 + clock_vid.get_time() / spp))
    row = VGroup(zh("第", font_size=font_size - 4, color=PD.HYDRO), num, zh("圈", font_size=font_size - 4, color=PD.HYDRO))
    return row.arrange(RIGHT, buff=0.12), num


def scale_bar(height, w_units):
    """一顆粒子的大小（直徑 2σ0 = 0.9）。"""
    k = height / w_units
    c = Circle(radius=0.45 * k, stroke_color=PD.HYDRO, stroke_width=2)
    t = zh("一顆粒子", font_size=20, color=PD.HYDRO).next_to(c, RIGHT, buff=0.12)
    return VGroup(c, t)


# ---------------------------------------------------------------- 1 問題
def beat_question(scene):
    vid = PD.video(PD.clip(*OPEN_CLIP, defects=True), height=5.0).move_to(UP * 0.3)
    scene.play(FadeIn(vid), run_time=0.6)
    PS.bed(scene, "wave_bed", duration=5.5)
    play_clips(scene, [vid], 4.5, [(["P06 的螺旋波傳得很遠，但傳的是相位，不是粒子"], {})])
    PV.wait_voice(scene)
    scene.play(vid.animate.set_opacity(0.25), run_time=0.5)
    PS.cue(scene, "question")
    PV.say(scene, "那粒子自己走了多遠？")
    PV.say(scene, "這片會呼吸的東西，是固體，還是流體？")
    scene.clear_stage()


# ---------------------------------------------------------------- 2 示蹤粒子
def beat_trails(scene):
    r = R()["prod"]
    PV.say(scene, f"給幾顆粒子上色，追 {TAU_NB} 圈")
    H = 4.6
    lv = PD.video(PM.trail_clip(LEFT_SRC[0], P0, P0 + TAU_NB, LEFT_SRC[1], sec_per_period=SPP), height=H)
    rv = PD.video(PM.trail_clip(RIGHT_SRC[0], P0, P0 + TAU_NB, RIGHT_SRC[1], sec_per_period=SPP), height=H)
    lv.move_to(LEFT * 3.3 + UP * 0.15)
    rv.move_to(RIGHT * 3.3 + UP * 0.15)
    ll = mixed("$\\rho_0=1.4$", "（同步）", font_size=26, color=PD.SYNC).next_to(lv, UP, buff=0.15)
    rl = mixed("$\\rho_0=1.8$", "（卡住＋波帶）", font_size=26, color=PD.REPEL).next_to(rv, UP, buff=0.15)
    cnt, num = period_counter(P0, SPP, lv)
    cnt.next_to(Group(lv, rv), DOWN, buff=0.2)
    sb = scale_bar(H, TRAIL_W).next_to(rv, DOWN, buff=0.2).align_to(rv, RIGHT)
    scene.play(FadeIn(lv), FadeIn(rv), FadeIn(ll), FadeIn(rl), FadeIn(cnt), FadeIn(sb), run_time=0.6)
    PS.cue(scene, "tick")
    play_clips(scene, [lv, rv], TAU_NB * SPP, [
        (["左邊：粒子四處遊走"], {}),
        (["右邊：在原地打轉，像被鄰居關在籠子裡"], {}),
    ])
    num.clear_updaters()
    num.set_value(P0 + TAU_NB)
    PV.wait_voice(scene)
    a, b = r["p03_sync"]["rms_over_sigma0"][str(TAU_NB)], r["p06_band"]["rms_over_sigma0"][str(TAU_NB)]
    PV.say(scene, f"{TAU_NB} 圈後：左邊走了 {a:.1f} 個半徑，右邊只有 {b:.1f} 個")
    scene.clear_stage()


# ---------------------------------------------------------------- 3 MSD 與斜率
def log_axes(center, W=6.4, H=4.2, xr=(0.0, 1.75), yr=(-1.2, 1.6)):
    o = np.array(center, float) - np.array([W / 2, H / 2, 0])

    def c2p(lx, ly):
        return o + np.array([(lx - xr[0]) / (xr[1] - xr[0]) * W, (ly - yr[0]) / (yr[1] - yr[0]) * H, 0])
    ax = VGroup(Line(c2p(xr[0], yr[0]), c2p(xr[1], yr[0])), Line(c2p(xr[0], yr[0]), c2p(xr[0], yr[1])))
    ax.set_stroke(PD.NOISE, 2)
    lab = VGroup()
    for v, s in ((0, "1"), (1, "10")):
        lab.add(Tex(s, font_size=24).next_to(c2p(v, yr[0]), DOWN, buff=0.12))
    for v, s in ((-1, "0.1"), (0, "1"), (1, "10")):
        lab.add(Tex(s, font_size=24).next_to(c2p(xr[0], v), LEFT, buff=0.12))
    xt = mixed("時間差 ", "$\\tau$", "（圈）", font_size=22, color=PD.HYDRO).next_to(c2p(sum(xr) / 2, yr[0]), DOWN, buff=0.45)
    yt = mixed("$\\mathrm{MSD}/\\sigma_0^2$", font_size=22, color=PD.HYDRO).next_to(c2p(xr[0], yr[1]), UP, buff=0.15)
    return VGroup(ax, lab, xt, yt), c2p


def beat_msd_def(scene):
    PV.say(scene, "把「走多遠」變成一個數：均方位移 MSD")
    f = Tex(r"\mathrm{MSD}(\tau)=\big\langle\,|\mathbf r_i(t+\tau)-\mathbf r_i(t)|^2\,\big\rangle_{i,\,t}", font_size=40)
    f.move_to(UP * 2.4)
    PS.cue(scene, "eq", at=1.0)
    scene.play(Write(f), run_time=1.4)
    axes, c2p = log_axes(DOWN * 0.55 + LEFT * 0.6, W=5.0, H=3.4, xr=(0.0, 1.75), yr=(-1.2, 1.6))
    scene.play(FadeIn(axes), run_time=0.5)
    PV.say(scene, "畫在對數座標上，看斜率")
    base = (0.4, -0.6)
    refs = [(2, PD.REPEL, "斜率 2：一直往同一邊衝"), (1, PD.SYNC, "斜率 1：正常擴散（流體）"),
            (0, PD.DRIVE, "斜率 0：被關住（固體）")]
    for k, (s, col, txt) in enumerate(refs):
        x1 = min(1.7, base[0] + (2.1 / s if s else 1.3))
        ln = Line(c2p(*base), c2p(x1, base[1] + s * (x1 - base[0])), stroke_color=col, stroke_width=4)
        lab = zh(txt, font_size=22, color=col).next_to(ln.get_end(), RIGHT, buff=0.15)
        PS.cue(scene, "term")
        PV.say(scene, txt, wait=False)
        scene.play(ShowCreation(ln), FadeIn(lab), run_time=0.8)
        PV.wait_voice(scene)
    scene.clear_stage()


# ---------------------------------------------------------------- 4 四條 MSD 曲線
def beat_msd_data(scene):
    r = R()["prod"]
    axes, c2p = log_axes(LEFT * 1.6 + DOWN * 0.1, W=6.6, H=4.4)
    note = zh("已存軌跡，第 10 圈以後；每整數圈取一次位置（濾掉一圈之內的脹縮）", font_size=18, color=PD.NOISE)
    note.next_to(c2p(0, 1.6), UP, buff=0.55).align_to(c2p(0, 0), LEFT)
    scene.play(FadeIn(axes), FadeIn(note), run_time=0.5)
    one = DashedLine(c2p(0, 0), c2p(1.75, 0), stroke_color=PD.NOISE, stroke_width=2)
    one_l = zh("走一個半徑", font_size=20, color=PD.NOISE).next_to(c2p(1.75, 0), RIGHT, buff=0.1)
    scene.play(ShowCreation(one), FadeIn(one_l), run_time=0.5)
    legend = VGroup()
    curves = VGroup()
    lines = {
        "p03_sync": ([f"1.4：斜率 {r['p03_sync']['alpha']:.1f}，正常擴散，是流體"], {}),
        "p06_spiral": (["1.6：一下子慢了很多"], {}),
        "p06_turb": (["1.7：一樣很慢；鋸齒跟波有關"], {}),
        "p06_band": (None, {}),
    }
    for name, rho, col in CURVES:
        d = r[name]
        tau = np.array(d["tau"], float)
        y = np.log10(np.array(d["msd"]) / 0.45 ** 2)
        x = np.log10(tau)
        m = x <= 1.75
        pts = [c2p(a, b) for a, b in zip(x[m], y[m])]
        cv = VMobject(stroke_color=col, stroke_width=3.5)
        cv.set_points_as_corners(pts)
        lg = VGroup(Line(ORIGIN, RIGHT * 0.4, stroke_color=col, stroke_width=4),
                    mixed(f"$\\rho_0={rho}$", font_size=22, color=col)).arrange(RIGHT, buff=0.15)
        legend.add(lg)
        curves.add(cv)
        PS.cue(scene, "dot")
        if lines[name][0]:
            PV.say(scene, *lines[name][0], wait=False, **lines[name][1])
        scene.play(ShowCreation(cv), run_time=1.2)
        PV.wait_voice(scene)
    legend.arrange(DOWN, aligned_edge=LEFT, buff=0.18).move_to(RIGHT * 4.6 + UP * 1.6)
    scene.play(FadeIn(legend), run_time=0.4)
    PV.say(scene, "$\\rho_0\\ge1.6$", f"：{TAU_NB} 圈還走不到一個半徑", speak=f"rho 0 大於等於 1.6：{TAU_NB} 圈還走不到一個半徑")
    PV.say(scene, "沒有一條比斜率 1 陡：波不會把粒子帶著走")
    scene.clear_stage()


# ---------------------------------------------------------------- 5 鄰居還剩幾成
def beat_neighbours(scene):
    r = R()["prod"]
    PS.cue(scene, "question")
    PV.say(scene, "走得慢，還不等於固體：有沒有換鄰居？")
    PV.say(scene, f"記下每顆粒子最近的 6 個鄰居，{TAU_NB} 圈後還剩幾個")
    W, Hmax = 1.0, 3.6
    base_y = -1.9
    bars = VGroup()
    labs = VGroup()
    vals = VGroup()
    xs = [-3.6, -1.2, 1.2, 3.6]
    for (name, rho, col), x in zip(CURVES, xs):
        k = r[name]["kept"]
        b = Rectangle(width=W, height=max(1e-3, Hmax * k), fill_color=col, fill_opacity=0.85, stroke_width=0)
        b.move_to([x, base_y, 0], aligned_edge=DOWN)
        bars.add(b)
        labs.add(mixed(f"$\\rho_0={rho}$", font_size=24, color=col).next_to([x, base_y, 0], DOWN, buff=0.15))
        vals.add(zh(f"{pct(k)}%", font_size=28, color=col).next_to(b, UP, buff=0.12))
    full = DashedLine([xs[0] - 0.9, base_y + Hmax, 0], [xs[-1] + 0.9, base_y + Hmax, 0], stroke_color=PD.NOISE, stroke_width=2)
    full_l = zh("6 個都在", font_size=20, color=PD.NOISE).next_to(full, RIGHT, buff=0.1)
    scene.play(FadeIn(labs), ShowCreation(full), FadeIn(full_l), run_time=0.5)
    lines = [(["1.4：只剩兩成，大家一直在換位子"], {}),
             (["1.6 以上：九成以上的鄰居都還在"], {})]
    for i, b in enumerate(bars):
        PS.cue(scene, "dot")
        if i == 0:
            PV.say(scene, *lines[0][0], wait=False)
        if i == 1:
            PV.wait_voice(scene)
            PV.say(scene, *lines[1][0], wait=False)
        scene.play(GrowFromEdge(b, DOWN), FadeIn(vals[i]), run_time=0.6)
    PV.wait_voice(scene)
    PS.cue(scene, "reveal")
    PV.say(scene, "液體會換鄰居，固體不會：", "$\\rho_0\\ge1.6$", " 很像固體", color=PD.SYNC,
           speak="液體會換鄰居，固體不會：rho 0 大於等於 1.6 很像固體")
    scene.clear_stage()


# ---------------------------------------------------------------- 6 會呼吸 vs. 不呼吸
def beat_breathing(scene):
    ct = R()["ctrl"]
    PS.cue(scene, "question")
    PV.say(scene, "粒子會動，是因為它們在呼吸嗎？")
    PV.say(scene, "對照組：相位凍結，不轉也不呼吸（本系列自訂）", speak="對照組：相位凍結，不轉也不呼吸，本系列自訂")
    H = 4.4
    src_a = f"msd/ctrl_{CTRL_RHO}_active.npz"
    src_p = f"msd/ctrl_{CTRL_RHO}_passive.npz"
    av = PD.video(PM.trail_clip(src_a, *CTRL_P, CTRL_CROP, sec_per_period=SPP), height=H).move_to(LEFT * 3.3 + UP * 0.2)
    pv = PD.video(PM.trail_clip(src_p, *CTRL_P, CTRL_CROP, sec_per_period=SPP), height=H).move_to(RIGHT * 3.3 + UP * 0.2)
    al = mixed("會呼吸 ", f"$\\rho_0={CTRL_RHO}$", font_size=26, color=PD.SYNC).next_to(av, UP, buff=0.15)
    pl = mixed("不呼吸 ", f"$\\rho_0={CTRL_RHO}$", font_size=26, color=PD.NOISE).next_to(pv, UP, buff=0.15)
    cnt, num = period_counter(CTRL_P[0], SPP, av)
    cnt.next_to(Group(av, pv), DOWN, buff=0.2)
    scene.play(FadeIn(av), FadeIn(pv), FadeIn(al), FadeIn(pl), FadeIn(cnt), run_time=0.6)
    play_clips(scene, [av, pv], (CTRL_P[1] - CTRL_P[0]) * SPP, [
        ([f"同樣的初始位置、同樣的亂數，追 {CTRL_P[1] - CTRL_P[0]:g} 圈"], {}),
        (["左邊的軌跡比較長"], {}),
    ])
    num.clear_updaters()
    num.set_value(CTRL_P[1])
    PV.wait_voice(scene)
    scene.clear_stage()
    # 比值長條：每 10 圈一段，長條是「平均 ÷ 平均」，細線是各段比值的範圍
    PV.say(scene, "每 10 圈量一次：會呼吸的位移平方，除以不呼吸的")
    rhos = ["1.4", "1.6", "1.7", "1.8"]
    xs = [-3.6, -1.2, 1.2, 3.6]
    base_y, ymax = -1.9, 4.2
    k = ymax / max(ct[r_]["ratio_max"] for r_ in rhos)          # 比值 1 的高度
    one = DashedLine([xs[0] - 0.9, base_y + k, 0], [xs[-1] + 0.9, base_y + k, 0], stroke_color=PD.NOISE, stroke_width=2)
    one_l = zh("一樣", font_size=20, color=PD.NOISE).next_to(one, RIGHT, buff=0.1)
    labs = VGroup(*[mixed(f"$\\rho_0={rho}$", font_size=24, color=PD.HYDRO).next_to([x, base_y, 0], DOWN, buff=0.15)
                    for rho, x in zip(rhos, xs)])
    scene.play(FadeIn(labs), ShowCreation(one), FadeIn(one_l), run_time=0.5)
    for rho, x in zip(rhos, xs):
        c = ct[rho]
        v = c["ratio"]
        b = Rectangle(width=1.0, height=v * k, fill_color=PD.SYNC, fill_opacity=0.8, stroke_width=0)
        b.move_to([x, base_y, 0], aligned_edge=DOWN)
        lo_p, hi_p = [x, base_y + c["ratio_min"] * k, 0], [x, base_y + c["ratio_max"] * k, 0]
        err = VGroup(Line(lo_p, hi_p), Line(np.add(lo_p, LEFT * 0.15), np.add(lo_p, RIGHT * 0.15)),
                     Line(np.add(hi_p, LEFT * 0.15), np.add(hi_p, RIGHT * 0.15))).set_stroke(PD.HYDRO, 2.5)
        t = Tex(f"\\times{v:.1f}", font_size=30).set_color(PD.SYNC).next_to(VGroup(b, err), UP, buff=0.12)
        PS.cue(scene, "dot")
        scene.play(GrowFromEdge(b, DOWN), FadeIn(err), FadeIn(t), run_time=0.6)
    a14, c18 = ct["1.4"], ct["1.8"]
    mid_lo = min(ct["1.6"]["ratio_min"], ct["1.7"]["ratio_min"])
    mid_hi = max(ct["1.6"]["ratio_max"], ct["1.7"]["ratio_max"])
    mid = (ct["1.6"]["ratio"] + ct["1.7"]["ratio"]) / 2
    PV.say(scene, "$\\rho_0=1.4$", f"，不擠的時候差不多：{a14['ratio']:.1f} 倍",
           speak=f"rho 0 等於 1.4，不擠的時候差不多：{a14['ratio']:.1f} 倍")
    PV.say(scene, "$\\rho_0=1.6$", "、", "$1.7$", f"：平均約 {mid:.1f} 倍，但各段從 {mid_lo:.1f} 到 {mid_hi:.1f} 倍都有",
           speak=f"rho 0 等於 1.6、1.7：平均約 {mid:.1f} 倍，但各段從 {mid_lo:.1f} 到 {mid_hi:.1f} 倍都有")
    PV.say(scene, "$\\rho_0=1.8$", f"：每一段都是 {c18['ratio_min']:.1f} 到 {c18['ratio_max']:.1f} 倍",
           speak=f"rho 0 等於 1.8：每一段都是 {c18['ratio_min']:.1f} 到 {c18['ratio_max']:.1f} 倍")
    PV.say(scene, "越擠，呼吸的效果越明顯；但每個密度只跑了一次", color=PD.SYNC)
    scene.clear_stage()


# ---------------------------------------------------------------- 7 還不知道的
def beat_open(scene):
    PV.say(scene, "還沒解決的：", "$\\rho_0\\ge1.6$", " 的 MSD 還在慢慢往上爬",
           speak="還沒解決的：rho 0 大於等於 1.6 的 MSD 還在慢慢往上爬")
    PV.say(scene, "是整片晶格一起晃，還是少數換了鄰居的粒子在流？")
    PV.say(scene, "而且越擠的系統，到第 50 圈都還在變慢")
    PV.say(scene, "要跑更久、多跑幾次才分得出來")
    scene.clear_stage()
    PS.cue(scene, "close")
    PV.say(scene, "擠住了像固體；呼吸，讓它鬆動一點。", color=PD.SYNC)
    scene.wait(0.6)


class P09SolidOrFluid(ChuScene):
    def construct(self):
        self.show_header("P09 固體還是流體？")
        check_math()
        beat_question(self)
        beat_trails(self)
        beat_msd_def(self)
        beat_msd_data(self)
        beat_neighbours(self)
        beat_breathing(self)
        beat_open(self)
