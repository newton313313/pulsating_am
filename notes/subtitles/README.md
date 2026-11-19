# pulsating_am 的字幕檔（.srt）

（本文的相對路徑都以 `C:\mypython\manim\projects\pulsating_am\` 為基準。2026-11-19 做成。）

每部影片兩個字幕檔，格式是 SRT（UTF-8）：繁體中文 `<影片名>.srt`、英文 `<影片名>.en.srt`（2026-11-19 加），兩者時間完全相同：

| 字幕檔（另有同名 `.en.srt`） | 影片（最終版，有背景音樂） | 句數 |
|---|---|---|
| `P01BreathingParticles.srt` | `codes\renders\music\P01BreathingParticles.mp4` | 20 |
| `P02TwoRules.srt` | `codes\renders\music\P02TwoRules.mp4` | 26 |
| `P03Quadrature.srt` | `codes\renders\music\P03Quadrature.mp4` | 22 |
| `P04Washboard.srt` | `codes\renders\music\P04Washboard.mp4` | 22 |
| `P05PhaseDiagram_v2.srt` | `codes\renders\music\P05PhaseDiagram_v2.mp4` | 23 |
| `P06Waves_v2.srt` | `codes\renders\music\P06Waves_v2.mp4` | 23 |
| `P07Hydrodynamics.srt` | `codes\renders\music\P07Hydrodynamics.mp4` | 30 |
| `P08NoisyHydro.srt` | `codes\renders\music\P08NoisyHydro.mp4` | 25 |
| `PamDemo_v2.srt` | `codes\renders\music\PamDemo_v2.mp4`（全部連續播放，17:53） | 191 |

同一份也放在 `codes\renders\music\`，和影片放在一起；VLC、PotPlayer 等播放器會自動載入同名字幕。
沒有背景音樂的原版（`codes\renders\`）時間完全一樣，也能用。

## 上傳到 YouTube

YouTube Studio → 該影片 → 左側「字幕」→ 語言選「中文（台灣）」→「新增」→「上傳檔案」→ 選「含時間碼」→ 選 `.srt` 檔 → 發布。
英文：同一頁按「新增語言」→ English →「新增」→「上傳檔案」→「含時間碼」→ 選 `.en.srt` 檔 → 發布。

- 畫面上本來就有燒進去的字幕；上傳 `.srt` 是讓觀眾可以開關字幕、讓 YouTube 能搜尋與自動翻譯。
- 其他平台（Bilibili、Vimeo）也都收 SRT。

## 字幕的時間怎麼來

每一句字幕都是在場景程式裡由 `PV.say` 放上去的（字幕出現的同時開始念）。`codes\subtitles.py` 把場景「空跑」一次：
時間照真的 render 一樣一格 1/30 秒往前走，但不畫圖、不寫檔，記下每句的開始時間和配音長度。

- 每段從開始念到念完後 0.35 秒；不會蓋到下一句。
- 空跑的長度和影片的視訊長度一致。另外拿每句配音和成品的聲音做互相關核對，九部影片全部誤差 ≤ 15 毫秒。
- 數學式轉成文字，例如 `θ̇ = ω − K cos θ`、`ρ₀ = 1.4`。Unicode 沒有下標 θ，所以寫成 `μ_θ`、`D_θ`、`ε_(b,1)`。

## 英文字幕

翻譯在 `codes\subs_en.tsv`（tab 分隔：幕、第幾句、中文字幕、英文字幕；191 列，PamDemo_v2 用各幕的翻譯）。
英文比中文長，每句超過 42 字就在空白處折成兩行（最長一行 54 字）。數學式和中文版一樣用 Unicode。
中文字幕改了而 `subs_en.tsv` 沒跟著改，`subtitles.py` 會報錯指出哪一句。

場景改過、重新 render 之後，在 `codes\` 執行：

```
python -X utf8 subtitles.py            重做全部（中文＋英文，約 3 分鐘）
python -X utf8 subtitles.py --en       只重做英文（改了 subs_en.tsv 之後，幾秒）
python -X utf8 subtitles.py --verify   核對時間
```
