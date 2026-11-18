# pulsating_am：給 Gemini 生成純音樂的詳細提示詞

（本文的相對路徑都以 `C:\mypython\manim\projects\pulsating_am\` 為基準。2026-11-18 寫成；較短的 Suno／Gemini 兩用版在 `notes\music_prompts.md`。）

影片已經做好（720p，有配音和音效），音樂在 render 之後才混進去（plan.md §12），所以**換音樂不必重做影片**。
這份文件給 Gemini（Google 的 Lyria 音樂生成）用：每首曲子有一段**完整提示詞**（含時間軸），和一段**短循環版**（工具一次只能生成短片段時用）。

---

## 0. 使用步驟

1. 每首曲子開一個新的 Gemini 對話（避免上一首的風格殘留）。
2. 先貼 **完整提示詞**（§3–§7 各首的第一個框）。提示詞是英文，因為音樂模型對英文的理解最穩定；不用翻譯。
3. 若 Gemini 只能生成短片段（例如 30 秒左右），改貼 **短循環版**（各首的第二個框），每首生成 **A、B 兩段**（B 段在提示詞最後加一句 `This is section B: same tempo, key and instruments, slightly fuller texture.`）。混音程式會把 A、B 交替循環並交叉淡化，拼成需要的長度。
4. 每首至少生成 2–3 次，用 §8 的檢查表挑一個。
5. 下載（能選就選 WAV，否則 MP3），改名放進 `codes\data\music\`：

| 檔名 | 用途 | 需要的長度 |
|---|---|---|
| `M0.mp3`（或 `M0_A`、`M0_B`） | 片頭＋片尾（`PamDemo_v2` 的最前與最後） | 約 40 秒 |
| `M1.mp3` | P01＋P02 | 4:03（85 小節） |
| `M2.mp3` | P03＋P04 | 4:25（93 小節） |
| `M3.mp3` | P05＋P06（_v2） | 4:45（100 小節） |
| `M4.mp3` | P07＋P08 | 4:34（96 小節） |

長度是照實際影片算的（P01 1:49、P02 2:13、P03 2:12、P04 2:13、P05_v2 2:34、P06_v2 2:11、P07 2:35、P08 1:59，加上幕間轉場 1.2 秒）。
84 BPM、4/4 拍：一拍 0.714 秒、一小節 2.857 秒。生成的曲子短一點沒關係（會循環），長一點也沒關係（會剪掉）。

6. 放好以後跟我說「音樂放好了」，我寫 `codes\music.py` 混音（量 BPM、對拍、配音與音效出現時自動壓低、整體音量標準化），輸出到 `codes\renders\music\`，不覆寫現有影片。

---

## 1. 全系列共同的「聲音設定」（每段提示詞都已經包含，這裡說明為什麼）

| 項目 | 設定 | 為什麼 |
|---|---|---|
| 速度 | **84 BPM，固定不變**，4/4，嚴格對拍（quantized），不要 rubato、不要 swing、不要漸快漸慢 | 畫面上粒子同步脹縮的一圈 = 兩拍 = 1.43 秒，心跳音效 1.40 秒；三者對齊 |
| 調性 | 全系列以 **D** 為中心：M0、M1 D 大調；M2 D 多利亞（D dorian，帶一點小調的緊）；M3 D 大調加 Lydian 色彩（升 G 的明亮）；M4 D 小調 → 最後解決到 D 大調 | 連續播放換曲時不突兀 |
| 共同動機 | **「撲—通」心跳動機**：每兩拍一次，長—短兩個音（D 與高五度的 A），很輕，像隔著身體聽到的心跳 | 這是「脈動粒子」的聲音象徵；五首都有它 |
| 頻帶 | 中頻（約 300 Hz–4 kHz）保持稀疏：**不要明顯的主旋律**、旋律句子短而輕；低頻溫暖但輕；亮的點綴放在高頻 | 中文女聲配音（HsiaoChen）落在中頻；配音最重要 |
| 動態 | 整首音量平穩，沒有突然的爆發、drop、大漸強；高潮也只是「變亮變厚」，不是變大聲 | 音效（心跳、碰撞、風鈴、滴答）要聽得清楚 |
| 開頭結尾 | **第一拍就進拍**，開頭不要長靜音、不要長淡入（淡入淡出由混音程式做）；結尾停在延長的和弦或乾淨的收尾 | 混音程式要對齊第一拍 |
| 樂器 | 溫暖、乾淨、像實驗室裡的好奇心：felt piano、celesta、marimba、kalimba、vibraphone、柔和的合成器 pad、弦樂泛音、玻璃質感的琶音、極輕的 granular 質地 | 和「細胞、顯微鏡、物理」的畫面一致 |
| 不要 | 人聲、合唱、哼唱、口白、歌詞；大鼓、軍鼓、爵士鼓組、EDM drop、dubstep、失真吉他、銅管齊奏、大型管弦樂高潮、恐怖片音效、太空戰爭感 | 會蓋過配音或風格不合 |
| 原創 | 不模仿任何特定作曲家、樂團、遊戲或電影配樂 | 授權與原創性 |

---

## 2. 每段提示詞後面都可以追加的「修正句」

生成結果不理想時，在原提示詞最後加一句再生成：

| 問題 | 追加的句子 |
|---|---|
| 有鼓、太吵 | `Remove all drums and percussion except the very soft heartbeat-like pulse.` |
| 旋律太搶 | `Make the melody much sparser and quieter; it should sit in the background under a spoken voice.` |
| 速度飄 | `Keep a perfectly steady 84 BPM grid from the first beat to the last, with no tempo changes.` |
| 開頭太慢進來 | `Start directly on the first downbeat with the pulse already playing; no slow fade-in.` |
| 低音太重 | `Keep the bass light and warm; no sub-bass, no booming low end.` |
| 太陰暗 | `Keep the mood curious and hopeful, not dark or scary.` |
| 太平淡 | `Add a gentle sense of wonder: shimmering high details and slowly opening harmony.` |
| 出現人聲 | `Strictly instrumental. No vocals, no humming, no choir, no spoken words.` |

---

## 3. M0 片頭／片尾〈脈動〉（約 40 秒）

**情緒**：一顆細胞的心跳慢慢長成一整片組織的合奏；片尾縮回一顆心跳、停下。
**用法**：前 20 秒放在 `PamDemo` 的片頭，後 20 秒放在片尾（混音程式從中間切開）。

完整提示詞：
```
Create a strictly instrumental piece, about 40 seconds long, at a perfectly steady 84 BPM in 4/4, in D major.
Purpose: opening and closing music for an educational science animation about "pulsating active matter" — tiny cells that rhythmically grow and shrink, synchronize with their neighbours, and form waves. The music sits under narration, so it must stay soft and leave the vocal midrange clear.

