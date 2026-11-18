# pulsating_am：背景音樂的提示詞（給 Suno 或 Gemini）

（本文的相對路徑都以 `C:\mypython\manim\projects\pulsating_am\` 為基準。2026-11-17 寫成。）

## 1. 設計原則（為什麼這樣寫提示詞）

- **一個主題、五首變奏**：8 幕分成 4 組，每組一首約 4 分鐘的曲子（每幕約 2 分鐘），另加片頭／片尾一首短曲。
  五首共用同一個「脈動」動機：兩個音一組、像心跳的「撲—通」（長—短），速度一樣，所以 `PamDemo` 連續播放時換曲不突兀。
- **速度固定 84 BPM**：一拍 0.714 秒，兩拍 1.43 秒——和音效庫裡心跳的間隔（1.40 秒）幾乎一樣。
  畫面上同步態的脈動週期就定成兩拍（1.43 秒），心跳音效、音樂的拍子、粒子脹縮三者對齊（見 plan.md §12）。
- **讓位給音效**：音效（心跳、碰撞、風鈴、滴答）是主角，音樂只鋪底。所以提示詞都要求：純器樂、無人聲、低音不重、沒有大鼓、沒有突然的爆發、留空間。
- **不模仿任何特定作曲家、樂團或作品**：提示詞只描述樂器、速度、情緒與結構。
- 提示詞用英文（兩個工具對英文的理解都比較穩定），每首附一行中文說明。

## 2. 怎麼用

**Suno**：選 Custom、打開 Instrumental（純器樂）；「Style of Music」貼下面的 Suno 欄；Title 用表裡的名字；歌詞欄留空。
若有「Exclude styles」欄位，貼共用的排除詞：`vocals, choir, rap, heavy drums, EDM drop, distorted guitar, dubstep`。
每首生成兩三個版本，挑「速度穩、開頭就進拍、結尾自然收」的那個。
Style 欄若有字數限制（較舊的版本約 120 字元），刪掉中間的形容詞，但一定保留 `84 BPM`、樂器、`instrumental, no vocals`。

**Gemini**（或 Google 的其他 Lyria 音樂工具）：貼下面的 Gemini 欄（一段描述）。若能設定長度，設最長；不夠長沒關係，混音程式會循環並交叉淡化。

**下載後**：存成 `codes\data\music\M0.mp3` … `M4.mp3`（`codes\data\` 不進 git；2026-11-18 更正，原寫 M1–M5）。
**Gemini 的詳細版**（含每首的時間軸、短循環版、修正句、挑選檢查表）：`notes\music_prompts_gemini.md`。混音程式會量實際的 BPM 與第一拍的位置再對齊；量出來離 84 太遠（差超過 2）就重生成。

## 3. 五首曲子

### M0 片頭／片尾〈脈動〉（約 40 秒；`PamDemo` 的開頭與結尾）

中文：一顆細胞的心跳慢慢長成一個合奏；結尾縮回一顆心跳、停下。

Suno：
```
cinematic ambient intro, 84 BPM, soft heartbeat-like low pulse (long-short), warm felt piano, celesta, airy synth pad, slow build, gentle swell, ends on a single soft pulse, instrumental, no vocals
```

Gemini：
```
A 40-second instrumental intro at a steady 84 BPM. It begins with a soft, muffled heartbeat-like pulse on a low synth (a long-short pair every two beats). A warm felt piano enters with a simple two-note motif, then celesta and an airy pad slowly join and swell, as if one living cell multiplies into a breathing tissue. Calm, curious, scientific wonder. No vocals, no drums, no bass drops. It ends by thinning back to a single soft pulse and silence.
```

### M1 P01–P02〈會呼吸的粒子〉（約 4 分鐘）

中文：好奇、輕快、乾淨；像在顯微鏡下看細胞一張一縮。兩條規則（推開、對齊）用兩個聲部互相呼應。

Suno：
```
minimal ambient electronica, 84 BPM, steady soft pulse, plucked marimba and kalimba call and response, felt piano, light glassy arpeggios, curious and playful, sparse, lots of space, loopable, instrumental, no vocals
```

Gemini：
```
A calm, curious instrumental track at a steady 84 BPM, about 4 minutes, designed as background music under narration-free science animation. A soft pulse marks every two beats like breathing. Plucked marimba and kalimba play a short two-note figure in call and response, like two neighbours that slowly fall into step with each other. Felt piano and light glassy arpeggios. Sparse, transparent, lots of space for sound effects; low end kept light. No vocals, no heavy drums, no sudden changes; even dynamics so it can loop.
```

### M2 P03–P04〈擠不下、卡住〉（約 4 分鐘）

中文：微微緊繃但不陰森；像時鐘越走越慢、齒輪快卡住。音樂裡的拍子不變（畫面上卡住的是粒子，不是音樂）。

Suno：
```
tense minimal ambient, 84 BPM, low string ostinato, muted clock-like ticks, pizzicato, slowly tightening harmony, subtle suspense, restrained, no climax, loopable, instrumental, no vocals
```

Gemini：
```
A restrained, slightly tense instrumental at a steady 84 BPM, about 4 minutes. Low strings play a repeating ostinato while muted, clock-like ticks and pizzicato mark the beat. The harmony slowly tightens, like a crowd pressing in or gears about to jam, but it never becomes dark or frightening: thoughtful, puzzle-like suspense. Keep the texture thin and the bass soft so sound effects stay clear. No vocals, no big drums, no climax or drop; loop-friendly.
```

### M3 P05–P06〈從同步到波〉（約 4 分鐘；全系列的高潮）

中文：驚奇、壯闊、慢慢累積；好幾層琶音以不同步調交錯，像螺旋波一圈圈往外擴。

Suno：
```
evolving ambient, 84 BPM, layered interlocking arpeggios, polyrhythmic mallets, shimmering synth pads, rising strings, slow build to wonder, spiral-like motion, luminous, instrumental, no vocals
```

Gemini：
```
An evolving, luminous instrumental at a steady 84 BPM, about 4 minutes. It starts with one gentle pulse and a single arpeggio, then more mallet and synth arpeggios enter in interlocking, slightly offset patterns, like waves and spirals spreading through a crowd of synchronized cells. Shimmering pads and rising strings build slowly toward a sense of wonder in the second half, then settle without a hard ending. Keep the low end light and avoid loud peaks so sound effects remain audible. No vocals, no heavy drums, no drops.
```

### M4 P07–P08〈流體與紊流〉（約 4 分鐘）

中文：抽象、流動、有一點不安的閃爍（缺陷生生滅滅）；最後安定下來，留一個心跳收尾，接片尾。

Suno：
```
abstract ambient, 84 BPM, flowing granular textures, soft glitch shimmer, deep warm pads, gentle irregular sparkles, calm resolution at the end, final soft heartbeat pulse, instrumental, no vocals
```

Gemini：
```
An abstract, flowing instrumental at a steady 84 BPM, about 4 minutes. Granular textures and deep warm pads move like a fluid field; soft glitchy sparkles appear and vanish at irregular moments, like defects being born and annihilated in a turbulent pattern. The mood is contemplative with a hint of unease, never harsh. In the last minute the texture calms, the harmony resolves, and the piece ends on a single soft heartbeat-like pulse. Low end light, no vocals, no heavy drums, no drops.
```

## 4. 對照：哪一幕用哪一首

| 曲 | 幕 | 情緒 | 結構重點 |
|---|---|---|---|
| M0 | `PamDemo` 片頭、片尾 | 好奇 → 收束 | 一顆心跳長成合奏，再縮回一顆 |
| M1 | P01、P02 | 好奇、輕快 | 兩個聲部呼應（兩條規則） |
| M2 | P03、P04 | 緊繃、像謎題 | 時鐘般的滴答、和聲慢慢收緊 |
| M3 | P05、P06 | 驚奇、累積 | 多層琶音交錯（螺旋波） |
| M4 | P07、P08 | 抽象、流動 → 安定 | 閃爍生滅（缺陷）、最後一聲心跳 |

## 5. 授權提醒

用 Suno／Gemini 生成的音樂，能不能放進公開影片、要不要標示，以生成當時該服務的條款與你的方案為準（例如 Suno 的免費方案通常只限非商業使用）。
本專案的影片不上 GitHub；若要公開，先確認條款。
