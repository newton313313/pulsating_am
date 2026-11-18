"""
p05_phase_diagram.py —— P05 序參數與相圖（P05PhaseDiagram）

序參數 r = |Σ e^{iθ}|/N（色輪上的箭頭相加）→ 沿 ε = 10 走一條路（ρ0 0.8 → 1.9）→ 本系列 72 點的相圖與三條邊界
→ ρ0 = 1.3、0.8 的遲滯（ε 上行／下行）。數據：codes\\data\\p05\\scan_cls.txt、每點 npz；codes\\data\\prod\\hyst_rho*.npz。
執行（在 combkit\\ 內）：python tools/render_check.py <codes>/scenes/p05_phase_diagram.py P05PhaseDiagram --config <codes>/custom_config.yml --tile 480
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, r"C:\mypython\manim\projects\combkit")

import numpy as np  # noqa: E402
from manimlib import *  # noqa: E402,F403

from combkit.draw.scene_base import ChuScene  # noqa: E402
from combkit.draw.styles import zh, mixed  # noqa: E402
from utils import pam_draw as PD  # noqa: E402
from utils import pam_sound as PS  # noqa: E402
from utils import pam_voice as PV  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"
WALK = [0.8, 1.0, 1.2, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9]
EPS = [1.0, 2.0, 3.0, 5.0, 8.0, 10.0, 14.0, 20.0]
CLS_NAME = {"C": "同步轉動", "W": "波／圖樣", "A": "卡住", "K": "沒對齊（粗化中）"}
P0, P1 = 38.001, 39.9          # 「走一條路」每點播最後 2 圈裡的這一段（圈）
PER = 1.4286                 # 畫面上自由轉一圈的秒數


# ---------------------------------------------------------------- 數據
def load_scan():
    rows = {}
    with open(DATA / "p05" / "scan_cls.txt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            s = line.split()
            rows[(round(float(s[0]), 2), round(float(s[1]), 1))] = dict(
                r=float(s[2]), nu=float(s[3]), cls=s[4], pairs=int(s[5]))
    return rows


def hyst(rho):
    z = np.load(DATA / "prod" / f"hyst_rho{rho:.2f}.npz")
    up = np.array([r[len(r) // 3:].mean() for r in z["up_r"]])
    dn = np.array([r[len(r) // 3:].mean() for r in z["down_r"]])
    return z["eps"].astype(float), up, dn, int(z["periods"])


def order_r(thetas):
    return float(abs(np.exp(1j * np.asarray(thetas)).mean()))


CASES = [("全同步", np.full(8, 0.9)),
         ("亂相", np.random.default_rng(5).uniform(0, TAU, 8)),
         ("一條波", 0.3 + TAU * np.arange(8) / 8)]


def walk_hits(rho, cls):
    """這一段影片裡心跳的時刻（畫面秒）：同步用整體相位；波用 4 顆粒子各自的相位（散開）；卡住沒有心跳。"""
    if cls == "A":
        return [], 0.0
    z = np.load(DATA / "p05" / f"rho{rho:.2f}_eps10.npz")
    ts = (z["t_frame"] / TAU - P0) * PER
    th = z["theta"].astype(float)
    if cls == "W":
        out = []
        for j in (0, 1000, 2000, 3000):
            out += PS.phase_hits(ts, np.unwrap(th[:, j]))
        gain = -10.0
    else:
        psi = np.unwrap(np.angle(np.exp(1j * th).mean(axis=1)))
        out = PS.phase_hits(ts, psi)
        gain = 0.0 if cls == "C" else -6.0
    dur = (P1 - P0) * PER
    return [t for t in out if 0.05 < t < dur - 0.05], gain


def check_math():
    S = load_scan()
    assert len(S) == 72
    w = PD.why()                                                           # 小測試（sims\why_diff.py T1、T2）
    assert w["T1a"]["rho0"] == 0.8 and w["T1a"]["N"] == 1000 and abs(w["T1a"]["r_quarter"] - 0.92) < 1e-9
    assert w["T2"]["sigma0"] == 0.5 and w["T2"]["rho0"] == 1.5 and w["T2"]["r"] > 0.99
    walk = [S[(r, 10.0)] for r in WALK]
    assert "".join(w["cls"] for w in walk) == "KKCCCCWWA"
    assert abs(walk[0]["r"] - 0.481) < 1e-9 and abs(walk[6]["r"] - 0.774) < 1e-9 and walk[8]["nu"] == 0.0
    cnt = {c: sum(1 for v in S.values() if v["cls"] == c) for c in "CAWK"}
    assert cnt == {"C": 22, "A": 13, "W": 20, "K": 17}, cnt
    assert S[(1.7, 1.0)]["pairs"] == 7 and S[(1.7, 1.0)]["cls"] == "W"
    assert all(S[(r, e)]["cls"] == "W" for r in (1.6, 1.7) for e in (1.0, 2.0, 3.0))
    assert S[(1.0, 14.0)]["cls"] == "C" and S[(1.0, 10.0)]["cls"] == "K" and S[(1.2, 5.0)]["cls"] == "C"
    assert all(S[(0.8, e)]["cls"] == "K" for e in EPS)
    r = [order_r(t) for _, t in CASES]
    assert abs(r[0] - 1) < 1e-12 and r[1] < 0.5 and r[2] < 1e-12
    assert np.allclose(np.degrees(np.diff(CASES[2][1])), 45.0)
    assert round(S[(1.2, 10.0)]["nu"], 2) == 0.97 and round(S[(1.6, 10.0)]["nu"], 2) == 0.77
    e, up, dn, per = hyst(1.3)
    assert per == 15 and e[1] == 1.0
    assert abs(up[1] - 0.45) < 0.01 and abs(dn[1] - 0.89) < 0.01 and abs(up[2] - 0.77) < 0.01 and abs(dn[2] - 0.94) < 0.01
    e, up, dn, _ = hyst(0.8)
    assert up[-1] < 0.7 and dn[-1] > 0.9 and abs(up[-1] - 0.68) < 0.01
    for rho in WALK:
        assert PD.clip_info(f"rho{rho:.2f}_eps10")["dense"][0] <= P0


# ---------------------------------------------------------------- 1–2 序參數
def arrow_chain(thetas, center, box=(3.4, 2.4)):
    pts = [np.zeros(3)]
    for th in thetas:
        pts.append(pts[-1] + np.array([np.cos(th), np.sin(th), 0.0]))
    pts = np.array(pts)
    lo, hi = pts.min(0), pts.max(0)
    s = min(box[0] / max(hi[0] - lo[0], 1e-6), box[1] / max(hi[1] - lo[1], 1e-6), 0.55)
    pts = (pts - (lo + hi) / 2) * s + np.array(center)
    arrows = VGroup(*[Arrow(pts[k], pts[k + 1], buff=0, thickness=3.0, fill_color=PD.phase_hex(th))
                      for k, th in enumerate(thetas)])
    if np.linalg.norm(pts[-1] - pts[0]) > 0.05:
        res = Arrow(pts[0], pts[-1], buff=0, thickness=5.0, fill_color=PD.HYDRO)
    else:
        res = Dot(pts[0], radius=0.09, fill_color=PD.HYDRO)
    return arrows, res


def beat_order(scene):
    PS.cue(scene, "question")
    PV.say(scene, "怎麼用一個數字，分辨「大家同步」和「到處是波」？")
    eq = Tex(r"r=\frac{1}{N}\Big|\sum_{j=1}^{N} e^{\mathrm{i}\theta_j}\Big|", font_size=60).move_to(UP * 2.35)
    PS.cue(scene, "eq", at=1.0)
    scene.play(Write(eq), run_time=1.2)
    PV.say(scene, "每顆粒子的相位是色輪上的一根箭頭，", "$r$", " 是箭頭平均起來的長度",
           speak="每顆粒子的相位是色輪上的一根箭頭，r 是箭頭平均起來的長度")
    centers = [LEFT * 4.6 + DOWN * 0.45, DOWN * 0.45, RIGHT * 4.6 + DOWN * 0.45]
    lines = ["全同步：箭頭排成一直線", "亂相：箭頭繞來繞去", "一條波：相位沿路均勻轉一圈"]
    for (name, th), c, line in zip(CASES, centers, lines):
        arrows, res = arrow_chain(th, c)
        r = order_r(th)
        lab = zh(name, font_size=28, color=PD.HYDRO).move_to(c + UP * 1.55)
        val = Tex(rf"r={r:.2f}", font_size=40).move_to(c + DOWN * 1.85)
        val.set_color(PD.GOOD if r > 0.9 else PD.HYDRO)
        PV.say(scene, line, wait=False)
        scene.play(FadeIn(lab), run_time=0.4)
        lag = 0.15
        PS.cue_series(scene, "dot", [k * lag * 1.6 / (1 + lag * 7) for k in range(8)])
        scene.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=lag), run_time=1.6)
        PS.cue(scene, "merge")
        scene.play(GrowArrow(res) if isinstance(res, Arrow) else FadeIn(res, scale=2), FadeIn(val), run_time=0.8)
        PV.wait_voice(scene)
    PV.say(scene, "波的 ", "$r=0$", "，看起來和亂相一樣", speak="波的 r 等於 0，看起來和亂相一樣")
    PV.say(scene, "但相鄰的粒子只差 45 度：局部其實是有序的")
    scene.clear_stage()


# ---------------------------------------------------------------- 3 走一條路
def mini_axes(xr, yr, W, H, center):
    """不經過原點的座標軸（ManimGL 的 Axes 會把 y 軸畫在 x = 0）。"""
    o = np.array(center, float) - np.array([W / 2, H / 2, 0])

    def c2p(x, y):
        return o + np.array([(x - xr[0]) / (xr[1] - xr[0]) * W, (y - yr[0]) / (yr[1] - yr[0]) * H, 0])
    g = VGroup(Line(c2p(xr[0], yr[0]), c2p(xr[1], yr[0])), Line(c2p(xr[0], yr[0]), c2p(xr[0], yr[1])))
    g.set_stroke(PD.NOISE, 2)
    return g, c2p


def beat_walk(scene, S):
    PV.say(scene, "固定 ", "$\\varepsilon=10$", "，讓密度 ", "$\\rho_0$", " 從 0.8 走到 1.9")
    ax, c2p = mini_axes((0.7, 2.0), (0.0, 1.0), 5.4, 3.3, RIGHT * 3.55 + UP * 0.6)
    xl = VGroup(*[Tex(f"{v:.1f}", font_size=24).next_to(c2p(v, 0), DOWN, buff=0.12) for v in (0.8, 1.2, 1.6, 2.0)])
    yl = VGroup(*[Tex(f"{v:g}", font_size=24).next_to(c2p(0.7, v), LEFT, buff=0.12) for v in (0, 0.5, 1)])
    xt = Tex(r"\rho_0", font_size=34).next_to(c2p(2.0, 0), RIGHT, buff=0.15)
    leg = VGroup(Tex(r"\langle r\rangle", font_size=32), Tex(r"\langle\nu\rangle", font_size=32))
    leg[0].set_color(PD.SYNC)
    leg[1].set_color(PD.DRIVE)
    leg.arrange(RIGHT, buff=0.6).next_to(ax, UP, buff=0.15)
    vlab = mixed("$\\varepsilon=10$", "、", "$N=4000$", "、第 38–40 圈", font_size=24, color=PD.HYDRO)
    vlab.move_to(LEFT * 3.7 + UP * 2.85)
    scene.play(FadeIn(ax), FadeIn(xl), FadeIn(yl), FadeIn(xt), FadeIn(leg), FadeIn(vlab), run_time=0.8)
    dur = (P1 - P0) * PER
    PS.bed(scene, "scan", duration=dur * len(WALK) + 0.6)
    say_at = {0: (["低密度：大家都在轉，但沒有對齊"], {}),
              2: (["1.2 到 1.6：同步轉動，", "$r$", " 接近 1"], dict(speak="1.2 到 1.6：同步轉動，r 接近 1")),
              6: (["1.7、1.8：波，", "$r$", " 掉下來，", "$\\nu$", " 也變小"],
                  dict(speak="1.7、1.8：波，r 掉下來，nu 也變小")),
              8: (["1.9：全部卡住，", "$\\nu=0$", "，心跳停了"], dict(speak="1.9：全部卡住，nu 等於 0，心跳停了"))}
    prev = None
    vid = None
    readout = None
    dots = VGroup()
    for i, rho in enumerate(WALK):
        w = S[(rho, 10.0)]
        new = PD.video(PD.clip(f"rho{rho:.2f}_eps10", P0, P1), height=4.4).move_to(LEFT * 3.7 + UP * 0.35)
        dr = Dot(c2p(rho, w["r"]), radius=0.07, fill_color=PD.SYNC)
        dn = Dot(c2p(rho, w["nu"]), radius=0.07, fill_color=PD.DRIVE)
        segs = VGroup()
        if prev is not None:
            segs.add(Line(c2p(prev["rho"], prev["r"]), dr.get_center(), stroke_color=PD.SYNC, stroke_width=2.5),
                     Line(c2p(prev["rho"], prev["nu"]), dn.get_center(), stroke_color=PD.DRIVE, stroke_width=2.5))
        col = PD.REGION[w["cls"]]
        ro = mixed(f"$\\rho_0={rho:.1f}$", f"$\\langle r\\rangle={w['r']:.2f}$", f"$\\langle\\nu\\rangle={w['nu']:.2f}$",
                   CLS_NAME[w["cls"]], font_size=22, color=PD.HYDRO, buff=0.28)
        ro[-1].set_color(col)
        ro.move_to(RIGHT * 3.55 + DOWN * 1.95)
        if vid is not None:
            vid.clear_updaters()
            scene.remove(vid)
        scene.add(new)
        vid = new
        hits, gain = walk_hits(rho, w["cls"])
        PS.cue_series(scene, "beat", hits, gain=gain, min_gap=0.12, max_n=8)
        if w["cls"] == "A":
            PS.cue(scene, "stuck", at=0.2)
        t0 = scene.get_time()
        vid.play_from(0)
        anims = [FadeIn(dr, scale=2), FadeIn(dn, scale=2), ShowCreation(segs)]
        anims.append(FadeIn(ro) if readout is None else FadeTransform(readout, ro))
        scene.play(*anims, run_time=0.35)
        readout = ro
        dots.add(dr, dn, segs)
        if i in say_at:
            parts, kw = say_at[i]
            PV.say(scene, *parts, wait=False, **kw)
        left = t0 + dur - scene.get_time()
        if left > 0.02:
            scene.wait(left)
        prev = dict(rho=rho, r=w["r"], nu=w["nu"])
    vid.clear_updaters()
    PV.wait_voice(scene)
    PV.say(scene, "同步轉動的 ", "$\\nu$", " 從 0.97 降到 0.77：越擠轉得越慢",
           speak="同步轉動的 nu 從 0.97 降到 0.77：越擠轉得越慢")
    scene.clear_stage()


# ---------------------------------------------------------------- 4 相圖
CW_, CH_ = 0.72, 0.5
X0_, Y0_ = -4.75, -1.55


def cell_xy(i, j):
    return np.array([X0_ + i * CW_, Y0_ + j * CH_, 0.0])


def beat_diagram(scene, S):
    PV.say(scene, "換成整張圖：9 種密度乘 8 種同步強度，共 72 點")
    sq = VGroup()
    for i, rho in enumerate(WALK):
        for j, e in enumerate(EPS):
            c = S[(rho, e)]["cls"]
            sq.add(Rectangle(width=CW_ * 0.92, height=CH_ * 0.88, fill_color=PD.REGION[c], fill_opacity=0.85,
                             stroke_width=0).move_to(cell_xy(i, j)))
    xl = VGroup(*[Tex(f"{r:.1f}", font_size=22).move_to(cell_xy(i, -1) + UP * 0.12) for i, r in enumerate(WALK)])
    yl = VGroup(*[Tex(f"{e:g}", font_size=22).move_to(cell_xy(-1, j) + RIGHT * 0.1) for j, e in enumerate(EPS)])
    xt = Tex(r"\rho_0", font_size=32).next_to(xl, RIGHT, buff=0.25)
    yt = Tex(r"\varepsilon", font_size=34).next_to(yl, UP, buff=0.2)
    scene.play(FadeIn(xl), FadeIn(yl), FadeIn(xt), FadeIn(yt), run_time=0.5)
    rt, lag = 4.0, 0.05
    times = [PS.at_progress(rt, linear, k * lag / (1 + lag * 71)) for k in range(72)]
    PS.cue_series(scene, "dot", times)
    scene.play(LaggedStart(*[FadeIn(s, scale=0.5) for s in sq], lag_ratio=lag), run_time=rt)
    # 圖例
    title = VGroup(zh("本系列的相圖", font_size=28, color=PD.HYDRO),
                   mixed("$N=4000$", "，40 圈內", font_size=22, color=PD.NOISE)).arrange(DOWN, buff=0.12)
    title.move_to(UP * 2.2).align_to(RIGHT * 2.2, LEFT)
    scene.play(FadeIn(title), run_time=0.4)
    order = ["C", "W", "A", "K"]
    leg = VGroup()
    for k, c in enumerate(order):
        n = sum(1 for v in S.values() if v["cls"] == c)
        row = VGroup(Square(0.28, fill_color=PD.REGION[c], fill_opacity=0.9, stroke_width=0),
                     zh(f"{CLS_NAME[c]}  {n} 點", font_size=22, color=PD.HYDRO)).arrange(RIGHT, buff=0.18)
        leg.add(row)
    leg.arrange(DOWN, aligned_edge=LEFT, buff=0.2).next_to(title, DOWN, buff=0.3).align_to(title, LEFT)
    lines = {"C": ["橙色：同步轉動，在中等密度、夠大的 ", "$\\varepsilon$"],
             "W": ["淡紫：波與圖樣，在同步和卡住之間"],
             "A": ["玫瑰色：高密度全部卡住"],
             "K": ["霧藍：低密度還沒對齊——40 圈內沒有粗化完"]}
    for k, c in enumerate(order):
        idx = [n for n, (i, j) in enumerate((i, j) for i in range(9) for j in range(8))
               if S[(WALK[i], EPS[j])]["cls"] == c]
        PV.say(scene, *lines[c], wait=False,
               **(dict(speak="橙色：同步轉動，在中等密度、夠大的 epsilon") if c == "C" else {}))
        PS.cue(scene, "region")
        scene.play(FadeIn(leg[k], shift=0.1 * RIGHT),
                   *[Indicate(sq[n], scale_factor=1.15, color=WHITE) for n in idx], run_time=1.2)
        PV.wait_voice(scene)
    # 三條邊界
    segs = {1: VGroup(), 2: VGroup(), 3: VGroup()}

    def kind(a, b):
        if "A" in (a, b):
            return 3
        if "K" in (a, b):
            return 1
        return 2
    for i in range(9):
        for j in range(8):
            a = S[(WALK[i], EPS[j])]["cls"]
            if i + 1 < 9:
                b = S[(WALK[i + 1], EPS[j])]["cls"]
                if a != b:
                    m = (cell_xy(i, j) + cell_xy(i + 1, j)) / 2
                    segs[kind(a, b)].add(Line(m + DOWN * CH_ / 2, m + UP * CH_ / 2))
            if j + 1 < 8:
                b = S[(WALK[i], EPS[j + 1])]["cls"]
                if a != b:
                    m = (cell_xy(i, j) + cell_xy(i, j + 1)) / 2
                    segs[kind(a, b)].add(Line(m + LEFT * CW_ / 2, m + RIGHT * CW_ / 2))
    top = cell_xy(0, 7)[1] + CH_ / 2 + 0.3
    lab_x = {1: (cell_xy(0, 0)[0] + cell_xy(1, 0)[0]) / 2, 2: cell_xy(5, 0)[0] + 0.1, 3: cell_xy(7, 0)[0] + 0.1}
    PV.say(scene, "畫出三條邊界：", "$\\varepsilon_{b,1}$", "、", "$\\varepsilon_{b,2}$", "、", "$\\varepsilon_{b,3}$",
           wait=False, speak="畫出三條邊界：epsilon b 1、epsilon b 2、epsilon b 3")
    for k in (1, 2, 3):
        segs[k].set_stroke(WHITE, 5)
        lab = Tex(rf"\varepsilon_{{b,{k}}}", font_size=30).move_to([lab_x[k], top, 0])
        PS.cue(scene, "term")
        scene.play(ShowCreation(segs[k]), FadeIn(lab), run_time=1.0)
    PV.wait_voice(scene)
    PV.say(scene, "走向和論文 Fig. 2(a) 一樣：", "$\\varepsilon_{b,1}$", " 隨密度變小、", "$\\varepsilon_{b,3}$", " 幾乎直立",
           speak="走向和論文 Fig. 2(a) 一樣：epsilon b 1 隨密度變小、epsilon b 3 幾乎直立")
    paper = VGroup(zh("論文 Fig. 2(a)：", font_size=20, color=PD.NOISE),
                   mixed("同步 ", "$\\rho_0\\lesssim 1.5$", "、卡住 ", "$\\rho_0\\gtrsim 1.8$", font_size=20, color=PD.HYDRO),
                   zh("本系列：同步到 1.6、", font_size=20, color=PD.HYDRO),
                   zh("卡住從 1.8–1.9 開始", font_size=20, color=PD.HYDRO))
    paper.arrange(DOWN, aligned_edge=LEFT, buff=0.14).next_to(leg, DOWN, buff=0.45).align_to(leg, LEFT)
    scene.play(FadeIn(paper), run_time=0.6)
    PV.say(scene, "但位置整體往高密度移了約 0.2")
    w2 = PD.why()["T2"]
    PV.say(scene, "位置由本系列自訂的 ", "$\\sigma_0$", "、", "$\\mu_\\theta$", " 決定：小測試把 ", "$\\sigma_0$",
           " 改成 0.5，", "$\\rho_0=1.5$", " 就卡住了",
           speak="位置由本系列自訂的 sigma 0、mu theta 決定：小測試把 sigma 0 改成 0.5，rho 0 等於 1.5 就卡住了")
    assert w2["r"] > 0.99 and abs(w2["nu"]) < 0.01
    PV.say(scene, "低密度要很大的 ", "$\\varepsilon$", " 才對齊，比論文高很多：", wait=True,
           speak="低密度要很大的 epsilon 才對齊，比論文高很多")
    w1 = PD.why()["T1a"]
    PV.say(scene, "小測試：同樣 ", "$\\rho_0=0.8$", "，小盒子一千顆，25 圈內 ", "$\\langle r\\rangle$",
           f" 就到 {w1['r_quarter']:.2f}",
           speak=f"小測試：同樣 rho 0 等於 0.8，小盒子一千顆，25 圈內 r 就到 {w1['r_quarter']:.2f}")
    PV.say(scene, "所以是大盒子 40 圈內還沒粗化完，不是真的邊界")
    box = SurroundingRectangle(VGroup(*[sq[i * 8 + j] for i in (5, 6) for j in (0, 1, 2)]), buff=0.05,
                               stroke_color=WHITE, stroke_width=4)
    PS.cue(scene, "zoom")
    scene.play(ShowCreation(box), run_time=0.6)
    PV.say(scene, "還有和論文不同的：小 ", "$\\varepsilon$", " 也有螺旋與缺陷紊流",
           speak="還有和論文不同的：小 epsilon 也有螺旋與缺陷紊流")
    PV.say(scene, "$\\rho_0=1.7$", "、", "$\\varepsilon=1$", "：最後一幀有 7 對缺陷",
           speak="rho 0 等於 1.7、epsilon 等於 1：最後一幀有 7 對缺陷")
    scene.clear_stage()


# ---------------------------------------------------------------- 5 遲滯
def hyst_panel(rho, center):
    e, up, dn, _ = hyst(rho)
    ax = Axes(x_range=(0, 15, 5), y_range=(0, 1.0, 0.5), width=5.0, height=3.0,
              axis_config=dict(stroke_color=PD.NOISE, stroke_width=2, include_tip=False)).move_to(center)
    xl = VGroup(*[Tex(f"{v:d}", font_size=22).next_to(ax.c2p(v, 0), DOWN, buff=0.1) for v in (0, 5, 10, 15)])
    yl = VGroup(*[Tex(f"{v:g}", font_size=22).next_to(ax.c2p(0, v), LEFT, buff=0.1) for v in (0, 0.5, 1)])
    xt = Tex(r"\varepsilon", font_size=30).next_to(ax.c2p(15, 0), RIGHT, buff=0.12)
    yt = Tex(r"\langle r\rangle", font_size=28).next_to(ax.c2p(0, 1), UP, buff=0.12)
    ttl = Tex(rf"\rho_0={rho:.1f}", font_size=36).next_to(ax, UP, buff=0.45)

    def curve(vals, col):
        pts = [ax.c2p(a, b) for a, b in zip(e, vals)]
        ln = VMobject(stroke_color=col, stroke_width=3).set_points_as_corners(pts)
        ds = VGroup(*[Dot(p, radius=0.05, fill_color=col) for p in pts])
        return VGroup(ln, ds)
    return VGroup(VGroup(ax, xl, yl, xt, yt, ttl), curve(up, PD.DRIVE), curve(dn, PD.SYNC)), (e, up, dn)


def beat_hyst(scene):
    PV.say(scene, "同一個密度走兩條路：", "$\\varepsilon$", " 慢慢加大，或從大慢慢減小",
           speak="同一個密度走兩條路：epsilon 慢慢加大，或從大慢慢減小")
    g13, (e, up, dn) = hyst_panel(1.3, LEFT * 3.5 + DOWN * 0.1)
    g08, (e8, up8, dn8) = hyst_panel(0.8, RIGHT * 3.5 + DOWN * 0.1)
    key = VGroup(mixed("$\\varepsilon$", " 加大（狀態接續）", font_size=22, color=PD.DRIVE),
                 mixed("$\\varepsilon$", " 減小", font_size=22, color=PD.SYNC)).arrange(RIGHT, buff=0.8)
    key.move_to(UP * 2.95 + RIGHT * 0.6)
    scene.play(FadeIn(g13[0]), FadeIn(g08[0]), FadeIn(key), run_time=0.7)
    PS.cue(scene, "term")
    scene.play(ShowCreation(g13[1]), ShowCreation(g08[1]), run_time=1.5)
    PS.cue(scene, "term")
    scene.play(ShowCreation(g13[2]), ShowCreation(g08[2]), run_time=1.5)
    note = mixed("$\\varepsilon=1$", f"：{up[1]:.2f} 對 {dn[1]:.2f}", font_size=24, color=PD.HYDRO)
    note.move_to(g13[0][0].c2p(9.5, 0.2))
    PV.say(scene, "$\\rho_0=1.3$", "：小 ", "$\\varepsilon$", " 時兩條路的 ", "$r$", " 不一樣，有遲滯", wait=False,
           speak="rho 0 等於 1.3：小 epsilon 時兩條路的 r 不一樣，有遲滯")
    scene.play(FadeIn(note), run_time=0.5)
    PV.wait_voice(scene)
    PV.say(scene, "論文在 1.3 也看到遲滯：這是不連續的相變")
    note8 = mixed("$\\varepsilon=15$", f"：{up8[-1]:.2f} 對 {dn8[-1]:.2f}", font_size=24, color=PD.HYDRO)
    note8.move_to(g08[0][0].c2p(10, 0.15))
    PV.say(scene, "$\\rho_0=0.8$", "：我們也看到很大的遲滯", wait=False, speak="rho 0 等於 0.8：我們也看到很大的遲滯")
    scene.play(FadeIn(note8), run_time=0.5)
    PV.wait_voice(scene)
    PV.say(scene, "論文說 0.8 是連續、沒有遲滯；這裡和論文不同")
    PV.say(scene, "同一個原因：低密度粗化太慢，每個 ", "$\\varepsilon$", " 只跑了 15 圈",
           speak="同一個原因：低密度粗化太慢，每個 epsilon 只跑了 15 圈")
    scene.clear_stage()
    PS.cue(scene, "close")
    PV.say(scene, "兩塊有序區，被波隔開。", color=PD.SYNC)
    scene.wait(0.6)


class P05PhaseDiagram(ChuScene):
    def construct(self):
        self.show_header("P05 序參數與相圖")
        check_math()
        S = load_scan()
        beat_order(self)
        beat_walk(self, S)
        beat_diagram(self, S)
        beat_hyst(self)
