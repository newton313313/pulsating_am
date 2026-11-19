"""
pam_voice.py —— pulsating_am 的配音（edge-tts；在 codes\\ 底下 import：from utils import pam_voice as PV）

每一句字幕都配上語音：
    PV.say(self, "大家同時長到最大時 ", "$\\varphi=0.891$")        # 字幕出現的同時開始念；念完才往下（預設）
    PV.say(self, "兩顆粒子慢慢對齊", wait=False)                    # 不等：接著的動畫在念的時候播
    self.play(...)                                                   #   （這段動畫配著語音）
    PV.wait_voice(self)                                              # 等這句念完
    PV.say(self, "...", speak="念法和字幕不同時，用 speak 指定")

規則：下一句字幕出現前一定等上一句念完（不會兩句疊在一起）；數學 $...$ 自動轉成中文念法（READ 表），
轉不了（剩下反斜線指令）就報錯，請用 speak= 指定念法。

edge-tts 裝在獨立的 conda 環境 tts（C:\\Users\\User\\anaconda3\\envs\\tts；不裝進 base，免得動到 ManimGL 用的套件）。
合成要連網（微軟的語音服務）；合成好的語音快取在 codes\\data\\voice\\（不進 git），同一句同一個聲音只合成一次，render 時不需要網路。

    python -X utf8 utils\\pam_voice.py --demo     在 codes\\ 執行：試聽三種聲音＋計畫裡 16 句問題與收束 → data\\voice\\_demo.wav、_demo.txt
    python -X utf8 utils\\pam_voice.py --check    念法轉換與快取的自我測試

環境變數 PAM_VOICE=0 關掉配音（字幕照常，只是不念、不等）。
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from pydub import AudioSegment
from pydub.silence import detect_leading_silence

# edge-tts 執行檔：環境變數 EDGE_TTS 優先（換電腦時設成自己的 conda 環境 tts 裡的 edge-tts.exe）
EDGE_TTS = Path(os.environ.get("EDGE_TTS", r"C:\Users\User\anaconda3\envs\tts\Scripts\edge-tts.exe"))
CACHE = Path(__file__).resolve().parents[1] / "data" / "voice"
RATE = 44100

VOICE = "zh-TW-HsiaoChenNeural"     # 台灣女聲；另有 zh-TW-HsiaoYuNeural（女）、zh-TW-YunJheNeural（男）
SPEED = "-5%"                       # 講解用，稍慢
PEAK = -3.0                         # 語音峰值 dBFS（音效峰值 −11／−15，所以語音明顯在上面）
PAD = 0.35                          # 每句念完後的留白（秒）
LOG = None                          # 設成 list 時，say() 把每句的 (開始秒, 長度, 字幕) 記進去（subtitles.py 做字幕檔用）

# —— 數學的念法（本專案會出現的符號；希臘字母用英文名，台灣上課的習慣）——
READ = [
    (r"\bar\varepsilon", " epsilon bar "), (r"\varepsilon", " epsilon "), (r"\epsilon", " epsilon "),
    (r"\varphi", " phi "), (r"\theta", " theta "), (r"\omega", " omega "), (r"\Omega", " 大 omega "),
    (r"\lambda", " lambda "), (r"\sigma", " sigma "), (r"\rho", " rho "), (r"\psi", " psi "), (r"\Phi", " 大 phi "),
    (r"\nu", " nu "), (r"\mu", " mu "), (r"\pi", " pi "), (r"\eta", " eta "), (r"\xi", " xi "), (r"\Lambda", " 大 lambda "),
    (r"\Delta", " delta "), (r"\kappa", " kappa "), (r"\alpha", " alpha "), (r"\beta", " beta "),
    (r"\sin", " sine "), (r"\cos", " cosine "), (r"\nabla^2", " Laplacian "), (r"\partial", " partial "),
    (r"\approx", " 約等於 "), (r"\le", " 小於等於 "), (r"\ge", " 大於等於 "), (r"\ne", " 不等於 "),
    (r"\to", " 變成 "), (r"\infty", " 無限大 "), (r"\cdot", " 乘 "), (r"\times", " 乘 "),
    (r"\langle", " "), (r"\rangle", " 的平均 "), (r"\sum", " 求和 "), (r"\mathrm{i}", " i "),
    (r"\mathcal T", " T "), (r"\circ", " 度 "), (r"\%", " 趴 "),
    (r"\,", " "), (r"\left", ""), (r"\right", ""), (r"\big", ""), (r"\Big", ""),
]
SYMBOL = [("<", " 小於 "), (">", " 大於 "), ("=", " 等於 "), ("+", " 加 "), ("−", " 減 "), ("±", " 正負 "),
          ("^2", " 平方 "), ("^{-1}", " 的倒數 ")]


def enabled():
    return os.environ.get("PAM_VOICE", "1") != "0"


def _frac(s):
    pat = re.compile(r"\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}")
    while pat.search(s):
        s = pat.sub(lambda m: f" {m.group(2)} 分之 {m.group(1)} ", s)
    return s


def read_math(tex):
    """一段 LaTeX（不含 $）→ 中文念法。"""
    s = tex.replace(r"\dot\theta", r"\theta dot").replace(r"\dot{\theta}", r"\theta dot")
    s = re.sub(r"\|([^|]+)\|", r" \1 的絕對值 ", s)
    s = _frac(s)
    for k, v in sorted(READ, key=lambda kv: -len(kv[0])):    # 長的先換（\left 不會被 \le 吃掉）
        s = s.replace(k, v)
    s = re.sub(r"(?<=\d)-(?=\d)", " 到 ", s)            # 0.8-1.9 → 0.8 到 1.9
    s = s.replace("-", " 減 ")
    for k, v in SYMBOL:
        s = s.replace(k, v)
    s = re.sub(r"\^\{?(\w+)\}?", r" 的 \1 次方 ", s)
    s = re.sub(r"_\{([^{}]*)\}", r" \1 ", s).replace("_", " ")
    s = s.replace("{", " ").replace("}", " ").replace("/", " 除以 ")
    if "\\" in s:
        raise ValueError(f"念法轉不了：{tex!r} → {s!r}；請用 speak= 指定")
    s = re.sub(r"(?<=\d)(?=[A-Za-z])", " ", s)              # 6D → 6 D
    return re.sub(r"\s+", " ", s).strip()


def speakable(*parts):
    """字幕的各段（中文、"$數學$"）→ 一句要念的話。"""
    out = []
    for p in parts:
        for chunk in re.split(r"(\$[^$]*\$)", p):
            if chunk.startswith("$") and chunk.endswith("$") and len(chunk) >= 2:
                out.append(" " + read_math(chunk[1:-1]) + " ")
            else:
                out.append(chunk)
    return re.sub(r"\s+", " ", "".join(out)).strip()


def synth(text, voice=None, speed=None):
    """合成（有快取就直接用）→ 處理好的 wav 路徑。"""
    voice, speed = voice or VOICE, speed or SPEED
    CACHE.mkdir(parents=True, exist_ok=True)
    h = hashlib.md5(repr((voice, speed, PEAK, text)).encode("utf-8")).hexdigest()[:12]
    wav = CACHE / f"{h}.wav"
    if wav.exists():
        return wav
    mp3 = CACHE / f"{h}.mp3"
    cmd = [str(EDGE_TTS), "--voice", voice, f"--rate={speed}", "--text", text, "--write-media", str(mp3)]
    for attempt in range(4):                          # 服務偶爾回 NoAudioReceived：重試
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0 and mp3.exists() and mp3.stat().st_size > 0:
            break
        time.sleep(1.5 * (attempt + 1))
    if r.returncode != 0 or not mp3.exists():
        raise RuntimeError(f"edge-tts 失敗（要連網）：{r.stderr.strip()[-300:]}")
    a = AudioSegment.from_file(mp3).set_frame_rate(RATE).set_channels(2).set_sample_width(2)
    lead = detect_leading_silence(a, silence_threshold=a.max_dBFS - 40.0, chunk_size=5)
    tail = detect_leading_silence(a.reverse(), silence_threshold=a.max_dBFS - 40.0, chunk_size=5)
    a = a[max(lead - 10, 0):len(a) - max(tail - 60, 0)]
    a = a.apply_gain(PEAK - a.max_dBFS).fade_out(40)
    a.export(wav, format="wav")
    mp3.unlink()
    (CACHE / f"{h}.txt").write_text(f"{voice} {speed}\n{text}\n", encoding="utf-8")
    return wav


def duration(path):
    return AudioSegment.from_file(path).duration_seconds


# ---------------------------------------------------------------- 場景用

def _end(scene):
    return getattr(scene, "_pv_end", 0.0)


def wait_voice(scene, extra=0.0):
    """等到目前這句念完（加 PAD 留白）。"""
    if not enabled() or not hasattr(scene, "_pv_end"):     # 還沒念過任何一句：不用等
        return
    left = _end(scene) + PAD + extra - scene.get_time()
    if left > 1e-3:
        scene.wait(left)


def say(scene, *parts, speak=None, wait=True, run_time=0.6, voice=None, **kw):
    """字幕＋配音。先等上一句念完，再換字幕、同時開始念。wait=True 時念完才回來；回傳這句的長度（秒）。
    其他參數（color、t2c）照傳給 ChuScene.say。"""
    if not enabled():
        scene.say(*parts, run_time=run_time, **kw)
        return 0.0
    wait_voice(scene)
    wav = synth(speak if speak is not None else speakable(*parts), voice=voice)
    d = duration(wav)
    scene.add_sound(str(wav), time_offset=0.0)
    scene._pv_end = scene.get_time() + d
    if LOG is not None:
        LOG.append(dict(t=scene.get_time(), d=d, parts=[str(x) for x in parts], wav=wav.name))
    scene.say(*parts, run_time=run_time, **kw)
    if wait:
        wait_voice(scene)
    return d


def say_len(*parts, speak=None, voice=None):
    """不放進場景，只回傳念這句要幾秒（安排動畫長度用）。"""
    return duration(synth(speak if speak is not None else speakable(*parts), voice=voice))


# ---------------------------------------------------------------- 試聽與自我測試

DEMO_LINES = [
    # 計畫 §7 各幕的問題與收束（字幕原文）
    ("P01 問題", ("細胞幾乎不移動，組織卻能傳出收縮波——只靠「變大變小」就夠嗎？",)),
    ("P01 揭曉", ("大家同時長到最大時 ", r"$\varphi=\rho_0\pi\sigma_0^2=0.891$")),
    ("P01 收束", ("每顆粒子是一個小時鐘，指針決定它的大小。",)),
    ("P02 問題", ("兩個會脹縮的鄰居碰在一起，會發生什麼？",)),
    ("P02 收束", ("同步要大家一致，排斥不讓大家同時變大——這就是拔河。",)),
    ("P03 問題", ("如果大家同步，整盒粒子會一起脹一起縮——擠得住嗎？",)),
    ("P03 收束", ("波是一種集體的讓步：鄰居錯開一點，大家就都能繼續轉。",)),
    ("P04 問題", ("再擠一點，粒子會不會乾脆不轉了？",)),
    ("P04 式子", (r"$\dot\theta=\omega-K\cos\theta$", "，", r"$K\ge\omega$", " 時卡住")),
    ("P04 收束", ("卡住和轉動的邊界，幾乎只看密度，不太看同步。",)),
    ("P05 問題", ("怎麼用一個數字分辨「大家同步」和「到處是波」？",)),
    ("P05 收束", ("兩塊有序區，被波隔開。",)),
    ("P06 問題", ("沒有化學反應，波從哪裡來？",)),
    ("P06 收束", ("波是同步與排斥拔河的和局。",)),
    ("P07 問題", ("上萬顆粒子，能不能只用一個場來描述？",)),
    ("P07 式子", (r"$\bar\varepsilon\rho_0=6D_\theta$", " 時轉向反過來")),
    ("P07 收束", ("微觀的搓衣板，在流體裡又出現一次。",)),
    ("P08 問題", ("均勻態明明線性穩定，圖樣怎麼還會出現？",)),
    ("P08 收束", ("只要會脹縮、會同步、會互相推，就能有波。",)),
]
VOICES = ["zh-TW-HsiaoChenNeural", "zh-TW-HsiaoYuNeural", "zh-TW-YunJheNeural"]


def check():
    assert read_math(r"\varphi=0.891") == "phi 等於 0.891"
    assert read_math(r"\frac{1}{N}") == "N 分之 1"
    assert read_math(r"\dot\theta=\omega-K\cos\theta") == "theta dot 等於 omega 減 K cosine theta"
    assert read_math(r"\rho_0") == "rho 0"
    try:
        read_math(r"\mathbb{R}")
        raise AssertionError("應該報錯")
    except ValueError:
        pass
    for _, parts in DEMO_LINES:
        speakable(*parts)
    w = synth("測試一句。")
    a = AudioSegment.from_file(w)
    assert a.frame_rate == RATE and a.channels == 2 and abs(a.max_dBFS - PEAK) < 0.2
    print(f"pam_voice.check 通過（測試句 {a.duration_seconds:.2f} 秒）")


def demo():
    gap = AudioSegment.silent(600, frame_rate=RATE).set_channels(2)
    out = AudioSegment.silent(300, frame_rate=RATE).set_channels(2)
    lines = ["# _demo.wav 對照表（秒：內容 —— 念的文字）", "## 三種聲音念同一句"]
    sample = speakable(*DEMO_LINES[0][1])
    for v in VOICES:
        lines.append(f"{out.duration_seconds:7.2f}: {v}")
        out = out + AudioSegment.from_file(synth(sample, voice=v)) + gap
    lines.append(f"## 預設聲音 {VOICE}，計畫裡的問題與收束")
    total = 0.0
    for name, parts in DEMO_LINES:
        text = speakable(*parts)
        seg = AudioSegment.from_file(synth(text))
        total += seg.duration_seconds
        lines.append(f"{out.duration_seconds:7.2f}: {name}（{seg.duration_seconds:.2f} 秒）—— {text}")
        out = out + seg + gap
    lines.append(f"# 平均每句 {total / len(DEMO_LINES):.2f} 秒")
    out.export(CACHE / "_demo.wav", format="wav")
    (CACHE / "_demo.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"寫出 {CACHE / '_demo.wav'}（{out.duration_seconds:.1f} 秒）")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        check()
