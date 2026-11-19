"""
pam_subs.py —— 從場景做字幕檔（.srt）：空跑場景記下每句 PV.say 的時間，數學式 $...$ 轉成 Unicode 文字

    from utils import pam_subs as SB
    data = SB.dry_run(MyScene)            # 不畫圖、不寫檔、不解碼影片；時間照真的 render 一格一格走（和成品影片一致）
    text = SB.srt(data["lines"])          # → SRT 文字（UTF-8 存檔即可上傳 YouTube）
    SB.voice_offsets("成品.mp4", data["lines"])   # 每句配音在成品聲音裡的實際位置 − 字幕開始時間（秒）

注意：manimlib 一 import 就讀命令列（品質、fps）。空跑要和成品同一個設定，所以在 import manimlib 之前
把 sys.argv 設成成品用的旗標（例如 [程式名, "-m"]）；場景之間最好各開一個 python（見 codes\\subtitles.py）。
數學式轉不了（剩反斜線指令）就報錯；沒有 Unicode 下標的字母寫成 μ_θ、ε_(b,1)。

    python -X utf8 -m utils.pam_subs       自我測試（在 codes\\ 執行）
"""
import re
import subprocess
from pathlib import Path

from utils import pam_voice as PV

PAD = 0.35          # 念完後字幕多留的秒數（和 PV.PAD 一樣）
GAP = 0.05          # 和下一句之間至少空的秒數


# ---------------------------------------------------------------- 空跑場景，記下每句的時間

def dry_run(scene_cls, **scene_kw):
    """空跑 scene_cls：時間和真的 render 一樣（每次 play／wait 都是 1/fps 一格往前，最後一格會超過一點），
    但 skip_animations=True（不畫、不放聲音），影片物件不解碼。回傳 dict(total=場景長, fps, lines=PV.LOG)；
    lines 每項是 dict(t=開始秒, d=配音長, parts=字幕原文, wav=配音快取檔名)。"""
    import numpy as np
    import manimlib.scene.scene as S
    from manimlib.mobject.types import video_mobject as VM

    def progression(self, run_time, n_iterations=None, desc="", override_skip_animations=False):
        return np.arange(0, run_time, 1 / self.camera.fps) + 1 / self.camera.fps
    old = S.Scene.get_time_progression, VM.VideoFrames.load
    S.Scene.get_time_progression = progression
    VM.VideoFrames.load = lambda self, index: None
    PV.LOG = []
    try:
        kw = dict(skip_animations=True, file_writer_config=dict(write_to_movie=False, save_last_frame=False))
        kw.update(scene_kw)
        scene = scene_cls(**kw)
        scene.run()
        return dict(total=scene.get_time(), fps=scene.camera.fps, lines=PV.LOG)
    finally:
        PV.LOG = None
        S.Scene.get_time_progression, VM.VideoFrames.load = old


# ---------------------------------------------------------------- 數學式 → Unicode

GREEK = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "Delta": "Δ", "epsilon": "ϵ", "varepsilon": "ε",
         "eta": "η", "theta": "θ", "kappa": "κ", "lambda": "λ", "Lambda": "Λ", "mu": "μ", "nu": "ν", "xi": "ξ",
         "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "phi": "ϕ", "varphi": "φ", "Phi": "Φ", "psi": "ψ",
         "omega": "ω", "Omega": "Ω", "chi": "χ", "zeta": "ζ", "Gamma": "Γ", "Sigma": "Σ", "Psi": "Ψ"}
SYM = {"le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "ne": "≠", "neq": "≠", "approx": "≈", "sim": "∼", "to": "→",
       "rightarrow": "→", "leftrightarrow": "↔", "infty": "∞", "cdot": "·", "times": "×", "pm": "±", "partial": "∂",
       "nabla": "∇", "langle": "⟨", "rangle": "⟩", "sum": "Σ", "int": "∫", "circ": "°", "propto": "∝", "ll": "≪",
       "gg": "≫", "sin": " sin ", "cos": " cos ", "tan": " tan ", "exp": " exp ", "ln": " ln ", "log": " log ",
       "max": " max ", "min": " min ", "in": "∈", "mid": "|", "dots": "…", "ldots": "…", "cdots": "⋯", "%": "%",
       "quad": " ", "qquad": "  ", ",": " ", "{": "{", "}": "}", "|": "‖", "lfloor": "⌊", "rfloor": "⌋",
       "Re": "Re ", "Im": "Im "}
