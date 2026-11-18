"""
p05_sheet.py —— 把 P05 掃描 72 點的最後一幀排成一張總覽（在 codes\\ 執行）

    python -X utf8 sims\\p05_sheet.py
輸出 notes\\stage0\\p05_sheet.png（行 = ε 由大到小，列 = ρ0 由小到大；每格標 ⟨r⟩、⟨ν⟩）。
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from utils import pam as P  # noqa: E402
from utils import pam_raster as PR  # noqa: E402
from sims.p05_scan import RHOS, EPSS, OUT, LOG  # noqa: E402

S = 200
PAD = 40


def main():
    rows = {}
    for ln in LOG.read_text(encoding="utf-8").splitlines():
        if ln.strip() and not ln.startswith("#"):
            a = ln.split()
            rows[(round(float(a[0]), 2), round(float(a[1]), 1))] = a
    W = PAD + len(RHOS) * S
    H = PAD + len(EPSS) * S
    img = Image.new("RGB", (W, H), (18, 21, 28))
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 14)
    for j, rho in enumerate(RHOS):
        dr.text((PAD + j * S + S // 2 - 14, 10), f"{rho:.1f}", fill=(230, 230, 230), font=font)
    for i, eps in enumerate(sorted(EPSS, reverse=True)):
        dr.text((6, PAD + i * S + S // 2 - 8), f"{eps}", fill=(230, 230, 230), font=font)
        for j, rho in enumerate(RHOS):
            f = OUT / f"rho{rho:.2f}_eps{eps:g}.npz"
            if not f.exists():
                continue
            d = np.load(f)
            p = P.params(rho, float(eps))
            th = d["theta"][-1]
            im = PR.particles(d["x"][-1], d["y"][-1], th, float(d["L"]), P.sigma(th, p), size=S - 6, ss=1)
            tile = Image.fromarray(np.asarray(im)[..., :3]) if np.asarray(im).ndim == 3 else Image.fromarray(im)
            img.paste(tile, (PAD + j * S + 3, PAD + i * S + 3))
            a = rows.get((round(rho, 2), round(float(eps), 1)))
            if a:
                dr.rectangle([PAD + j * S + 3, PAD + i * S + 3, PAD + j * S + 120, PAD + i * S + 22], fill=(0, 0, 0))
                dr.text((PAD + j * S + 6, PAD + i * S + 4), f"{a[8]} r{float(a[2]):.2f} ν{float(a[4]):.2f}",
                        fill=(255, 255, 255), font=font)
    path = HERE.parent / "notes" / "stage0" / "p05_sheet.png"
    img.save(path)
    print(path)


if __name__ == "__main__":
    main()
