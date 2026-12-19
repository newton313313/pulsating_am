"""
music.py —— 把背景音樂混進已輸出的影片（在 codes\\ 執行；影像直接複製，不重 render、不覆寫原影片）

    python -X utf8 music.py              全部（八幕＋PamDemo_v2）→ renders\\music\\<影片名>.mp4
    python -X utf8 music.py P04 Demo     只做指定的（代號 P01…P08、Demo）
    python -X utf8 music.py --list       列出每幕用哪首

音樂檔：codes\\data\\music\\src\\*.mp3（使用者 2026-11-18 用 Gemini 生成，給本專案自由使用；不進 git）。
每首都比對應的幕長，所以一幕一首、不需要循環。做法：
  1. 從 offset 秒開始取一段和影片一樣長的音樂，音量調到平均約 −28 dBFS（依 data\\music\\analysis.json 量到的平均），頭淡入 1.5 秒、尾淡出 3 秒；
  2. 以原本的聲軌（配音＋音效）當觸發做 sidechain 壓縮：有人說話或有音效時，音樂自動壓低；
  3. 原聲軌＋壓過的音樂相加，限幅器防破音，影像直接複製。
  4. 「敲鐵門」（taira-komori knocking_an_iron_door1）疊在 P04 珠子第一次卡住的那一刻：
     位置 = 那句「…珠子滾進去，就停了。」配音念完的時刻（配音快取的 wav 和聲軌做互相關找起點；
     原本的「stuck」音效被配音蓋住，互相關找不到）。
注意（ffmpeg 4.3）：amix 依「還在播的輸入數」縮放，所以每個輸入都先 apad 到全長，再乘回輸入數；alimiter 要關 level（自動拉高）。
PamDemo_v2：用 blackdetect 找出幕與幕之間的全暗轉場，切成八段，每段放該幕的音樂，在轉場處交叉淡化。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REN = HERE / "renders"
OUT = REN / "music"
SRC = HERE / "data" / "music" / "src"
ANA = json.loads((HERE / "data" / "music" / "analysis.json").read_text(encoding="utf-8"))
KNOCK = SRC / "knocking_an_iron_door1.mp3"
SR = 22050
TARGET_DB = -28.0          # 音樂的平均音量（dBFS）
KNOCK_DB = -9.0            # 敲門聲相對原檔的增益

# 代號 → (影片檔名（不含 .mp4）, 音樂, 從第幾秒開始, 為什麼)
SCENES = {
    "P01": ("P01BreathingParticles", "Under_the_Glass", 0.0, "顯微鏡下看一顆粒子呼吸；長度剛好"),
    "P02": ("P02TwoRules", "Between_Two_Beats", 0.0, "兩個鄰居、穩定的脈動"),
    "P03": ("P03Quadrature", "Two_Cycles_Apart", 0.0, "相位錯開；86 BPM 最接近 84"),
    "P04": ("P04Washboard", "Punctum_Fixum", 5.0, "「定點」＝卡在凹槽；跳過開頭 3 秒的空檔"),
    "P05": ("P05PhaseDiagram_v2", "Measured_Shifts", 0.0, "量測、掃描"),
    "P06": ("P06Waves_v2", "Geometry_of_Chance", 0.0, "後半慢慢變亮"),
    "P07": ("P07Hydrodynamics", "The_Glass_Lens", 1.5, "粗粒化像換一個鏡頭；跳過開頭 1.5 秒靜音"),
    "P08": ("P08NoisyHydro", "Concrete_Labyrinth", 0.9, "安靜的開頭配問題，之後是紊流的迷宮"),
    "P09": ("P09SolidOrFluid", "The_Beige_Corridor", 0.0, "2026-12-19 加拍；用還沒用過的那首（待使用者確認）"),
}
ORDER = ["P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08"]   # PamDemo_v2 的八段（P09 不在連續播放版裡）
DEMO = "PamDemo_v2"


def dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True, check=True).stdout)


def load(path, start=0.0, length=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start)]
    if length:
        cmd += ["-t", str(length)]
    cmd += ["-i", str(path), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(float)


def find_cue(video, sfx):
    """原聲軌裡音效 sfx 第一次出現的時間（秒）：正規化互相關的最大值；找不到回傳 None。"""
    x, s = load(video), load(sfx)
    n = 1 << int(np.ceil(np.log2(len(x) + len(s))))
    c = np.fft.irfft(np.fft.rfft(x, n) * np.conj(np.fft.rfft(s, n)), n)[:len(x)]
    cs = np.concatenate([[0.0], np.cumsum(x * x), np.zeros(len(s))])      # 每個起點往後 len(s) 的能量（累加和）
    i0 = np.arange(len(x))
    e = np.sqrt(cs[np.minimum(i0 + len(s), len(x))] - cs[i0] + 1e-12)
    rho = c / (e * np.linalg.norm(s))
    i = int(np.argmax(rho))
    return (i / SR, float(rho[i])) if rho[i] > 0.4 else (None, float(rho[i]))


STUCK_LINE = "搓衣板出現真正的凹槽，珠子滾進去，就停了。"      # P04 珠子卡住時的那句配音


def knock_time(video):
    """敲門聲的時間：P04 那句「…就停了。」的配音念完的時刻（配音快取裡的 wav 和聲軌做互相關找起點）。"""
    sys.path.insert(0, str(HERE))
    from utils import pam_voice as PV
    wav = PV.synth(PV.speakable(STUCK_LINE))
    t0, rho = find_cue(video, wav)
    if t0 is None:
        return None, rho
    pad = getattr(PV, "PAD", 0.35)
    return t0 + PV.duration(wav) - pad, rho


def gain(track):
    return TARGET_DB - ANA[track]["mean_db"]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])


def mix_scene(code):
    name, track, off, _ = SCENES[code]
    vid = REN / f"{name}.mp4"
    D = dur(vid)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.mp4"
    music = SRC / f"{track}.mp3"
    assert ANA[track]["dur"] - off >= D, (code, track, ANA[track]["dur"], D)
    inputs = ["-i", str(vid), "-ss", str(off), "-t", f"{D:.3f}", "-i", str(music)]
    fl = [f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain(track):.2f}dB,"
          f"afade=t=in:st=0:d=1.5,afade=t=out:st={D - 3:.3f}:d=3[m]",
          f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={D:.3f},asplit=2[o1][o2]",
          "[m][o1]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=400[md]"]
    mixin = "[o2][md]"
    n = 2
    note = ""
    if code == "P04":
        t, rho = knock_time(vid)
        if t is not None:
            inputs += ["-i", str(KNOCK)]
            ms = int(round(t * 1000))
            fl.append(f"[2:a]aresample=48000,aformat=channel_layouts=stereo,volume={KNOCK_DB}dB,adelay={ms}|{ms},apad=whole_dur={D:.3f}[k]")
            mixin += "[k]"
            n = 3
            note = f"  敲門聲在 {t:.2f} 秒（互相關 {rho:.2f}）"
        else:
            note = f"  找不到那句配音（互相關 {rho:.2f}），不加敲門聲"
    fl.append(f"{mixin}amix=inputs={n}:duration=first,volume={n},alimiter=limit=0.85:level=false[a]")
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)])
    print(f"{code} {name}：{track}（從 {off:g} 秒）{D:.1f} 秒 → {out}{note}", flush=True)
    return out


def boundaries(video):
    """PamDemo 裡八幕的 [開始, 結束]。先用單幕影片的長度推算（幕間轉場平均分配剩下的時間），
    再對齊到附近的全暗段（blackdetect）的結尾；場景裡也有很多暗的畫面，所以不能只靠 blackdetect。"""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(video), "-vf", "blackdetect=d=0.25:pix_th=0.12", "-an",
                        "-f", "null", "-"], capture_output=True, text=True)
    bl = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]
    D = dur(video)
    ds = [dur(REN / f"{SCENES[c][0]}.mp4") for c in ORDER]
    gap = (D - sum(ds)) / 7
    assert 0.5 < gap < 2.0, gap
    starts = [0.0]
    for k in range(1, 8):
        guess = starts[-1] + ds[k - 1] + gap
        near = [b for a, b in bl if abs(b - guess) < 1.0]
        starts.append(min(near, key=lambda b: abs(b - guess)) if near else guess)
    segs = [(starts[k], starts[k] + ds[k]) for k in range(8)]
    assert segs[-1][1] <= D + 1.0, (segs[-1], D)
    return segs, bl


def mix_demo():
    vid = REN / f"{DEMO}.mp4"
    D = dur(vid)
    segs, bl = boundaries(vid)
    inputs = ["-i", str(vid)]
    fl = []
    labels = []
    for k, code in enumerate(ORDER):
        _, track, off, _ = SCENES[code]
        a, b = segs[k]
        a0 = max(0.0, a - (0.6 if k else 0))                     # 和前一段在轉場裡交叉
        L = (b + (0.6 if k < 7 else 0)) - a0
        inputs += ["-ss", str(off), "-t", f"{L:.3f}", "-i", str(SRC / f"{track}.mp3")]
        ms = int(round(a0 * 1000))
        fl.append(f"[{k + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain(track):.2f}dB,"
                  f"afade=t=in:st=0:d={1.5 if k == 0 else 1.2},afade=t=out:st={L - (3 if k == 7 else 1.2):.3f}:"
                  f"d={3 if k == 7 else 1.2},adelay={ms}|{ms},apad=whole_dur={D:.3f}[s{k}]")
        labels.append(f"[s{k}]")
    fl.append("".join(labels) + f"amix=inputs=8:duration=longest,volume=8,apad=whole_dur={D:.3f}[m]")
    fl.append(f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={D:.3f},asplit=2[o1][o2]")
    fl.append("[m][o1]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=400[md]")
    # 敲門聲：P04 那一段的開頭＋單幕裡找到的時間
    t, rho = knock_time(REN / f"{SCENES['P04'][0]}.mp4")
    mixin, n = "[o2][md]", 2
    if t is not None:
        inputs += ["-i", str(KNOCK)]
        ms = int(round((segs[3][0] + t) * 1000))
        fl.append(f"[9:a]aresample=48000,aformat=channel_layouts=stereo,volume={KNOCK_DB}dB,adelay={ms}|{ms},apad=whole_dur={D:.3f}[k]")
        mixin, n = mixin + "[k]", 3
    fl.append(f"{mixin}amix=inputs={n}:duration=first,volume={n},alimiter=limit=0.85:level=false[a]")
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{DEMO}.mp4"
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)])
    print(f"Demo {DEMO}：{D:.1f} 秒，八段 " + "、".join(f"{a:.1f}–{b:.1f}" for a, b in segs) + f" → {out}", flush=True)
    return out


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if "--list" in argv:
        for c in ORDER:
            n, t, o, why = SCENES[c]
            print(f"{c} {n:24s} {t:20s} 從 {o:g} 秒  {why}")
        return
    keys = [a.upper() for a in argv if not a.startswith("-")] or list(SCENES) + ["DEMO"]
    for k in keys:
        mix_demo() if k == "DEMO" else mix_scene(k)


if __name__ == "__main__":
    main(sys.argv[1:])
