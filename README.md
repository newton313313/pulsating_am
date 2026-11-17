# pulsating_am —— 脈動活性物質（Zhang & Fodor, PRL 2023）的 ManimGL 動畫專案

（本文的相對路徑都以 `C:\mypython\manim\projects\pulsating_am\` 為基準。）

論文：Yiwei Zhang & Étienne Fodor, *Pulsating Active Matter*, Phys. Rev. Lett. **131**, 238302 (2023)。
每顆粒子的大小隨自己的相位 $\theta_i$ 週期脹縮（$\sigma(\theta)=\sigma_0(1+\lambda\sin\theta)/(1+\lambda)$），彼此排斥、又和鄰居同步；
排斥和同步的競爭讓均勻態失穩，長出平面波、螺旋波、圓形波與缺陷紊流；粗粒化後得到類似複 Ginzburg–Landau 的流體方程。

**2026-11-17 只建了資料夾、轉好 md、寫好說明，還沒有計畫檔與場景。** 使用者會在別的對話接著做；接手先讀 `交接說明_HANDOFF.md`。

```text
pulsating_am\
├── README.md               本檔
├── 交接說明_HANDOFF.md     現況、下一步、規則
├── codes\                  manimgl 在這裡執行：custom_config.yml、main.py（PamDemo）、render_all.py、scene_list.py（空的）
│   ├── scenes\  utils\  sage_check\  renders\（影片，不進 git）
├── notes\                  計畫檔 plan.md、導讀（之後）
└── ref\                    論文 PDF、md、截圖（只有工具與 README 進 git）
```