SUP = dict(zip("0123456789+-−=()niTk*°′", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿⁱᵀᵏ*°′"))
SUB = dict(zip("0123456789+-−=()aeijknmrstx", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎ₐₑᵢⱼₖₙₘᵣₛₜₓ"))   # 沒有下標 θ、b：寫成 μ_θ、ε_(b,1)
ACCENT = {"dot": "̇", "ddot": "̈", "bar": "̄", "overline": "̄", "hat": "̂",
          "tilde": "̃", "vec": "⃗"}


def _group(s, i):
    """s[i:] 開頭的一個參數（{...} 或一個字元／一個指令）→ (內容, 下一個位置)。"""
    while i < len(s) and s[i] == " ":
        i += 1
    if i >= len(s):
        return "", i
    if s[i] == "{":
        depth, j = 0, i
        while j < len(s):
            depth += {"{": 1, "}": -1}.get(s[j], 0)
            if depth == 0:
                return s[i + 1:j], j + 1
            j += 1
        raise ValueError(f"大括號不成對：{s}")
    if s[i] == "\\":
        m = re.match(r"\\([A-Za-z]+|.)", s[i:])
        return m.group(0), i + len(m.group(0))
    return s[i], i + 1


def _script(text, table, mark):
    if all(c in table for c in text):
        return "".join(table[c] for c in text)
    return f"{mark}({text})" if len(text) > 1 else f"{mark}{text}"


def tex2text(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == " ":                                                 # TeX 的數學模式不理會空白（\, 才是空白）
            i += 1
        elif c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:])
            name = m.group(1)
            i += len(m.group(0))
            if name in ("frac", "dfrac", "tfrac"):
                a, i = _group(s, i)
                b, i = _group(s, i)
                a, b = tex2text(a), tex2text(b)
                wrap = lambda x: x if len(x) == 1 or re.fullmatch(r"[\w.]+", x) else f"({x})"
                out.append(f"{wrap(a)}/{wrap(b)}")
            elif name == "sqrt":
                a, i = _group(s, i)
                a = tex2text(a)
                out.append(f"√{a}" if len(a) == 1 else f"√({a})")
            elif name in ACCENT:
                a, i = _group(s, i)
                out.append(tex2text(a) + ACCENT[name])
            elif name in ("mathrm", "text", "mathbf", "mathit", "operatorname", "mathcal", "boldsymbol"):
                a, i = _group(s, i)
                out.append(tex2text(a))
            elif name in ("left", "right", "big", "Big", "bigl", "bigr", "Bigl", "Bigr", "displaystyle", "!", ";", ":"):
                pass
            elif name in GREEK:
                out.append(GREEK[name])
            elif name in SYM:
                out.append(SYM[name])
            else:
                raise ValueError(f"不會轉的指令 \\{name}：{s}")
        elif c in "^_":
            a, i = _group(s, i + 1)
            a = tex2text(a)
            out.append(_script(a, SUP if c == "^" else SUB, c))
        elif c in "{}":
            i += 1
        elif c == "~":
            out.append(" ")
            i += 1
        elif c == "-":
            out.append("−")
            i += 1
        else:
            out.append(c)
            i += 1
    t = "".join(out)
    t = re.sub(r"\s*([=<>≤≥≈≠→↔∝±+−×])\s*", r" \1 ", t)          # 運算符號兩邊留空白
    t = re.sub(r" {2,}", " ", t).strip()
    t = re.sub(r"(^|\(|[=<>≤≥≈≠→] )([−+]) ", r"\1\2", t)            # 開頭或接在等號後的正負號：不留空白
    return re.sub(r" {2,}", " ", t).strip()


def caption_text(parts):
    out = []
    for p in parts:
        if p.startswith("$"):
            t = tex2text(p.strip("$"))
            if "\\" in t:
                raise ValueError(f"轉不完：{p} → {t}")
            out.append(f" {t} ")
        else:
            out.append(p)
    t = "".join(out)
    t = re.sub(r" *([，。、；：！？（）「」『』—…]) *", r"\1", t)        # 中文標點兩邊不留空白
    t = re.sub(r" +([,.)])", r"\1", t)
    t = re.sub(r"\( +", "(", t)
    return re.sub(r" {2,}", " ", t).strip()


# ---------------------------------------------------------------- 寫 .srt

def stamp(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def wrap(text, width=42):
    """英文等有空白的字幕：超過 width 個字就在空白處折成兩行，兩行長度盡量平均（字幕最多兩行；很長的句子每行會超過 width）。"""
    if len(text) <= width:
        return text
    n = 2
    words, rows, cur = text.split(" "), [], ""
    for w in words:
        target = (len(text) - sum(len(r) + 1 for r in rows)) / (n - len(rows))
        if cur and len(rows) < n - 1 and len(cur) + 1 + len(w) / 2 > target and w[0] not in "—–=<>":   # 破折號、等號不放行首
            rows.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    return "\n".join(rows + [cur])


def srt(lines, pad=PAD, gap=GAP, texts=None):
    """PV.LOG 的每句 → SRT 文字。每段從開始念到念完後 pad 秒，不超過下一句開始前 gap 秒。
    texts：換成別的語言的字幕（和 lines 一樣長，已折好行）；不給就用畫面上的中文字幕。"""
    if texts is not None and len(texts) != len(lines):
        raise ValueError(f"texts 有 {len(texts)} 句，lines 有 {len(lines)} 句")
    rows = []
    for k, ln in enumerate(lines):
        t0 = ln["t"]
        t1 = t0 + ln["d"] + pad
        if k + 1 < len(lines):
            t1 = min(t1, lines[k + 1]["t"] - gap)
        text = caption_text(ln["parts"]) if texts is None else texts[k]
        rows.append(f"{k + 1}\n{stamp(t0)} --> {stamp(t1)}\n{text}\n")
    return "\n".join(rows)


# ---------------------------------------------------------------- 檢查：配音在成品裡的位置

def _pcm(path, sr):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def voice_offsets(video, lines, voice_dir=None, sr=8000, step=1):
    """每句配音（前 1.5 秒）在成品聲音裡、字幕開始前後 1–2 秒內做互相關 → [實際位置 − 字幕開始]（秒）。
    合成時語音頭會留 10 毫秒，所以正常是 0.01 左右。"""
    import numpy as np
    voice_dir = Path(voice_dir) if voice_dir else PV.CACHE
    mix = _pcm(video, sr)
    out = []
    for ln in lines[::step]:
        v = _pcm(voice_dir / ln["wav"], sr)[: int(1.5 * sr)]
        a = max(int((ln["t"] - 1.0) * sr), 0)
        c = np.correlate(mix[a: a + len(v) + 2 * sr], v, "valid")
        out.append((a + int(np.argmax(c))) / sr - ln["t"])
    return out


def check():
    cases = {r"\dot\theta=\omega-K\cos\theta": "θ̇ = ω − K cos θ", r"\theta^*=-33.6^\circ": "θ* = −33.6°",
             r"\varphi=\rho_0\pi\sigma_0^2": "φ = ρ₀πσ₀²", r"\langle r\rangle": "⟨r⟩", r"\mu_\theta=0.7": "μ_θ = 0.7",
             r"\bar\varepsilon\rho_0=6D_\theta": "ε̄ρ₀ = 6D_θ", r"\theta=\pi/2": "θ = π/2", r"+1": "+1",
             r"\frac{1}{2}": "1/2", r"9.6\%": "9.6%"}
    for tex, want in cases.items():
        assert tex2text(tex) == want, (tex, tex2text(tex), want)
    assert caption_text(["全部長到最大時，", r"$\varphi=0.891$", "。"]) == "全部長到最大時，φ = 0.891。"
    assert caption_text(["相位 ", r"$\theta$", " 脹縮"]) == "相位 θ 脹縮"
    assert stamp(3725.0456) == "01:02:05,046"
    lines = [dict(t=1.0, d=2.0, parts=["甲"]), dict(t=3.1, d=1.0, parts=["乙"])]
    assert "00:00:01,000 --> 00:00:03,050" in srt(lines) and "00:00:03,100 --> 00:00:04,450" in srt(lines)
    assert "\nA\n" in srt(lines, texts=["A", "B"])
    s = "Even fully synchronized, φ stays between 0.901 and 1.101 times its mean."
    w = wrap(s)
    assert w.replace("\n", " ") == s and len(w.split("\n")) == 2 and max(map(len, w.split("\n"))) <= 42, w
    assert wrap("What if K > ω?") == "What if K > ω?"
    print("pam_subs.check 通過")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    check()