Structure (one bar = 2.86 seconds):
- Bars 1–2 (0:00–0:06): start directly on the downbeat with a soft, muffled heartbeat-like pulse on a low warm synth: a long note on D followed by a short note on A, once every two beats ("lub-dub"). Nothing else.
- Bars 3–4 (0:06–0:11): a felt piano answers with the same two-note D–A figure, gentle and close-miked.
- Bars 5–7 (0:11–0:20): celesta and a light glassy arpeggio join; an airy pad opens slowly underneath, as if one cell multiplies into many breathing cells. Brightest moment at around 0:18, still quiet.
- Bars 8–10 (0:20–0:29): the texture holds, warm and luminous, then begins to thin out.
- Bars 11–14 (0:29–0:40): instruments drop away one by one until only the heartbeat pulse remains; the final bar is a single soft pulse and a short natural decay.

Sound and mix: warm, clean, curious, a sense of scientific wonder. Light, warm low end; sparkle in the high frequencies; no prominent lead melody. Even dynamics with only a gentle swell.
Avoid: vocals, choir, humming, spoken words, drums, drum kit, snare, EDM drops, dubstep, distorted guitar, brass, epic orchestral climax, horror or sci-fi battle sounds, tempo changes, swing, long fade-in. Do not imitate any specific composer, band, film or game soundtrack.
```

短循環版（工具只能生成短片段時）：
```
Strictly instrumental, 30 seconds, steady 84 BPM, 4/4, D major. A soft heartbeat-like pulse (long D, short A, every two beats) on a warm low synth from the very first beat; felt piano answers with the same two notes; celesta and an airy pad slowly join. Calm, curious, scientific wonder, quiet and spacious, light bass, no lead melody. No vocals, no drums, no tempo changes, no fade-in, no fade-out.
```

---

## 4. M1 P01–P02〈會呼吸的粒子〉（4:03，85 小節）

**畫面**：P01 一顆粒子隨相位脹縮、色輪上的指針在轉；一盒四千顆粒子，「大家同時長到最大，塞得下嗎？」；收束「每顆粒子是一個小時鐘」。P02 兩顆粒子從相差 120 度慢慢對齊；碰到才有排斥；七顆一朵加上噪音；收束「這就是拔河」。
**情緒**：好奇、輕快、乾淨；像在顯微鏡下看細胞一張一縮。後半（P02）兩個聲部互相呼應，代表「推開」與「對齊」兩條規則。

完整提示詞：
```
Create a strictly instrumental track, about 4 minutes long (ideally 4:03), at a perfectly steady 84 BPM in 4/4, in D major with occasional bright Lydian colour.
Purpose: background music for the first two chapters of an educational animation about "pulsating active matter": single particles that grow and shrink with their internal phase like breathing cells, then pairs of particles that push each other apart and gradually synchronize. A calm narrator speaks over it, so keep the vocal midrange sparse and avoid a prominent lead melody.

