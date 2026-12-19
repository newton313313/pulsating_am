"""
subtitles.py —— 做字幕檔（.srt，UTF-8），給上傳影片用（在 codes\\ 執行）

    python -X utf8 subtitles.py            八幕＋PamDemo_v2 → renders\\music\\<影片名>.srt（和影片同名，播放器會自動載入）
                                           並複製一份到 ..\\notes\\subtitles\\（進 git）
    python -X utf8 subtitles.py P04        只做一幕
    （每次同時做英文版 <影片名>.en.srt：英文翻譯在 subs_en.tsv，一句一列，附中文原文；
      中文字幕改了而翻譯沒跟著改，就報錯，要先改 subs_en.tsv）
    python -X utf8 subtitles.py --en       只重做英文版（改了 subs_en.tsv 之後；不必重新空跑）
    python -X utf8 subtitles.py --verify   拿每句的配音和成品影片的聲音做互相關，檢查字幕時間（印出最大誤差）
    python -X utf8 subtitles.py --check    數學式轉文字、時間格式的自我測試

通用的部分在 utils\\pam_subs.py（combkit.pulsating_subs）。
時間怎麼來：每句字幕都經過 PV.say（字幕出現的同時開始念）。這裡把場景「空跑」一次——
時間照真的 render 一樣一格一格（1/30 秒）往前走，所以和成品影片的時間完全一致；但不畫圖、不寫檔、不解碼影片，
PV.LOG 記下每句的開始時間、配音長度與字幕原文。空跑結果存在 data\\subs\\<影片名>.json。

字幕文字：中文照原文；數學式 $...$ 轉成 Unicode（φ = ρ₀πσ₀²、θ̇ = ω − K cos θ），轉不了（還剩反斜線）就報錯。
每段從開始念到念完後 0.35 秒（不超過下一句的開始）。
音樂版（renders\\music\\）只換了聲音、影片沒動，所以時間和原版相同。
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)

from utils import pam_subs as SB  # noqa: E402

# 每部影片 → main.py 裡的場景類別（_v2 是同一個類別、程式改過之後輸出的）
VIDEOS = {
    "P01": ("P01BreathingParticles", "P01BreathingParticles"),
    "P02": ("P02TwoRules", "P02TwoRules"),
    "P03": ("P03Quadrature", "P03Quadrature"),
    "P04": ("P04Washboard", "P04Washboard"),
    "P05": ("P05PhaseDiagram_v2", "P05PhaseDiagram"),
    "P06": ("P06Waves_v2", "P06Waves"),
    "P07": ("P07Hydrodynamics", "P07Hydrodynamics"),
    "P08": ("P08NoisyHydro", "P08NoisyHydro"),
    "P09": ("P09SolidOrFluid", "P09SolidOrFluid"),
    "Demo": ("PamDemo_v2", "PamDemo"),
}
SUBS = HERE / "data" / "subs"
EN = HERE / "subs_en.tsv"          # 英文翻譯：key、第幾句、中文字幕、英文字幕（tab 分隔）；PamDemo 用各幕的翻譯
OUT = HERE / "renders" / "music"
NOTES = HERE.parent / "notes" / "subtitles"


def timing(video, cls_name):
    """空跑一次（另開一個 python，免得場景彼此影響）→ data\\subs\\<video>.json。"""
    SUBS.mkdir(parents=True, exist_ok=True)
    out = SUBS / f"{video}.json"
    r = subprocess.run([sys.executable, "-X", "utf8", __file__, "--dry", cls_name, str(out)], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"{cls_name} 空跑失敗：\n{r.stderr[-2000:]}")
    return json.loads(out.read_text(encoding="utf-8"))


def make(key):
    video, cls_name = VIDEOS[key]
    data = timing(video, cls_name)
    vid = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
                                "-of", "csv=p=0", str(OUT / f"{video}.mp4")], capture_output=True, text=True).stdout)
    if abs(vid - data["total"]) > 0.05:                  # 空跑的長度要和影片一樣，否則場景程式和影片不是同一版
        raise RuntimeError(f"{video}：空跑 {data['total']:.2f} 秒，影片 {vid:.2f} 秒——場景程式改過了？")
    text = SB.srt(data["lines"])
    OUT.mkdir(parents=True, exist_ok=True)
    NOTES.mkdir(parents=True, exist_ok=True)
    (OUT / f"{video}.srt").write_text(text, encoding="utf-8")
    shutil.copy2(OUT / f"{video}.srt", NOTES / f"{video}.srt")
    print(f"{video:24s} {len(data['lines']):3d} 句  場景長 {data['total']:7.2f} 秒  → renders\\music\\{video}.srt", flush=True)
    make_en(key, data)
    return data


def english():
    """subs_en.tsv → {(key, 第幾句): (中文, 英文)}，另外 {中文: 英文} 給 PamDemo 用。"""
    rows = [r.split("\t") for r in EN.read_text(encoding="utf-8").splitlines()[1:] if r.strip()]
    by_key = {(k, int(i)): (zh, en) for k, i, zh, en in rows}
    by_zh = {}
    for zh, en in by_key.values():
        if by_zh.setdefault(zh, en) != en:
            raise RuntimeError(f"同一句中文有兩種翻譯：{zh}")
    return by_key, by_zh


def make_en(key, data):
    """英文版 renders\\music\\<影片名>.en.srt：時間和中文版相同，文字換成 subs_en.tsv 的翻譯（每行 42 字內折行）。"""
    video, _ = VIDEOS[key]
    by_key, by_zh = english()
    texts = []
    for i, ln in enumerate(data["lines"]):
        zh = SB.caption_text(ln["parts"])
        if key == "Demo":
            if zh not in by_zh:
                raise RuntimeError(f"{video} 第 {i} 句沒有英文翻譯：{zh}")
            en = by_zh[zh]
        else:
            got = by_key.get((key, i))
            if got is None or got[0] != zh:
                raise RuntimeError(f"{video} 第 {i} 句：subs_en.tsv 的中文 {got and got[0]!r} 和現在的字幕 {zh!r} 不同，請更新翻譯")
            en = got[1]
        texts.append(SB.wrap(en))
    if key != "Demo" and sum(1 for k, _ in by_key if k == key) != len(texts):
        raise RuntimeError(f"{video}：subs_en.tsv 的句數和場景不同")
    name = f"{video}.en.srt"
    OUT.mkdir(parents=True, exist_ok=True)
    NOTES.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(SB.srt(data["lines"], texts=texts), encoding="utf-8")
    shutil.copy2(OUT / name, NOTES / name)
    print(f"{'':24s} 英文版 → renders\\music\\{name}", flush=True)


# ---------------------------------------------------------------- 檢查：配音在成品影片裡的位置

def verify(key, step=1):
    video, _ = VIDEOS[key]
    data = json.loads((SUBS / f"{video}.json").read_text(encoding="utf-8"))
    offs = SB.voice_offsets(HERE / "renders" / f"{video}.mp4", data["lines"], step=step)   # 原版（只有配音與音效）
    worst = max(abs(x) for x in offs)
    print(f"{video:24s} 檢查 {len(offs):3d} 句，配音實際位置和字幕開始時間最多差 {worst * 1000:5.0f} 毫秒", flush=True)
    return worst


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["--check"]:
        SB.check()
    elif sys.argv[1:2] == ["--dry"]:
        cls_name, out = sys.argv[2], sys.argv[3]
        sys.argv = [sys.argv[0], "-m"]                     # manimlib 一 import 就讀命令列；照 720p（-m）的設定
        import main
        res = SB.dry_run(getattr(main, cls_name))
        Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    elif sys.argv[1:2] == ["--en"]:                      # 只重做英文版（用 data\\subs\\ 裡已有的空跑結果）
        for k in (sys.argv[2:] or list(VIDEOS)):
            make_en(k, json.loads((SUBS / f"{VIDEOS[k][0]}.json").read_text(encoding="utf-8")))
    elif sys.argv[1:2] == ["--verify"]:
        keys = sys.argv[2:] or list(VIDEOS)
        bad = [k for k in keys if verify(k, step=1 if k != "Demo" else 3) > 0.05]
        print("全部對得上" if not bad else f"對不上：{bad}")
    else:
        for k in (sys.argv[1:] or list(VIDEOS)):
            make(k)
