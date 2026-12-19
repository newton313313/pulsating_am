# ref\ —— 論文與轉檔

（本文的相對路徑都以 `C:\mypython\manim\projects\pulsating_am\ref\` 為基準。）

論文：Yiwei Zhang & Étienne Fodor, *Pulsating Active Matter*, Phys. Rev. Lett. **131**, 238302 (2023)，DOI 10.1103/PhysRevLett.131.238302；7 頁（正文 5 頁＋參考文獻）。
PDF `PhysRevLett.131.238302.pdf`（2026-11-17 從使用者的 Downloads 複製）。© APS：**PDF、`md\`、`png\` 只供個人研讀，不進 git、不散布**。

| 檔案 | 內容 |
|---|---|
| `md\00_INDEX.md` | 段落（Introduction、Model、Patterns and phases、Current statistics、Hydrodynamics、Discussion）、式 (1)–(7)、Fig. 1–4、參考文獻 → `paper.md` 的頁與行 |
| `md\00_EQUATIONS.md` | **先讀這份**：式 (1)–(7) 看截圖校對過的 LaTeX、參數的意義、四張圖在講什麼 |
| `md\paper.md` | 全文（雙欄已依欄排序；每頁開頭〔p. N〕；數學攤平） |
| `convert_to_md.py` | 重新產生 `paper.md`、`00_INDEX.md`：`python -X utf8 convert_to_md.py`（APS 的數學字型依字型名還原括號、等號、加號、Σ、√） |
| `page_png.py` | 截圖：`python page_png.py 2`（整頁）、`python page_png.py 2 0.5 0.75 L`（左欄 50%–75%） |

頁碼 N = 論文頁 238302-N = PDF 第 N 頁。補充材料（Supplemental Material）不在本機。

**相關論文（2026-12-19）**：16 篇 arXiv PDF 在 `related\`（不進 git），清單與「和我們的關係」寫在 `相關論文.md`。主論文的 arXiv 版也在裡面（`related\2208.06831_…pdf`）。