Core motif used throughout: a soft heartbeat-like pulse every two beats — a long D followed by a short A ("lub-dub") — played very gently on a muted marimba or a warm low synth.

Structure (one bar = 2.86 seconds):
- 0:00–0:40 (bars 1–14) "One breathing particle": begins on the first downbeat with the pulse and a soft felt piano playing the two-note figure. Very sparse, curious, like looking into a microscope.
- 0:40–1:20 (bars 15–28) "A box full of particles": kalimba and light glassy arpeggios add many small, overlapping repetitions of the figure, as if thousands of tiny clocks are ticking together. A faint, playful question in the harmony ("can they all fit?").
- 1:20–1:49 (bars 29–38) "Every particle is a little clock": the texture settles back to piano and pulse; a gentle cadence on D at about 1:47, without stopping the pulse.
- 1:49–2:40 (bars 39–56) "Two neighbours learn to agree": two plucked voices (marimba on the left, kalimba on the right) play the motif slightly out of step and gradually align until they play together in unison — synchronization in sound.
- 2:40–3:20 (bars 57–70) "Pushing apart": short, soft staccato accents and muted pizzicato suggest particles gently bumping; the harmony gains slight tension, still light and friendly.
- 3:20–4:03 (bars 71–85) "Seven particles and a little noise": a small ensemble of the same voices, with tiny random-sounding sparkles (celesta, glass) on top as if noise nudges the phases; ends calmly on a sustained D major chord with one last soft pulse.

Sound and mix: warm, clean, transparent, lots of space for sound effects; light low end; sparkle in the highs; even dynamics; no sudden changes.
Avoid: vocals, choir, humming, spoken words, drum kit, snare, kick drum, EDM drops, dubstep, distorted guitar, brass, epic orchestral climax, tempo changes, swing, long fade-in or fade-out. Do not imitate any specific composer, band, film or game soundtrack.
```

短循環版：
```
Strictly instrumental, loopable 30–60 seconds, perfectly steady 84 BPM, 4/4, D major. A soft heartbeat-like pulse every two beats (long D, short A) on muted marimba; felt piano and kalimba play a short two-note figure in call and response, slowly falling into step; light glassy arpeggios; curious, playful, microscope-like wonder. Sparse midrange for a narrator, light bass, sparkle on top, even dynamics. No vocals, no drums, no tempo changes, starts on the first downbeat, no fade-in or fade-out.
```

---

## 5. M2 P03–P04〈擠不下、卡住〉（4:25，93 小節）

**畫面**：P03 整盒同步地一起脹縮，堆積分率 φ 和轉速 ν 兩條曲線錯開四分之一拍；跑步機的比喻；最後換成平面波，擺動幾乎消失（鬆一口氣）。P04 一顆珠子在傾斜的搓衣板上滾，越來越慢、最後卡在凹槽；噪音偶爾把它踢過去；高密度的粒子大多卡住，偶爾有一條波帶經過。
**情緒**：微微緊繃、像謎題，但不陰森。**音樂本身的拍子不變**（卡住的是畫面上的粒子，不是音樂）；卡住時音樂變稀、只剩脈動與一個持續音。

完整提示詞：
```
Create a strictly instrumental track, about 4.5 minutes long (ideally 4:25), at a perfectly steady 84 BPM in 4/4, in D dorian (a gentle minor colour that can lift to D major).
Purpose: background music for chapters three and four of an educational animation about "pulsating active matter": a crowded box of particles that try to grow all at the same time but cannot fit, then a bead on a tilted washboard that rolls slower and slower until it gets stuck. A calm narrator speaks over it, so keep the midrange sparse and avoid a lead melody.

