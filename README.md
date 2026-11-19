# pulsating_am —— 脈動活性物質（Zhang & Fodor, PRL 2023）的 ManimGL 動畫專案

（本文的相對路徑都以 `pulsating_am\` 為基準；在開發機上是 `C:\mypython\manim\projects\pulsating_am\`。）

論文：Yiwei Zhang & Étienne Fodor, *Pulsating Active Matter*, Phys. Rev. Lett. **131**, 238302 (2023)。
每顆粒子的大小隨自己的相位 $\theta_i$ 週期脹縮（$\sigma(\theta)=\sigma_0(1+\lambda\sin\theta)/(1+\lambda)$），彼此排斥、又和鄰居同步；
排斥和同步的競爭讓均勻態失穩，長出平面波、螺旋波、圓形波與缺陷紊流；粗粒化後得到類似複 Ginzburg–Landau 的流體方程。

**現況（2026-11-19）：** 八幕 P01–P08 與連續播放版 PamDemo_v2（17:53）都做完了：720p、繁中字幕、edge-tts 配音、音效、背景音樂，
另有繁中與英文 `.srt` 字幕檔、28 頁費曼式導讀。現況與每一步的細節看 `交接說明_HANDOFF.md`；**接手的人先讀 `接手指南_給接手者.md`**。

```text
pulsating_am\
├── README.md                本檔
├── 接手指南_給接手者.md      環境、怎麼重跑每一步、還沒解決的研究問題
├── 交接說明_HANDOFF.md      現況（每完成一件事就更新）、規則
├── ref\                     論文 PDF、全文 md（ref\md\00_EQUATIONS.md 先讀）、截圖工具
├── notes\
│   ├── plan.md              計畫、場景卡、模擬結果（§10）、和論文不同的原因（§10.4）
│   ├── guide\               費曼式導讀 pam_導讀.pdf（28 頁）與產生數字、圖的程式
│   ├── subtitles\           繁中與英文字幕檔（.srt、.en.srt）
│   ├── stage0\              模擬結果截圖
│   └── music_prompts*.md    背景音樂的提示詞
└── codes\                   manimgl 在這裡執行
    ├── main.py  scene_list.py  render_all.py  custom_config.yml
    ├── scenes\              P01–P08 場景
    ├── utils\               pam.py（模擬）、pam_draw / pam_raster（畫圖）、pam_sound（音效）、pam_voice（配音）、pam_subs（字幕檔）
    ├── sims\                跑模擬的腳本（階段 0、P05 掃描、正式數據、why_diff 小測試）
    ├── sage_check\          和 SageMath 對照的腳本與結果
    ├── music.py  subtitles.py  subs_en.tsv（英文翻譯）
    ├── data\                模擬數據、音效、配音、音樂（不進 git，但不可刪）
    └── renders\             影片（不進 git）
```
