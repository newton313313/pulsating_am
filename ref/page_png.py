"""
page_png.py —— 把論文某一頁（或某一塊）截成 PNG，給「md 裡的式子或圖看不清楚」時用。

在 ref\ 資料夾執行：
    python page_png.py 2              第 2 頁整頁 → png\p2.png（150 dpi）
    python page_png.py 2 0.1 0.4      第 2 頁縱向 10%–40% → png\p2_10-40.png（200 dpi）
    python page_png.py 2 0.1 0.4 L    只要左欄（R＝右欄）→ png\p2_10-40L.png
頁碼 = 論文頁 238302-N = PDF 第 N 頁。輸出僅供個人研讀，不可散布。
"""
import sys
from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent


def main(argv):
    n = int(argv[0])
    page = pymupdf.open(HERE / "PhysRevLett.131.238302.pdf")[n - 1]
    (HERE / "png").mkdir(exist_ok=True)
    if len(argv) >= 3:
        r = page.rect
        y0, y1 = float(argv[1]), float(argv[2])
        x0, x1 = (r.x0, r.x1)
        side = argv[3].upper() if len(argv) >= 4 else ""
        if side == "L":
            x1 = r.x0 + r.width / 2
        elif side == "R":
            x0 = r.x0 + r.width / 2
        clip = pymupdf.Rect(x0, r.y0 + y0 * r.height, x1, r.y0 + y1 * r.height)
        out = HERE / "png" / f"p{n}_{int(y0 * 100)}-{int(y1 * 100)}{side}.png"
        page.get_pixmap(dpi=200, clip=clip).save(out)
    else:
        out = HERE / "png" / f"p{n}.png"
        page.get_pixmap(dpi=150).save(out)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