Core motif: the soft heartbeat-like pulse every two beats (long D, short A) continues from the previous track, here on low pizzicato strings.

Structure (one bar = 2.86 seconds):
- 0:00–0:50 (bars 1–17) "Everyone breathes together": pulse plus a low string ostinato that rises and falls once every two beats, like the whole crowd inhaling and exhaling together. Slight pressure in the harmony on the "inhale".
- 0:50–1:30 (bars 18–31) "The treadmill": a second, quieter layer (muted clock-like ticks, soft vibraphone) moves a quarter of a beat behind the first, as if two curves are offset by a quarter cycle. Thoughtful, puzzle-like.
- 1:30–2:12 (bars 32–46) "A planted wave brings relief": the ostinato smooths into an even, flowing pattern; tension releases; a short warm moment in D major.
- 2:12–3:00 (bars 47–63) "The bead on the washboard": muted ticks mark each bead passing a groove; each phrase lingers a little longer on its last note (the bead slowing down) while the tempo grid itself stays exactly 84 BPM.
- 3:00–3:40 (bars 64–77) "Stuck": the texture thins to a held, quiet chord and the pulse alone; suspended, waiting. Occasionally a single soft tick escapes, like noise kicking the bead over one groove.
- 3:40–4:25 (bars 78–93) "A dense crowd, mostly stuck, with a passing wave": the low ostinato returns very softly; once or twice a gentle swell passes across the stereo field from left to right like a band travelling through the crowd; ends on a sustained, unresolved but calm chord.

Sound and mix: restrained, thin texture, soft bass, clear space for sound effects (heartbeats, clock ticks, bumps); thoughtful suspense, never dark or frightening; no climax.
Avoid: vocals, choir, humming, spoken words, drum kit, snare, kick drum, EDM drops, horror stingers, distorted sounds, brass, tempo changes, swing, long fade-in or fade-out. Do not imitate any specific composer, band, film or game soundtrack.
```

短循環版：
```
Strictly instrumental, loopable 30–60 seconds, perfectly steady 84 BPM, 4/4, D dorian. Soft heartbeat-like pulse every two beats on low pizzicato; a low string ostinato that breathes in and out every two beats; muted clock-like ticks and soft vibraphone offset by a quarter beat; restrained, thoughtful, puzzle-like suspense, never dark. Thin texture, soft bass, space for narration. No vocals, no drums, no climax, no tempo changes, starts on the first downbeat, no fade-in or fade-out.
```

---

## 6. M3 P05–P06〈從同步到波〉（4:45，100 小節；全系列的高潮）

**畫面**：P05 色輪上的箭頭加成序參數 r；固定同步強度、密度從 0.8 走到 1.9（同步 → 波 → 卡住）；72 格的相圖一格一格亮起、畫出三條邊界；遲滯曲線。P06 四種波（平面波、一對不動的螺旋、從同步裡冒出的圓環、缺陷紊流）各約 11 秒；繞螺旋中心一圈相位多轉 360 度；缺陷對數 385 → 5。
**情緒**：驚奇、慢慢累積、亮；好幾層琶音以不同步調交錯，像螺旋波一圈圈往外擴。P06 前半最亮，但仍然只是「變亮變厚」，不變大聲。

完整提示詞：
```
Create a strictly instrumental track, about 4 minutes 45 seconds long, at a perfectly steady 84 BPM in 4/4, in D major with bright Lydian colour (raised fourth, G sharp).
Purpose: background music for the central chapters of an educational animation about "pulsating active matter": a phase diagram is built point by point, and then synchronized cells form plane waves, rotating spiral waves, expanding rings and turbulent swirling patterns. A narrator speaks over it, so keep the vocal midrange sparse and avoid a prominent lead melody; the "melody" is made of interlocking arpeggios.

