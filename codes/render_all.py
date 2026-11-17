"""
render_all.py —— 把場景輸出成影片（存到 codes\\renders\\）。在 codes\\ 裡執行；一次只跑一個 manimgl。

    python render_all.py            全部單幕（720p）
    python render_all.py K03 K05    只輸出指定的幕
    python render_all.py --demo     另外輸出連續播放 PamDemo；只要連續播放再加 --demos-only
    python render_all.py -l         480p 預覽；--hd、--uhd 只在需要時用
    python render_all.py --force    影片已存在也重做（預設跳過：已完成的影片不覆寫）
"""
import subprocess
import sys
import time
from pathlib import Path

from scene_list import SCENES

HERE = Path(__file__).resolve().parent
OUT = HERE / "renders"


def main(argv):
    quality, force = "-m", "--force" in argv
    for q in ("-l", "-m", "--hd", "--uhd"):
        if q in argv:
            quality = q
    keys = [a.upper() for a in argv if not a.startswith("-")]
    jobs = [] if "--demos-only" in argv else [(f, s) for k, f, s in SCENES if not keys or k in keys]
    if "--demo" in argv or "--demos-only" in argv:
        jobs.append(("main.py", "PamDemo"))
    failed = []
    for file, scene in jobs:
        out = OUT / f"{scene}.mp4"
        if out.exists() and not force:
            print(f"略過（已存在）：{scene}")
            continue
        print(f"\n=== {scene} ({quality}) ===", flush=True)
        t0 = time.time()
        r = subprocess.run(["manimgl", file, scene, "-w", quality], cwd=HERE)
        if r.returncode != 0 or not out.exists():
            failed.append(scene)
        else:
            print(f"完成：{out}（{time.time() - t0:.0f} 秒）")
    print("全部完成。" if not failed else f"失敗：{failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
