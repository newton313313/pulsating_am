# pulsating_am 交接說明（2026-11-17 建立）

（本文的相對路徑都以 `C:\mypython\manim\projects\pulsating_am\` 為基準。這份交接說明是本專案現況的依據；每完成一件事就更新。）

## 1. 現況

使用者（2026-11-17）：「依照慣例做這 paper 的 manim 資料夾，先轉成 .md，我會到別的對話做。」

| 項目 | 狀態 |
|---|---|
| 資料夾、git（本機，`* -text`）、`.gitignore`（論文 PDF、`ref\md\`、`ref\png\` 不進 git） | 完成 |
| 論文 PDF `ref\PhysRevLett.131.238302.pdf`（7 頁） | 已複製 |
| 轉檔：`ref\md\paper.md`（全文，雙欄依欄排序）、`00_INDEX.md`（段落、式 (1)–(7)、Fig. 1–4 → 行號）、`00_EQUATIONS.md`（七條式子看截圖校對過的 LaTeX＋參數＋圖的內容） | 完成 |
| `codes\` 骨架：`custom_config.yml`（ASCII，輸出到 `codes\renders\`）、`main.py`（自動登記＋`PamDemo`）、`render_all.py`（預設 720p，不覆寫）、`scene_list.py`（空） | 完成；`import main` 正常 |
| 計畫檔 `notes\plan.md` | 2026-11-17 初稿（8 幕 P01–P08、四項檢討、場景卡初稿、§0 三個待決定、§10 階段 0）；**等使用者確認** |
| 音效（使用者 2026-11-17：要有音效、和動畫完美配合，先不 render） | `codes\utils\pam_sound.py` 完成（28 個音效、cue／beats／phase_hits／bed／cue_series，`--check` 通過、假場景測過時間對齊）；逐幕對照表在 plan.md §11；試聽 `codes\data\sfx\_preview.wav` |
| 背景音樂（使用者 2026-11-17：要背景音樂，給 Suno／Gemini 的提示詞） | `notes\music_prompts.md`：5 首（M0 片頭片尾、M1–M4 每兩幕一首），84 BPM；混音做法在 plan.md §12（render 後用 ffmpeg 混，`codes\music.py` 還沒寫，等使用者把音樂放進 `codes\data\music\`） |
| 配音（使用者 2026-11-17：每句用 edge-tts 配音） | `codes\utils\pam_voice.py` 完成（conda 環境 `tts`；預設 zh-TW-HsiaoChenNeural；數學自動轉念法；`PV.say` 等上一句念完才換字幕；`--check` 通過、假場景測過時間）；試聽 `codes\data\voice\_demo.wav`；做法在 plan.md §13 |
| 費曼式導讀（使用者 2026-11-17：同時做講義） | `notes\guide\pam_導讀.pdf` 19 頁（P01–P08 各一節＋回顧＋附錄 A 補充推導、B Sage 對照、C 符號表）；數字全由 `notes\guide\make_figs.py` 算（134 項核對）寫成 `figs.tex`；Sage 對照 `codes\sage_check\pam_guide_sage.py/.json` 通過。需要粒子模擬的部分只轉述論文，階段 0 後可補圖 |
| 階段 0 可行性試算（使用者 2026-11-17：開始階段 0） | **完成**，結果在 plan.md §10.1、截圖 `notes\stage0\`。`codes\utils\pam.py`：粒子模擬（numba，`check()` 對暴力法）、解析小例子、流體均勻態分類與二維擬譜解；`pam_raster.py` 畫粒子；`codes\sims\stage0_scan.py`／`stage0_waves.py`／`stage0_hydro.py`。參數已定（$\mu_\theta=0.7$、$D=0.05$、$\mu=0.1$…）；未解決：不動的螺旋（2026-11-18 已在正式數據得到）、流體的缺陷不停生滅、波態 $\langle\nu\rangle$ 偏低。pam.py 還沒和 Sage 對照（解析部分可對照，模擬部分 Sage 沒有對應函數） |
| P05 相圖掃描（使用者 2026-11-18：「跑 P05 相圖掃描」） | **完成**，結果在 plan.md §10.2。`codes\sims\p05_scan.py`（72 點、可續跑）、`p05_sheet.py`；圖 `notes\stage0\p05_map.png`、`p05_sheet.png`；數據 `codes\data\p05\`。分類 C／A／W／K（K = 低密度粗化中，不是波）；`pam.particle_defects` 數粒子畫面的缺陷（`check()` 有測） |
| 場景用的正式數據（使用者 2026-11-18：「先等所有必要的結果跑完，以後數據有用」） | **完成**，結果在 plan.md §10.3。`codes\sims\production.py`（11 個工作，輸出已存在就跳過）→ `codes\data\prod\`（443 MB）。**`codes\data\` 不進 git 但不可刪，打包時要帶。** 不動的螺旋已得到；缺陷不停生滅仍未重現 |
| 畫圖模組（2026-11-18） | `codes\utils\pam_draw.py`：調色盤（同導讀）、`PD.clip`（粒子 mp4，幀間內插、另開行程平行畫、快取 `codes\data\clips\`）、`PD.hydro_clip`、`PD.still`、色輪、會呼吸的粒子；場景用 ManimGL 的 `VideoMobject` 播。試跑場景 `scenes\t00_smoke.py`（不登記）。背景色改 #12151C |
| 場景程式（使用者 2026-11-18：「Start writing scenes」） | **P01–P08 寫好**，兩個代理人平行；每幕最後一次 render_check 都 STATUS OK、總覽圖我看過；登記在 `scene_list.py`，`import main` 與 8 個 `check_math()` 通過。長度與偏離場景卡的地方見 plan.md §14。**還沒輸出正式影片**（720p 要等使用者說） |

計畫初稿的新發現（已用常微分方程數值核對，Sage 未對照）：式 (7) 的均勻解 $R^2=\alpha/g_r$，$c=0$ 時 $\dot\psi=\omega(3/2-\bar\varepsilon\rho_0/4D_\theta)$，
所以 CW↔CCW 的線是 $\bar\varepsilon\rho_0=6D_\theta$；$c\ne0$ 時 $\psi$ 滿足搓衣板型方程，arrest 區由它決定（見 plan.md §3）。
從 Fig. 3(a) 的 $\varphi$ 振幅推測論文 $\lambda\approx0.05$。

## 2. 接手後的下一步

1. 讀 `ref\md\00_EQUATIONS.md`（約 2k token），需要原文再照 `00_INDEX.md` 的行號讀 `paper.md` 的那幾段；圖用 `python ref\page_png.py <頁>`。
2. 寫 `notes\plan.md`（大綱 → 生動度 → 例子 → 程式大綱 → 省 token → 定稿場景卡），格式照 `C:\mypython\manim\projects\etudiant\topics\kac_telegraph\notes\plan.md`；給使用者看。
   建議的幕（P01…）：會脹縮的粒子（式 (2)）→ 排斥與同步各自做什麼（(1)(3)）→ 兩者競爭與失穩 → 序參數 $r$ 與相圖（Fig. 2）→ 平面／螺旋／圓形波與缺陷（Fig. 1）→ $\varphi$ 與流 $\nu$ 的正交振盪（Fig. 3）→ 流體方程 (7) 與複 Ginzburg–Landau 的類比、破壞規範對稱的 $c$ 項 → 有序態 arrested／cycling CW／CCW（Fig. 4）。
3. 數學模組 `codes\utils\pam.py`：粒子模擬（(1)–(3)，Euler–Maruyama，週期邊界、鄰居表）、$\varphi$、$r$、$\nu$；流體方程 (7) 的二維擬譜解；線性穩定性。`check()` 用兩種算法核對；凡 Sage 有對應函數的要對照（`codes\sage_check\`，見 `C:\mypython\manim\CLAUDE.md`）。
   論文沒給全部參數值（補充材料不在本機）：模擬參數要自己定並在字幕與導讀寫明「本系列自訂」。
4. 場景代理人 → 看總覽圖 → 720p 輸出 → 費曼式導讀（若使用者要）→ 共用程式收進 combkit、升版、打包 → 文件、`C:\mypython\manim\install.log`、git commit。

## 3. 規則

- 繁體中文；文件的相對路徑寫明基準資料夾；每一步省 token。
- 只用 ManimGL 1.7.2（不升級、不用 `-s`）；不用 `Surface`／`Sphere`；Tex 不用 `\!`、`\;`、`\:`。影片預設 720p，已完成的影片不覆寫（新版另存 `_v2`）。
- `custom_config.yml` 的 output 保持 `"renders"`（combkit 的 render_check 假設影片在 `codes\renders\`）。
- 論文 © APS：PDF 與轉檔只在本機，字幕與講義用自己的話。不推上 GitHub。
- commit 結尾 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。