Core motif: the soft heartbeat-like pulse every two beats (long D, short A), here on a warm synth and soft mallets.

Structure (one bar = 2.86 seconds):
- 0:00–0:30 (bars 1–11) "Adding up arrows": pulse plus a single gentle arpeggio on celesta; each phrase gathers notes into one chord, like many arrows adding into one.
- 0:30–1:00 (bars 12–21) "A walk through density": a steady, slowly moving arpeggio whose harmony changes every two bars, like stepping through stations: open and bright, then busier and shimmering, then (around 0:55) suddenly very still and quiet — everything stuck.
- 1:00–1:55 (bars 22–40) "The map lights up": soft mallet notes appear one by one like points on a map, gradually filling a grid; a calm, satisfying build.
- 1:55–2:34 (bars 41–54) "Two paths, hysteresis": two arpeggio lines move in opposite directions and do not quite meet; reflective; settles at 2:32.
- 2:34–3:30 (bars 55–74) "Waves": the luminous peak of the whole series. Several mallet and synth arpeggios enter in interlocking, slightly offset patterns (3-against-4 feel inside the steady 84 BPM grid), spreading through the stereo field like spiral waves rotating and rings expanding outward. Shimmering pads and soft rising strings; bright and full, but not louder.
- 3:30–4:10 (bars 75–88) "Counting the twist": the texture narrows to a circling figure that goes once around the scale and returns home an octave higher; then sparkles that gradually disappear, like defects annihilating in pairs.
- 4:10–4:45 (bars 89–100) "A collective compromise": warm and settled, the pulse returns to the front; ends on a sustained D major chord with a soft final pulse.

Sound and mix: evolving, luminous, wonder; light low end; avoid loud peaks; even overall loudness; plenty of room for sound effects (bells, swooshes, dots).
Avoid: vocals, choir, humming, spoken words, drum kit, snare, kick drum, EDM drops, dubstep, distorted guitar, brass fanfare, epic orchestral climax, tempo changes, swing, long fade-in or fade-out. Do not imitate any specific composer, band, film or game soundtrack.
```

短循環版：
```
Strictly instrumental, loopable 30–60 seconds, perfectly steady 84 BPM, 4/4, D major with Lydian colour. Soft heartbeat-like pulse every two beats; several interlocking, slightly offset mallet and synth arpeggios spreading like spiral waves; shimmering pads and soft rising strings; luminous wonder, bright but not loud. Sparse midrange for narration, light bass. No vocals, no drums, no drops, no tempo changes, starts on the first downbeat, no fade-in or fade-out.
```

---

## 7. M4 P07–P08〈流體與紊流〉（4:34，96 小節）

**畫面**：P07 把上萬顆粒子粗粒化成一個複數場；式 (7) 逐項上色；把所有相位一起轉一個角度；均勻解又是一塊搓衣板；四區的流體相圖。P08 噪音下的流體：缺陷一開始成千上萬，很快成對湮滅，最後剩一對一直旋轉的螺旋；和粒子的紊流並排；最後講到心臟（規律 → 不規律）、收束「只要會脹縮、會同步、會互相推，就能有波」。
**情緒**：抽象、流動、沉思，有一點閃爍的不安（缺陷生滅），從不刺耳；最後一分鐘安定、解決到 D 大調，留一聲心跳收尾（接片尾 M0）。

完整提示詞：
```
Create a strictly instrumental track, about 4.5 minutes long (ideally 4:34), at a perfectly steady 84 BPM in 4/4, in D minor resolving to D major at the end.
Purpose: background music for the last two chapters of an educational animation about "pulsating active matter": thousands of particles are described as one flowing complex field, an equation is built term by term, and noisy simulations show swirling defects that are born and annihilate until one rotating spiral pair remains; it closes with a reflection on heart cells. A narrator speaks over it, so keep the vocal midrange sparse and avoid a lead melody.

