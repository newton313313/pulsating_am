"""
convert_to_md.py —— 把 Zhang & Fodor〈Pulsating Active Matter〉（PRL 131, 238302 (2023)，7 頁，雙欄）轉成 md 並產生索引。

在 ref\ 資料夾執行：python -X utf8 convert_to_md.py
輸出（僅供個人研讀，不可散布；不進 git）：
    md\paper.md        全文：每頁開頭「〔p. N〕」（N = 論文頁 238302-N ＝ PDF 頁）；雙欄依「左欄、右欄」排；圖說另起一段
    md\00_INDEX.md     索引：段落標題（PRL 的「Introduction.—」式小標）、式號 (1)…、圖 FIG. n、參考文獻區 → paper.md 的行號
數學的上下標會攤平、分式會拆成幾行；要精確的式子或圖，用 page_png.py 截圖。
"""
import re
import sys
from pathlib import Path

import pymupdf as fitz  # PyMuPDF

HERE = Path(__file__).resolve().parent
PDF = HERE / "PhysRevLett.131.238302.pdf"
OUT = HERE / "md"
LIG = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl"}
# APS 的數學符號字型沒有正確的 Unicode 對照：依字型名還原（字型名由本檔作者逐一看過內容後決定）
FONT_MAP = {
    "AdvP4C4E74": {"f": "{", "g": "}", "h": "⟨", "i": "⟩", "j": "|", "p": "√", "¼": "=", "½": "[", "þ": "+", "ð": "(", "Þ": ")"},
    "AdvP4C4E46": {"P": "∑", "X": "∑", "p": "√", "ﬃ": ""},
}


def span_text(s):
    m = FONT_MAP.get(s["font"])
    return "".join((m.get(c["c"], c["c"]) if m else c["c"]) for c in s["chars"])


def raw_blocks(page):
    """(x0, y0, x1, y1, 文字) 的文字區塊；字元先依字型還原。"""
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        if b.get("type") != 0:
            continue
        text = "\n".join("".join(span_text(s) for s in l["spans"]) for l in b["lines"])
        out.append((*b["bbox"], text))
    return out


def page_blocks(page, first=False):
    """文字區塊依欄排序：跨欄（寬 > 60% 頁寬）的照 y；其餘先左欄後右欄。去掉頁首頁尾（期刊名、頁碼）。
    第 1 頁：標題、作者、摘要（y < 45% 頁高的跨欄區塊）放最前面。"""
    W, H = page.rect.width, page.rect.height
    blocks = []
    for b in raw_blocks(page):
        x0, y0, x1, y1, text = b
        t = text.strip()
        if not t:
            continue
        if re.match(r"^0031-9007|^238302-\d|^© 20\d\d American", t):
            continue
        if y1 < 0.06 * H or y0 > 0.94 * H:                      # 頁首（PHYSICAL REVIEW LETTERS…）與頁尾（238302-N、© APS）
            continue
        wide = (x1 - x0) > 0.6 * W
        col = 0 if wide else (1 if (x0 + x1) / 2 < W / 2 else 2)
        blocks.append((col, y0, x0, t))
    wide = sorted([b for b in blocks if b[0] == 0], key=lambda b: b[1])
    left = sorted([b for b in blocks if b[0] == 1], key=lambda b: b[1])
    right = sorted([b for b in blocks if b[0] == 2], key=lambda b: b[1])
    first_col_y = min([b[1] for b in left + right], default=1e9)
    cut = 0.45 * H if first else first_col_y
    top = [b for b in wide if b[1] < cut]                        # 標題、作者、摘要（第 1 頁）
    rest = [b for b in wide if b[1] >= cut]                      # 跨欄的圖說
    return [b[3] for b in top + left + right + rest]


def clean(t):
    for a, b in LIG.items():
        t = t.replace(a, b)
    t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)                     # 行尾斷字
    return t


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    doc = fitz.open(PDF)
    OUT.mkdir(exist_ok=True)
    lines = ["# Zhang & Fodor, Pulsating Active Matter, PRL 131, 238302 (2023)", "",
             "（由 ref\\convert_to_md.py 產生；僅供個人研讀，不可散布。頁碼 N = 論文頁 238302-N = PDF 第 N 頁。）", ""]
    for i, page in enumerate(doc, 1):
        lines += ["", f"〔p. {i}〕", ""]
        for t in page_blocks(page, first=(i == 1)):
            t = clean(t)
            if re.match(r"^FIG\. \d+\.", t):
                lines.append("")
            lines += t.split("\n")
            lines.append("")
    (OUT / "paper.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    idx = ["# 索引（paper.md 的行號；行號從 1 起算）", "", "| 項目 | 頁 | 行 |", "|---|---|---|"]
    page = 0
    seen_eq = set()
    for n, t in enumerate(lines, 1):
        m = re.match(r"〔p\. (\d+)〕", t)
        if m:
            page = int(m.group(1))
            continue
        h = re.match(r"^([A-Z][A-Za-z ,\-’'()]{2,60})\.—", t)
        if h:
            idx.append(f"| 段落：{h.group(1)} | {page} | {n} |")
        f = re.match(r"^(FIG\. \d+)\.", t)
        if f:
            idx.append(f"| {f.group(1)} 圖說 | {page} | {n} |")
        for e in re.findall(r"^\s*\((\d{1,2})\)[;,.]?\s*$", t):
            if e not in seen_eq:
                seen_eq.add(e)
                idx.append(f"| 式 ({e}) | {page} | {n} |")
        if t.strip().startswith("[1]") or re.match(r"^\[1\] ", t.strip()):
            idx.append(f"| 參考文獻 | {page} | {n} |")
    (OUT / "00_INDEX.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
    print(f"paper.md：{len(lines)} 行；00_INDEX.md：{len(idx) - 4} 項（式號 {len(seen_eq)} 個）")


if __name__ == "__main__":
    main()
