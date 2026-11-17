"""
pam_sound.py —— pulsating_am 的音效（在 codes\\ 底下 import：from utils import pam_sound as PS）

音效來源：taira-komori.net 的免費音效（本機 C:\\MyFortran\\workspall\\downweb104\\files_2026-10-20\\taira-komori.net\\sound_os2，
walkart 的有聲版也用這個庫）。原檔不進 git；處理過的 wav 快取在 codes\\data\\sfx\\（也不進 git，刪掉會自動重做）。

做法：場景在 self.play(...) 之前呼叫 cue()，用 ManimGL 內建的 scene.add_sound() 把聲音放在「現在 + at 秒」。
聲音跟著場景時間走，所以改了 run_time、連續播放 PamDemo 都不會對不上。

    from utils import pam_sound as PS
    PS.cue(self, "question")                                  # 問題字幕出現的同時
    PS.cue(self, "bump", at=PS.at_progress(1.5, smooth, 0.6))  # 動畫進行到 60% 時（例如兩顆粒子碰到）
    self.play(..., run_time=1.5)
    PS.beats(self, t0=0.25, period=2.0, n=4)                   # 脈動：每次長到最大時一聲心跳
    PS.bed(self, "wave_bed", duration=18)                     # 鋪底，長度剛好 18 秒，頭尾淡入淡出

    python -X utf8 utils\\pam_sound.py --check      做快取並檢查（不需要 manimgl）
    python -X utf8 utils\\pam_sound.py --preview    把全部音效依序接成 data\\sfx\\_preview.wav（附 _preview.txt 對照表）試聽

環境變數 PAM_SFX=0 會關掉所有音效（例如只想看畫面時）。
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

from pydub import AudioSegment
from pydub.silence import detect_leading_silence

SRC = Path(r"C:\MyFortran\workspall\downweb104\files_2026-10-20\taira-komori.net\sound_os2")
CACHE = Path(__file__).resolve().parents[1] / "data" / "sfx"
RATE = 44100
PROC_VERSION = 2                              # 改了處理方式就加 1，快取會重做

# 音量等級（處理後）：事件音以峰值對齊，鋪底以平均音量對齊
LOUD, NORMAL, SOFT = -8.0, -11.0, -15.0      # 峰值 dBFS
BED = -34.0                                   # 鋪底的平均 dBFS（遠低於事件音）

# key: (來源 "類別/檔名", 擷取 (起, 訖) 秒或 None, 種類 "event"/"bed", 音量, 用途)
SFX = {
    # —— 每幕共用的骨架 ——
    "title":    ("playing01/pianoC", None, "event", SOFT, "標題出現（輕柔的單音）"),
    "question": ("anime01/question", None, "event", NORMAL, "開場的問題字幕"),
    "eq":       ("putting01/putting_a_pencil", None, "event", NORMAL, "一條式子寫完（放下鉛筆）"),
    "term":     ("game01/blip03", None, "event", SOFT, "式子的某一項亮起"),
    "reveal":   ("anime01/bright_bell1", None, "event", NORMAL, "先猜再揭曉：答案出現"),
    "correct":  ("game01/correct_answer1", None, "event", SOFT, "核對相等（數值＝公式）"),
    "zoom":     ("game01/select05", None, "event", SOFT, "鏡頭拉近／切換小視窗"),
    "close":    ("anime01/blackout_harp1", None, "event", NORMAL, "結尾的收束字幕"),
    # —— 粒子的動作 ——
    "beat":     ("human01/heartbeats", (0.0, 1.35), "event", NORMAL, "一次心跳（撲通）：粒子長到最大的瞬間；用 beats() 對齊脈動"),
    "inflate":  ("event01/blewing_into_a_balloon", (0.0, 2.0), "event", SOFT, "粒子慢慢脹大（吹氣球）"),
    "squeeze":  ("horror02/air_pump", (0.0, 1.6), "event", SOFT, "擠不下、被壓住"),
    "bump":     ("playing01/dropping_a_shogi_piece1", None, "event", NORMAL, "兩顆粒子碰到（a = 1）"),
    "spring":   ("anime01/spring", None, "event", SOFT, "排斥把兩顆推開"),
    "sync":     ("jidaigeki01/wind_bell2", None, "event", NORMAL, "相位對齊（風鈴）"),
    "noise":    ("game01/jump03", None, "event", SOFT, "雜訊把珠子踢過一個凹槽"),
    "tick":     ("electric01/clock1", (0.46, 0.98), "event", SOFT, "時鐘滴答：轉完一圈／游標走一格"),
    "stuck":    ("car01/emergency_brake1", None, "event", NORMAL, "卡住（arrested）"),
    # —— 相圖、波、缺陷 ——
    "dot":      ("game01/poka01", None, "event", SOFT, "相圖上一個點、一根箭頭出現（cue_series 會限速）"),
    "region":   ("magic01/strange_bell", None, "event", NORMAL, "相圖的一塊區域填色"),
    "scan":     ("electric01/scaner1", None, "bed", -30.0, "沿 ρ0 走一條路（掃描聲鋪底）"),
    "wave":     ("magic01/magic_wave1", None, "event", NORMAL, "一種波出現"),
    "defect":   ("magic01/bubble_attack1", None, "event", SOFT, "缺陷成對出生或湮滅"),
    "wind":     ("magic01/warp1", None, "event", NORMAL, "沿缺陷繞一圈，相位多了 2π"),
    "wave_bed": ("nature01/ocean_wave1", (5.0, 121.0), "bed", BED, "整片波的鋪底（海浪）"),
    # —— 流體 ——
    "merge":    ("magic01/magic5", None, "event", NORMAL, "粗粒化：許多箭頭合成一根"),
    "rotate":   ("sf01/machine_rotation1", (0.0, 3.0), "event", SOFT, "所有相位一起轉 Φ（規範變換）"),
    "flip":     ("game01/powerdown03", None, "event", SOFT, "轉向反過來（CW → CCW）"),
    "hydro_bed": ("magic01/fairies1", None, "bed", BED, "流體模擬的鋪底（閃爍）"),
}


def enabled():
    return os.environ.get("PAM_SFX", "1") != "0"


def _spec_hash(key):
    return hashlib.md5(repr((PROC_VERSION, SFX[key])).encode()).hexdigest()[:8]


def _source(key):
    name = SFX[key][0]
    hits = sorted(SRC.glob(name + ".*"))
    if not hits:
        raise FileNotFoundError(f"音效 {key}: 找不到 {SRC / name}.*")
    return hits[0]


def _process(key):
    name, cut, kind, level, _ = SFX[key]
    a = AudioSegment.from_file(_source(key)).set_frame_rate(RATE).set_channels(2).set_sample_width(2)
    if cut is not None:
        a = a[int(1000 * cut[0]):int(1000 * cut[1])]
    if kind == "event":
        lead = detect_leading_silence(a, silence_threshold=a.max_dBFS - 36.0, chunk_size=5)
        a = a[max(lead - 5, 0):]                      # 事件音一開頭就是聲音：對齊才準
        a = a.apply_gain(level - a.max_dBFS)
        a = a.fade_out(min(60, len(a) // 4))
    else:
        a = a.apply_gain(level - a.dBFS)
        if a.max_dBFS > -6.0:
            a = a.apply_gain(-6.0 - a.max_dBFS)
    return a


def prepare(key):
    """回傳處理好的 wav 路徑（有快取就直接用；SFX 改了會自動重做）。"""
    if key not in SFX:
        raise KeyError(f"沒有這個音效：{key}（可用：{', '.join(SFX)}）")
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"{key}_{_spec_hash(key)}.wav"
    if not out.exists():
        for old in CACHE.glob(f"{key}_*.wav"):
            old.unlink()
        _process(key).export(out, format="wav")
    return out


def length(key):
    """處理後的長度（秒），給場景估算留白用。"""
    return AudioSegment.from_file(prepare(key)).duration_seconds


# ---------------------------------------------------------------- 時間對齊

def at_progress(run_time, rate_func, s):
    """一個 run_time 秒、用 rate_func 的動畫，進度到達 s（0–1）的時刻（秒）。
    例：兩顆粒子在 alpha = 0.6 時碰到 → cue(scene, "bump", at=at_progress(1.5, smooth, 0.6))。"""
    lo, hi = 0.0, 1.0
    if rate_func(1.0) < s:
        return run_time
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if rate_func(mid) < s:
            lo = mid
        else:
            hi = mid
    return hi * run_time


_last = {}


def _now(scene):
    return scene.get_time()


def cue(scene, key, at=0.0, gain=0.0):
    """在「場景現在的時間 + at 秒」放一個音效。要在 self.play 之前呼叫（at 是這次 play 裡的秒數）。"""
    if not enabled():
        return
    t = _now(scene) + at
    _last[(id(scene), key)] = t
    scene.add_sound(str(prepare(key)), time_offset=at, gain=gain or None)


def cue_series(scene, key, times, gain=0.0, min_gap=0.15, max_n=16):
    """一串事件（例如相圖上的點陸續出現）：相鄰太近的省略，最多 max_n 聲，越後面越輕一點。"""
    if not enabled():
        return
    kept, last = [], -1e9
    for t in sorted(times):
        if t - last >= min_gap:
            kept.append(t)
            last = t
    if len(kept) > max_n:
        idx = [round(i * (len(kept) - 1) / (max_n - 1)) for i in range(max_n)]
        kept = [kept[i] for i in idx]
    for i, t in enumerate(kept):
        cue(scene, key, at=t, gain=gain - 3.0 * i / max(len(kept) - 1, 1))


def beats(scene, t0, period, n, key="beat", gain=0.0):
    """脈動對齊：從 at = t0 起每 period 秒一聲，共 n 聲。
    t0 取「粒子第一次長到最大」的時刻：θ(t) = θ0 + ω t 時，t0 = ((π/2 − θ0) mod 2π)/ω，period = 2π/ω（換成畫面秒數）。"""
    for k in range(n):
        cue(scene, key, at=t0 + k * period, gain=gain)


def phase_hits(ts, theta, level=1.5707963267948966):
    """相位 θ(t)（未取模、遞增為主）每次越過 level + 2πk 的時刻（線性內插）。
    用法：兩顆粒子各自的 θ_i(t) → 各自的心跳時刻 → 先聽到兩聲錯開的撲通，同步後合成一聲。"""
    import math
    out = []
    for k in range(1, len(ts)):
        a = math.floor((theta[k - 1] - level) / (2 * math.pi))
        b = math.floor((theta[k] - level) / (2 * math.pi))
        if b > a:                                    # 往前越過（往回越過不算）
            target = level + 2 * math.pi * b
            d = theta[k] - theta[k - 1]
            f = (target - theta[k - 1]) / d if d else 0.0
            out.append(ts[k - 1] + f * (ts[k] - ts[k - 1]))
    return out


def bed(scene, key, duration, at=0.0, fade_in=1.0, fade_out=1.5, gain=0.0):
    """鋪底：剪成剛好 duration 秒（不夠就循環），頭尾淡入淡出；聲音不會超出這段時間。"""
    if not enabled() or duration <= 0:
        return
    base = AudioSegment.from_file(prepare(key))
    seg = base
    while seg.duration_seconds < duration:
        seg = seg.append(base, crossfade=min(400, len(base) // 4))
    seg = seg[:int(1000 * duration)].fade_in(int(1000 * fade_in)).fade_out(int(1000 * fade_out))
    out = CACHE / f"_bed_{key}_{_spec_hash(key)}_{int(1000 * duration)}.wav"
    if not out.exists():
        seg.export(out, format="wav")
    scene.add_sound(str(out), time_offset=at, gain=gain or None)


def play(scene, *anims, sfx=None, at=0.0, **kw):
    """cue 加 play：PS.play(self, FadeIn(x), sfx="question")。"""
    if sfx:
        cue(scene, sfx, at=at)
    scene.play(*anims, **kw)


# ---------------------------------------------------------------- 自我測試與試聽

def check(verbose=True):
    argv, sys.argv = sys.argv, sys.argv[:1]      # manimlib 匯入時會解析命令列參數
    try:
        from manimlib.utils.sounds import get_full_sound_file_path
    finally:
        sys.argv = argv
    for key, (name, cut, kind, level, _) in SFX.items():
        p = prepare(key)
        a = AudioSegment.from_file(p)
        assert a.frame_rate == RATE and a.channels == 2, key
        assert a.max_dBFS <= -5.9, (key, a.max_dBFS)
        if kind == "event":
            assert abs(a.max_dBFS - level) < 0.2, (key, a.max_dBFS)
            assert detect_leading_silence(a, silence_threshold=a.max_dBFS - 36.0, chunk_size=5) <= 10, key
        else:
            assert a.dBFS <= level + 0.5, (key, a.dBFS)
        assert Path(get_full_sound_file_path(str(p))).resolve() == p.resolve(), key
        if verbose:
            print(f"  {key:10s} {a.duration_seconds:6.2f} s  峰值 {a.max_dBFS:6.1f}  平均 {a.dBFS:6.1f}  {name}")
    assert abs(at_progress(2.0, lambda t: t, 0.25) - 0.5) < 1e-9
    print(f"pam_sound.check 通過：{len(SFX)} 個音效")


def preview():
    out = AudioSegment.silent(500, frame_rate=RATE).set_channels(2)
    lines = ["# _preview.wav 對照表（秒：音效 —— 用途）"]
    for key, spec in SFX.items():
        a = AudioSegment.from_file(prepare(key))
        if spec[2] == "bed":
            a = a[:6000].fade_in(500).fade_out(800)
        lines.append(f"{out.duration_seconds:7.2f}: {key} —— {spec[4]}")
        out = out + a + AudioSegment.silent(700, frame_rate=RATE).set_channels(2)
    CACHE.mkdir(parents=True, exist_ok=True)
    out.export(CACHE / "_preview.wav", format="wav")
    (CACHE / "_preview.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"寫出 {CACHE / '_preview.wav'}（{out.duration_seconds:.1f} 秒）與 _preview.txt")


if __name__ == "__main__":
    if "--preview" in sys.argv:
        preview()
    else:
        check()