Core motif: the soft heartbeat-like pulse every two beats (long D, short A), here as a deep, warm, slightly blurred synth pulse.

Structure (one bar = 2.86 seconds):
- 0:00–0:45 (bars 1–16) "From particles to a field": many tiny granular grains slowly blur together into one smooth, warm pad, like countless dots becoming a continuous fluid.
- 0:45–1:40 (bars 17–35) "Building the equation": every eight bars a new soft layer enters (a low drone, a gentle rotating arpeggio, a high shimmer, a slow pad swell), as if terms are added one at a time; abstract and contemplative.
- 1:40–2:35 (bars 36–54) "Rotating every phase, and the washboard returns": a slowly rotating figure that drifts around the stereo field; a brief echo of the clock-like ticks from the earlier washboard music; calm.
- 2:35–3:20 (bars 55–70) "Noise and turbulence": soft glitchy sparkles and grains appear and vanish at irregular moments, very dense at first and then quickly fewer and fewer, like defects annihilating in pairs; a subtle unease, never harsh.
- 3:20–4:00 (bars 71–84) "One rotating pair remains": two gentle circling voices keep turning around each other; the harmony begins to warm and lift.
- 4:00–4:34 (bars 85–96) "Hearts": the pulse becomes clear and regular again, the harmony resolves from D minor to D major, the texture thins out, and the piece ends on a single soft heartbeat-like pulse followed by a short natural decay.

Sound and mix: flowing, abstract, contemplative; deep but light low end; sparkle on top; even loudness; space for sound effects (whooshes, wind, small clicks).
Avoid: vocals, choir, humming, spoken words, drum kit, snare, kick drum, EDM drops, dubstep wobble, harsh noise, distorted sounds, horror stingers, brass, tempo changes, swing, long fade-in. Do not imitate any specific composer, band, film or game soundtrack.
```

短循環版：
```
Strictly instrumental, loopable 30–60 seconds, perfectly steady 84 BPM, 4/4, D minor. Deep warm blurred synth pulse every two beats (long D, short A); granular textures melting into a smooth flowing pad; soft glitchy sparkles appearing and vanishing irregularly; two gentle voices circling each other; contemplative with slight unease, never harsh. Sparse midrange for narration, light bass. No vocals, no drums, no drops, no tempo changes, starts on the first downbeat, no fade-in or fade-out.
```
（M4 的結尾要解決到 D 大調；用短循環版時，另生成一段 15–20 秒的結尾：`Strictly instrumental, 20 seconds, steady 84 BPM, resolves from D minor to D major, thins out to a single soft heartbeat-like pulse and a short natural decay. No vocals, no drums.`，存成 `M4_end.mp3`。）

---

## 8. 挑選檢查表（每首都看一遍）

- [ ] 從頭到尾**完全沒有人聲**（包括哼唱、合唱、像人聲的合成音色）。
- [ ] **沒有鼓組**；只有輕的脈動。
- [ ] 第一拍就進來，開頭沒有超過 1 秒的靜音。
- [ ] 跟著打拍子：速度穩，聽起來接近每分鐘 84 下（每兩拍一次「撲—通」，一分鐘約 42 次）。混音程式會量；差超過 2 BPM 會請你重生成。
- [ ] 一邊播影片（靜音）一邊聽：中文配音想像疊上去時，音樂不搶；沒有突然變大聲的地方。
- [ ] 情緒和那兩幕的畫面合得來（§3–§7 的「情緒」）。
- [ ] 長度：完整版接近表上的長度；短循環版的頭尾能自然接起來。

---

## 9. 授權提醒

用 Gemini 生成的音樂能不能放進公開影片、要不要標示「AI 生成」，以生成當時 Google 的條款與你的帳號方案為準（Gemini 生成的音訊可能帶 SynthID 浮水印）。
本專案的影片不上 GitHub；若要公開，先確認條款。
