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
| 場景程式（使用者 2026-11-18：「Start writing scenes」） | **P01–P08 寫好**，兩個代理人平行；每幕最後一次 render_check 都 STATUS OK、總覽圖我看過；登記在 `scene_list.py`，`import main` 與 8 個 `check_math()` 通過。長度與偏離場景卡的地方見 plan.md §14 |
| 和論文不同的原因（使用者 2026-11-18：「先做一些小測試看為何和論文不同」） | `codes\sims\why_diff.py`，結果 plan.md §10.4、`codes\data\why\`：粗化太慢、邊界由自訂 $\sigma_0$／$\mu_\theta$ 決定、排斥回饋太強（$\mu_\theta=0.4$ 就和論文相近）三項證實；相位差 82° 不是強弱造成、缺陷不生滅（噪音 ×3 也一樣）未解決。P03、P05、P06 補了字幕（數字讀 `why.json`） |
| 720p 影片（2026-11-18） | **完成** `codes\renders\`：P01 1:49、P02 2:13、P03 2:12、P04 2:13、P05 3:12、P06 2:10、P07 2:35、P08 1:59、**PamDemo 18:30**（都有聲軌：配音＋音效；峰值 −1.4 dB）。背景音樂還沒混（等使用者的 M0–M4，plan.md §12） |
| 導讀補模擬圖（使用者 2026-11-18） | `notes\guide\pam_導讀.pdf` **28 頁**（原 19）：7 張自己的模擬圖（`notes\guide\simfigs\`，由 `make_simfigs.py` 從 `codes\data\` 畫，302 項核對、113 個 `\PS` 數字巨集寫進 `simfigs.tex`）放進 P01/P03、P04、P05（相圖＋遲滯、ε=10 路徑）、P06（四種波＋缺陷數）、P08（流體缺陷）；新附錄 D「為什麼和論文不同：小測試」＋參數表。P03 的「一定是四分之一拍」改成量到 0.229 圈（82°）並說明。粒子／流體結果標「Sage 未對照」。`make_figs.py` 仍檢查沒有手打小數。編譯：先 `python make_simfigs.py`、`python make_figs.py`，再 xelatex 兩次 |
| Gemini 音樂提示詞（使用者 2026-11-18） | `notes\music_prompts_gemini.md`：M0–M4 的完整提示詞（照實際影片長度的時間軸）、短循環版、修正句、挑選檢查表；放好 `codes\data\music\M0–M4.mp3` 後再寫 `codes\music.py` 混音 |
| 背景音樂（使用者 2026-11-18 給 11 個 mp3：「拿去用，自己決定怎用」） | **完成** `codes\renders\music\`：八幕＋`PamDemo_v2.mp4`（17:53）都配上音樂，**最終版看這個資料夾**（原本只有配音＋音效的影片保留）。`codes\music.py`：一幕一首（每首都比該幕長，不循環），P01 Under_the_Glass、P02 Between_Two_Beats、P03 Two_Cycles_Apart、P04 Punctum_Fixum、P05 Measured_Shifts、P06 Geometry_of_Chance、P07 The_Glass_Lens、P08 Concrete_Labyrinth；音樂平均約 −28 dBFS、配音與音效出現時 sidechain 壓低、頭尾淡入淡出；`knocking_an_iron_door1`（敲鐵門）放在 P04「…珠子滾進去，就停了。」念完的那一刻（配音互相關定位）。The_Beige_Corridor、Unending_Hallway 沒用到（備用）。原檔 `codes\data\music\src\`，分析 `codes\sims\music_analyze.py` → `codes\data\music\analysis.json`。ffmpeg 4.3 的坑：amix 沒有 normalize、依還在播的輸入數縮放（輸入都 apad 到全長）、alimiter 預設自動拉高（level=false） |
| 修改版 _v2（使用者 2026-11-18：「Fix both」） | **用 _v2**：`P05PhaseDiagram_v2.mp4` 2:34（合併重複字幕，原 3:12）、`P06Waves_v2.mp4` 2:11（同心圓改成第 31.8–36.0 圈兩次圓環爆發、半速）、`PamDemo_v2.mp4` **17:53**。舊版保留不刪 |
| combkit（使用者 2026-11-18：「code 收進 combkit，不必打包」） | **1.193.0**：`combkit\pulsating.py`、`pulsating_raster.py`、`pulsating_sound.py`、`pulsating_voice.py`、`draw\pulsating_draw.py`，由 `combkit\tools\sync_from_pulsating_am.py` 同步（數據位置讀環境變數 `PAM_DATA`）；範例 `ex174_pulsating.py`；README §4、§5、§9、API.md。沒打包、combkit 沒 commit（它的工作區還有別的對話未 commit 的改動） |
| 字幕檔（使用者 2026-11-19：「給出字幕檔讓我能上傳，combkit 也同步更新」） | **完成** 9 個 `.srt`（UTF-8，繁中）：`codes\renders\music\<影片名>.srt`（和影片同名，播放器自動載入），另一份進 git 在 `notes\subtitles\`（上傳步驟見那裡的 README）。共 191 句（八幕 20+26+22+22+23+23+30+25＝PamDemo_v2 的 191）。做法 `codes\subtitles.py`＋`codes\utils\pam_subs.py`：空跑場景（時間照真的 render 一格 1/30 秒走，不畫圖不寫檔不解碼影片），`PV.say` 的 `LOG` 記下每句開始時間與配音長度；空跑長度和影片的視訊長度相同（不同就報錯）；`--verify` 用配音互相關核對，九部全部誤差 ≤ 15 毫秒。數學式轉 Unicode（θ̇ = ω − K cos θ、ρ₀、μ_θ）。場景改了要重做：`python -X utf8 subtitles.py`（約 3 分鐘）。combkit **1.196.0** 收錄 `pulsating_subs`（`ex178`），沒打包、沒 commit |
| 英文字幕（使用者 2026-11-19：「做英文字幕檔」） | **完成** 9 個 `<影片名>.en.srt`（和中文版時間相同），在 `codesenders\music\` 與 `notes\subtitles\`。翻譯 `codes\subs_en.tsv`（191 句，附中文原文；中文改了沒跟著改就報錯）；`pam_subs.srt(lines, texts=…)`、`pam_subs.wrap`（超過 42 字折成兩行）；`python -X utf8 subtitles.py --en`。combkit **1.197.0**（同步；`pulsating_voice` 的 edge-tts 位置可用環境變數 `EDGE_TTS`），沒打包、沒 commit |
| 交給接手者的壓縮檔（使用者 2026-11-19：「把這計畫所有 ref、code、md 等全部打包 zip（影片不要），給我的 phd 繼續做」） | `接手指南_給接手者.md`（環境、重跑每一步、還沒解決的研究問題、授權）；`README.md` 改寫成現況；場景與 `main.py` 找 combkit 改用相對路徑（`projects\combkit`），`pam_voice` 的 edge-tts 可用環境變數 `EDGE_TTS`。壓縮檔 `D:\zip_manim\pulsating_am_handover_20261119.zip`：本專案（含 .git、`codes\data\`，不含任何 .mp4）＋ combkit 程式快照＋共用規則文件＋ ManimGL fafa083 原始碼 |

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
