# pulsating_am：計畫與場景卡（2026-11-17 初稿，待使用者確認）

（本文的相對路徑都以 `C:\mypython\manim\projects\pulsating_am\` 為基準。）

來源：Zhang & Fodor, *Pulsating Active Matter*, PRL **131**, 238302 (2023)（`ref\PhysRevLett.131.238302.pdf`；式子看 `ref\md\00_EQUATIONS.md`）。
補充材料不在本機，**論文沒給模擬參數**：本系列的參數一律自訂，字幕與導讀寫明「本系列自訂」。
使用者：「依照慣例做這 paper 的 manim 資料夾」（2026-11-17）。

流程（照 `C:\mypython\manim\新計畫起步指南_NEW_PROJECT_GUIDE.md` 第 4 節）：本檔 §1–§6 是大綱與四項檢討 → 使用者確認 →
**階段 0 可行性試算**（定參數、量時間）→ 數學模組 → 把模擬算出的數字填進 §7 場景卡（標「階段 0 後填」的地方）→ 代理人做場景。

## 0. 要使用者決定的事（附建議）

| # | 問題 | 建議 |
|---|---|---|
| 1 | 脈動振幅 $\lambda$：論文 Fig. 3(a) 的 $\varphi$ 在 0.9–1.1 間擺（若縱軸是 $\varphi/\langle\varphi\rangle$，這對應 $\lambda\approx0.05$，大小只變 ±5%，肉眼幾乎看不出）。 | 整片模擬用 $\lambda=0.05$（忠於論文，用**顏色**看相位）；P01–P04 的少數粒子示意用 $\lambda=0.2$，畫面標「放大示意」。 |
| 2 | P05 自己的相圖：要不要掃 $(\rho_0,\varepsilon)$ 網格？ | 掃約 40 點、每點 $N\approx1000$，背景跑（估 1–3 小時，階段 0 實測後再報）。不掃的話只放 4–5 個代表點。 |
| 3 | 費曼式導讀（xelatex）要不要做？ | 要的話照 kac 的格式，約 20–25 頁，影片完成後另做。 |

## 1. 大綱（8 幕，每幕約 2 分鐘）

| 幕 | 主題 | 論文 | 計算來源 |
|---|---|---|---|
| P01 | 會呼吸的粒子：組織裡的細胞不太走動，卻會一起脹縮 | Intro、式 (2)(4) | 解析 |
| P02 | 兩條規則：推開（排斥）與對齊（同步） | 式 (1)(3)、$U(a)$、$\mathcal T$ | 2–7 顆粒子的小模擬 |
| P03 | 擠不下：堆積分率 $\varphi$ 與流 $\nu$ 相差四分之一拍 | 式 (4)(6)、Fig. 3(a)(b) | 整片模擬 |
| P04 | 卡住：傾斜搓衣板與 arrested 態 | p. 3「Ordered states」 | Adler 方程（解析）＋整片模擬 |
| P05 | 序參數 $r$ 與相圖：兩塊有序區、中間是波 | 式 (5)、Fig. 2、Fig. 3(c) | 整片模擬（掃描，見 §0 #2） |
| P06 | 形變波：平面、螺旋、圓形、缺陷紊流 | Fig. 1、p. 3「Waves and defects」 | 整片模擬（大系統） |
| P07 | 流體力學：$A$ 場、像複 Ginzburg–Landau、被排斥打破的規範對稱 | 式 (7)、Fig. 4(a) | 解析＋常微分方程 |
| P08 | 雜訊下的流體：缺陷紊流；沒有化學反應的反應–擴散 | Fig. 4(b)(c)、Discussion | 二維擬譜模擬 |

**貫穿全系列的主角**：「七顆一朵」的花——一顆粒子加六個鄰居（六角排列）。P02 用它講兩條規則，P03 講擠不下，P04 講卡住；
P06 在整片波裡把鏡頭拉近到同一朵花，看它的七個相位怎麼錯開。每幕開頭一個問題，結尾一句收束。

## 2. 生動度檢討

- **P01 容易只是在念定義。** 改成先猜：「一千顆會脹縮的粒子關在盒子裡，如果大家同時長到最大，裝得下嗎？」先讓觀眾猜，再算 $\varphi$ 揭曉（$\rho_0=1.4$ 時最大尺寸的堆積分率 0.89，超過六角最密堆積 0.907 只差一點點）。
- **P02 的式 (1)(3) 很長。** 拆積木：先只有 $\omega$（大家各自轉）→ 加同步（兩顆對齊的小動畫）→ 加排斥（兩顆碰在一起，脹得慢、縮得快）→ 加噪音。每加一項，式子就亮起那一項，下方的兩顆粒子同步示範。
- **P03 的「正交振盪」很抽象。** 用跑步機的比喻：大家一起長大時擠住了、相位轉得慢（$\nu<1$）；一起縮小時被放開、轉得快（$\nu>1$）。所以 $\nu$ 最低的時刻在 $\varphi$ 最高之前四分之一拍。並排兩條曲線＋一個「此刻」游標。
- **P04 用搓衣板。** 一顆珠子在傾斜的搓衣板上（$U_\text{eff}-\omega\theta$）：傾斜夠大就一路滾（cycling），不夠就卡在凹槽（arrested），雜訊偶爾把它踢過去。這是全系列最直觀的一幕，放在相圖之前。
- **P05 只放相圖會很乾。** 用「走一條路」：固定 $\varepsilon=10$，$\rho_0$ 從 0.8 走到 1.9，旁邊的小視窗即時顯示那一點的粒子畫面（同步 → 波 → 卡住），走完再顯示整張相圖。
- **P06 是視覺高潮。** 四種波各給 15–20 秒的全螢幕；再拉近一個螺旋缺陷，畫一圈箭頭數相位繞一圈是 $2\pi$（拓撲荷 ±1）。
- **P07 的式 (7) 很嚇人。** 先只看均勻解：把 $A=Re^{\mathrm i\psi}$ 代進去，$R$ 和 $\psi$ 分開，$\psi$ 又回到 P04 的搓衣板（同一條方程！）。這是「微觀直覺在流體裡重現」的收穫時刻。
- **P08** 用並排對照：左邊流體模擬（$|A|$、$\psi$），右邊 P06 的粒子缺陷紊流；結尾回到心臟纖維性顫動的動機。

## 3. 例子檢討

- **一顆粒子（P01）**：$\sigma(\theta)=\sigma_0\frac{1+\lambda\sin\theta}{1+\lambda}$；$\lambda=0.2$（示意）時最小半徑是最大的 $0.8/1.2=0.667$ 倍、面積 0.444 倍。$\lambda=0.05$（整片模擬）時 $\varphi/\langle\varphi\rangle$ 在 0.901–1.101 之間（對照 Fig. 3(a) 的縱軸）。
- **兩顆同步（P02）**：只看同步項時相位差滿足 $\dot{\Delta}=-2\varepsilon\sin\Delta$，解 $\Delta(t)=2\arctan\big[\tan(\Delta_0/2)\,e^{-2\varepsilon t}\big]$；$\varepsilon=1$、$\Delta_0=120^\circ$：$t=0.5$ 時 65.0°，$t=1$ 時 26.4°。
- **排斥對相位的回饋（P02）**：$\partial_{\theta_i}U=U'(a)\,\partial_{\theta_i}a=-U'(a)\,\frac{a\,\sigma'(\theta_i)}{\sigma_i+\sigma_j}$；接觸時 $U'<0$，所以脹大中（$\sigma'>0$）$\partial_\theta U>0$、相位變慢；縮小中相位變快。（模組用有限差分核對符號。）
- **搓衣板（P04）**：近似成 $\dot\theta=\omega-K\cos\theta$（$K\propto\mu_\theta\,\partial_\varphi U\,\lambda$）。$K<\omega$ 時週期 $T=2\pi/\sqrt{\omega^2-K^2}$：$\omega=1$、$K=0.6,0.9,0.99$ 時 $T=7.854,14.415,44.54$（自由轉是 6.283）；$K\ge\omega$ 時卡在 $\cos\theta^*=\omega/K$、$\sin\theta^*<0$——**正想長大卻被擠住**。
- **流體均勻解（P07，本系列推導，已用常微分方程數值核對）**：把 $A=Re^{\mathrm i\psi}$ 代進式 (7)（無噪音、無梯度），$c$ 項是純虛數，只影響 $\psi$：
  - $\dot R=R(\alpha-g_rR^2)$，$\alpha=\frac{\bar\varepsilon\rho_0}{2}-D_\theta$，$g_r=\frac{\bar\varepsilon^2\,2D_\theta}{4(4D_\theta^2+\omega^2)}$ → $R^2=\alpha/g_r$；有序條件 $\bar\varepsilon\rho_0>2D_\theta$（論文有寫）。
  - $c=0$ 時 $\dot\psi=\Omega=\omega\big(\tfrac32-\tfrac{\bar\varepsilon\rho_0}{4D_\theta}\big)$：$\bar\varepsilon\rho_0=6D_\theta$ 時轉向反過來，CW → CCW（論文只說 CCW「在深有序區」，沒寫出這條線）。
  - $c\ne0$：$\dot\psi=\Omega-cF(\psi)$，$F(\psi)=R\cos\psi+\kappa R^2(2D_\theta\sin2\psi+\omega\cos2\psi)$，$\kappa=\frac{\bar\varepsilon\lambda}{4(4D_\theta^2+\omega^2)}$——又是一塊搓衣板；$\Omega/c$ 落在 $F$ 的值域內就 arrested。
  - 核對例（$D_\theta=1$、$\omega=2$、$\rho_0=1$、$c=0$）：$\bar\varepsilon=4$：$R^2=1$、$\Omega=1$；$\bar\varepsilon=8$：$R^2=0.75$、$\Omega=-1$（CCW）；$\bar\varepsilon=5$、$c=3$：$\psi$ 停住。
- **為什麼均勻態「總是線性穩定」（P08 的一句話）**：式 (7) 的擴散係數 $D$ 是實數，複 Ginzburg–Landau 裡造成 Benjamin–Feir 失穩的條件 $1+\alpha\beta<0$ 在 $\alpha=0$ 時不可能成立（這是 $c=0$ 的論證；$c\ne0$ 時沒有規範對稱，要另外驗）；所以這裡的圖樣靠雜訊和非線性，不是線性失穩。（模組用數值線性化核對；cycling 態用 Floquet。）

## 4. 程式大綱

| 檔案 | 內容 |
|---|---|
| `codes\utils\pam.py` | 參數 `Params`（dataclass，全部自訂值集中在這裡）；$\sigma(\theta)$、$U$、$U'$、$\partial_\theta U$；小系統（2–7 顆）的確定性積分；**整片模擬**：numba、週期邊界、cell list、Euler–Maruyama，固定種子；觀測量 $\varphi$、$r$、$\nu$、粗粒化 $A$ 場、缺陷偵測（格點上相位繞圈數）；Adler 方程週期；流體均勻解（$R^2$、$\Omega$、arrest 判別）與相圖；式 (7) 二維擬譜解（半隱式＋噪音）；`screen_numbers()`；`check()`。 |
| `codes\sims\run_sims.py` | 預先跑所有整片模擬（背景執行），結果存 `codes\data\*.npz`（不進 git，可重跑；固定種子）。 |
| `codes\utils\pam_draw.py` | 調色盤（§5）、循環的相位色環、相位色輪圖例；粒子畫面用 numpy 畫成透明 PNG 再用 combkit `ds_draw.FrameFlip` 換幀（不用 DotCloud：wgpu 有 bind group 錯誤）；少數粒子用 `Circle`；搓衣板、$\varphi$–$\nu$ 雙曲線、相圖格點。 |
| `codes\sage_check\pam_sage.py` | Sage 對照：均勻解 $R^2$、$\Omega$ 的符號推導（`solve`、`simplify`）；兩顆同步的解（`desolve`）；Adler 週期的積分（`integral`）；$\partial_\theta U$ 的符號微分。數值存 `pam_sage.json`。 |

**核對（`check()`）**：粒子力用 cell list 和暴力 $O(N^2)$ 兩種算法比；時間步長減半看觀測量是否穩定；擬譜解對照均勻解析解與線性衰減率；
整片模擬、擬譜解 **Sage 沒有對應函數**，在 `codes\README.md` 註明，改用第二種算法核對。

**初始條件**：螺旋、平面、圓形波若不會自己長出來，就刻意設初值（例如 $\theta=\arg(\mathbf r-\mathbf r_0)$ 種一個渦），字幕明說「初值刻意設成…」。

## 5. 調色盤「脈動」（`codes\utils\pam_draw.py`；背景 #12151C）

- 相位 $\theta$：自訂的循環色環（6 個錨點、亮度大致相同），和論文的色環不同。
- 琥珀 `DRIVE` 驅動 $\omega$；珊瑚 `REPEL` 排斥；青綠 `SYNC` 同步；石板灰 `NOISE` 噪音與座標軸；象牙 `HYDRO` 流體場 $A$；草綠 `GOOD` 核對相等。
- 相圖四區：霧藍 D（無序）、橙 CW、薄荷 CCW、玫瑰 A（arrested）；粒子相圖的「波」區用淡紫。
- **hex 值以導讀 `notes\guide\pam_導讀.tex` 導言區為準**（pBg #12151C、pDrive #F2B640、pRepel #FF6B5A、pSync #3EC8B4…），`pam_draw.py` 照抄，影片與講義同色。

## 6. 省 token 檢討

- 代理人只讀 §7、§8、§9；不讀論文。所有數字由 `utils.pam` 算，代理人不自己算。
- 整片模擬只跑一次（`run_sims.py`，背景），PNG 幀快取在 `codes\data\frames\`；場景只讀快取。
- 先做最便宜的 P01、P02、P04、P07（解析或小模擬）定下畫風，再做依賴大模擬的 P03、P05、P06、P08。
- render_check 一次只跑一支；每幕最多 3 次。兩個代理人：A 做 P01–P04，B 做 P05–P08。

## 7. 場景卡（初稿；標「階段 0 後填」的數字等模擬跑完再填）

數字一律取自 `utils.pam`（下稱 `P`）：`N = P.screen_numbers()`；畫面上的每個數字在 `check_math()` 裡 assert。

### P01 會呼吸的粒子（`P01BreathingParticles`）
1. 問題字幕：「細胞幾乎不移動，組織卻能傳出收縮波——只靠『變大變小』就夠嗎？」標題「會呼吸的粒子」。
2. 一顆粒子：半徑隨 $\theta$ 脹縮，顏色走相位色環；旁邊的色輪上有一根指針以 $\omega$ 旋轉。寫出式 (2)；$\lambda=0.2$（放大示意）時最小半徑是最大的 0.667 倍、面積 0.444 倍。
3. 先猜再揭曉：$\rho_0=1.4$ 的一盒粒子（暫定 $\sigma_0=0.45$），大家同時長到最大時 $\varphi=\rho_0\pi\sigma_0^2=0.891$，六角最密堆積是 0.907——差一點就塞不下（階段 0 定案 $\sigma_0$ 後更新）。式 (4)。
4. 論文的實際振幅小得多：$\lambda=0.05$ 時 $\varphi/\langle\varphi\rangle$ 只在 0.901–1.101 間；所以之後的整片畫面「看顏色，不看大小」。
5. 收束：「每顆粒子是一個小時鐘，指針決定它的大小。」

### P02 兩條規則：推開與對齊（`P02TwoRules`）
1. 問題：「兩個會脹縮的鄰居碰在一起，會發生什麼？」
2. 式 (3) 拆積木：先只有 $\omega$；加同步 $\varepsilon\sin(\theta_i-\theta_j)$：兩顆從相差 120° 開始對齊，$\varepsilon=1$ 時 $t=0.5$ 剩 65.0°、$t=1$ 剩 26.4°（色輪上兩根指針靠攏）。
3. 式 (1)：$a_{ij}=|\mathbf r_i-\mathbf r_j|/(\sigma_i+\sigma_j)$，$U(a)=U_0(a^{-12}-2a^{-6})$（$a<1$）的圖；$a<1$ 才有作用，同步的範圍也是 $a<1$。
4. 排斥回饋 $\mu_\theta\partial_{\theta_i}U$：兩顆緊貼，脹大中相位變慢、縮小中變快（$\dot\theta$ 的小曲線與 $\omega$ 的水平線對照；數值階段 0 後填）。
5. 七顆一朵：七顆一起示範兩條規則同時作用；加上噪音 $\sqrt{2D_\theta}\eta$。收束：「同步要大家一致，排斥不讓大家同時變大——這就是拔河。」

### P03 擠不下（`P03Quadrature`）
1. 問題：「如果大家同步，整盒粒子會一起脹一起縮——擠得住嗎？」
2. 整片同步態（$\varepsilon=10$、$\rho_0=1.4$，對應 Fig. 3 的取樣點）：上面粒子畫面，下面 $\varphi(t)$（`HYDRO`）與 $\nu(t)$（`DRIVE`）兩條曲線，游標同步移動。
3. 跑步機的比喻：$\varphi$ **正在變大**時 $\nu<1$、**正在變小**時 $\nu>1$（$\nu-1\propto-\partial_\theta\varphi$；2026-11-17 更正，原寫「$\varphi$ 高時」是錯的）；量出的相位差（階段 0 後填；導讀用 $K/\omega=0.2$ 算出 $\nu$ 最低到 $\varphi$ 最高是一圈的 0.282）。式 (6)。
4. 同一點的波態：振幅變小（兩態的 $\varphi$、$\nu$ 振幅並排，階段 0 後填）——相位錯開讓大家不必同時變大。
5. 收束：「波是一種集體的讓步：鄰居錯開一點，大家就都能繼續轉。」

### P04 卡住（`P04Washboard`）
1. 問題：「再擠一點，粒子會不會乾脆不轉了？」
2. 搓衣板：$\dot\theta=\omega-K\cos\theta$；珠子在傾斜的波浪曲線上。$K=0.6,0.9,0.99$ 時週期 7.854、14.415、44.54（自由轉 6.283）——快卡住時越轉越慢。
3. $K\ge\omega$：卡在 $\cos\theta^*=\omega/K$、$\sin\theta^*<0$，正想長大卻被擠住；論文的 $U_\text{eff}=(\partial_\varphi U)\varphi$、傾斜 $-\omega\sum_i\theta_i$。
4. 加噪音：珠子偶爾被踢過一個凹槽（短暫的 cycling）；整片畫面上一些粒子在轉、一些卡住（$\rho_0=1.8$ 附近，階段 0 後填）。
5. 收束：「卡住和轉動的邊界，幾乎只看密度，不太看同步。」（論文：$\varepsilon_{b,3}$ 幾乎不依賴 $\varepsilon$）

### P05 序參數與相圖（`P05PhaseDiagram`）
1. 問題：「怎麼用一個數字分辨『大家同步』和『到處是波』？」
2. 式 (5)：$r=\frac1N|\sum e^{\mathrm i\theta_j}|$；色輪上的箭頭相加：全同步 $r=1$，均勻散開 $r\approx0$，一條波 $r$ 也接近 0——但局部是有序的。
3. 走一條路：$\varepsilon=10$，$\rho_0$ 從 0.8 到 1.9，小視窗顯示粒子畫面，數字顯示 $\langle r\rangle$、$\langle\nu\rangle$（階段 0 後填）。
4. 本系列自己的相圖（掃描點，§0 #2），標出三條邊界的位置；對照論文 Fig. 2(a)：cycling 有序 $\rho_0\lesssim1.5$、arrested $\rho_0\gtrsim1.8$、中間大 $\varepsilon$ 是波。
5. $P(r)$：$\rho_0=1.3$ 雙峰（不連續、有遲滯）、$\rho_0=0.8$ 單峰（連續）（階段 0 能做到才放）。收束：「兩塊有序區，被波隔開。」

### P06 形變波（`P06Waves`）
1. 問題：「沒有化學反應，波從哪裡來？」
2. 四種波各 15–20 秒全螢幕：平面、螺旋、圓形、缺陷紊流（參數與初值階段 0 後填；刻意設的初值要寫在字幕）。波的傳播方向和驅動 $\omega$ 一致。
3. 拉近螺旋中心：沿一圈數相位，繞一圈多了 $2\pi$（拓撲荷 +1）；紊流裡缺陷成對出生、成對湮滅（缺陷數隨時間的曲線，階段 0 後填）。
4. 拉近七顆一朵：七個相位在色輪上錯開，不再擠成一根指針。
5. 收束：「波是同步與排斥拔河的和局。」

### P07 流體力學（`P07Hydrodynamics`）
1. 問題：「上萬顆粒子，能不能只用一個場來描述？」
2. 粗粒化 $A(\mathbf r,t)=\sum_je^{\mathrm i\theta_j}\delta(\mathbf r-\mathbf r_j)$：局部的色輪箭頭相加成一根箭頭；式 (7) 逐項上色（線性增長、驅動 $\mathrm i\omega$、擴散、飽和、$c$ 項、噪音）。
3. 規範對稱：把所有相位一起轉 $\Phi$，同步不變，但重疊會變——$c$ 項打破 $A\to Ae^{\mathrm i\Phi}$。
4. 均勻解：$R^2=\alpha/g_r$、$\dot\psi=\Omega-cF(\psi)$——又是搓衣板（和 P04 並排）。三條線：$\bar\varepsilon\rho_0=2D_\theta$（有序）、$\bar\varepsilon\rho_0=6D_\theta$（CW↔CCW，$c=0$）、arrest 區；核對例 $R^2=1,\Omega=1$；$R^2=0.75,\Omega=-1$。
5. 自己畫的流體相圖（D、CW、CCW、A 四區，$c=c_0\rho_0^n$，參數本系列自訂，階段 0 後填）；對照 Fig. 4(a)。收束：「微觀的搓衣板，在流體裡又出現一次。」

### P08 雜訊下的流體（`P08NoisyHydro`）
1. 問題：「均勻態明明線性穩定，圖樣怎麼還會出現？」
2. 一句解釋：擴散係數是實數，沒有 Benjamin–Feir 失穩；圖樣靠雜訊加非線性。
3. 二維擬譜模擬（CW 和 A 之間的一點，階段 0 後填）：左 $|A|$、右 $\psi$，缺陷不停生滅；論文說流體版只有會動的缺陷，沒有不動的螺旋——密度起伏（流體裡忽略了）可能是關鍵。
4. 並排 P06 的粒子缺陷紊流。
5. Discussion：把相位當成化學反應的座標、$\omega$ 是單分子反應；$\bar\varepsilon=c=0$ 時式 (7) 是線性的；心臟的螺旋波與纖維性顫動。收束：「只要會脹縮、會同步、會互相推，就能有波。」

## 8. 製作規則（代理人必讀；定稿時補齊，先沿用 kac 計畫 §4）

- ManimGL 1.7.2，繼承 `combkit.draw.scene_base.ChuScene`；`construct` 只呼叫模組層級函式；開頭 `self.show_header("…")`＋`check_math()`。
- 不用 `Surface`／`Sphere`／`TrueDot`／`GlowDot`／`DotCloud`／`frame.reorient`；Tex 不用 `\!`、`\;`、`\:`。
- 粒子畫面一律用 `PD.clip(...)`／`PD.hydro_clip(...)` 做成的 mp4（快取在 `codes\data\clips\`），場景用 `PD.video(path)`（ManimGL 的 `VideoMobject`）播：`self.play(vid.animate_set_time(vid.get_duration()), run_time=…, rate_func=linear)`；靜止畫面用 `PD.still(...)`。數據來源 `codes\data\prod\`、`codes\data\p05\`（§10.2–10.3 有每組數據的設定與結果）。場景裡不跑大模擬。（2026-11-18 改：原本打算用 FrameFlip 疊幾百張圖，太吃記憶體。）
- 畫面上的數字取自 `utils.pam`（解析小例子）或 `codes\data\` 的 npz（模擬結果），在 `check_math()` 裡 assert；§7 裡「階段 0 後填」的數字見 §10.1–10.3。`P.screen_numbers()` 沒有寫，不要用。
- 數據是本系列自訂參數的模擬，和論文的數字不同時字幕要照實說（§10.2–10.3 列了哪些地方不同）。
- 自查用 combkit 的 `tools/render_check.py`，同一時間只跑一個；不要 commit。
- **字幕一律用 `PV.say(self, ...)`（配音，§13），不直接呼叫 `self.say`**；要讓動畫配著語音播就 `wait=False`，再 `PV.wait_voice(self)`。
- **音效照 §11 配**：`from utils import pam_sound as PS`，在對應的 `self.play` 之前 `PS.cue(...)`；音效只用 `PS.SFX` 裡的 key，不自己找檔案。
  事件要對準畫面上「發生的那一刻」（用 `PS.at_progress` 或模擬的時刻），不是對準 play 的開頭。

## 9. 檔名與分工

| 代號 | 檔名 | 類別 | 代理人 |
|---|---|---|---|
| P01 | `p01_breathing.py` | `P01BreathingParticles` | A |
| P02 | `p02_two_rules.py` | `P02TwoRules` | A |
| P03 | `p03_quadrature.py` | `P03Quadrature` | A |
| P04 | `p04_washboard.py` | `P04Washboard` | A |
| P05 | `p05_phase_diagram.py` | `P05PhaseDiagram` | B |
| P06 | `p06_waves.py` | `P06Waves` | B |
| P07 | `p07_hydrodynamics.py` | `P07Hydrodynamics` | B |
| P08 | `p08_noisy_hydro.py` | `P08NoisyHydro` | B |

## 10. 階段 0：可行性試算（確認本計畫後第一件事）

1. 寫 `pam.py` 的整片模擬（numba），暴力法核對力；量每步時間（$N=1000$、4000、16000）。
2. 定參數：$\sigma_0$、$\lambda$、$U_0$、$\mu$、$\mu_\theta$、$D$、$D_\theta$、$\omega$、時間步長；目標是在 $\varepsilon=10$ 附近、$\rho_0$ 從 0.8 到 1.9 依序看到 cycling 同步 → 波 → arrested。
3. 試出四種波（必要時用設計過的初值）、缺陷紊流；量 $\varphi$–$\nu$ 的相位差。
4. 流體：定 $D_\theta$、$\omega$、$\lambda$、$c_0$、$n$，畫出四區相圖；擬譜模擬跑出缺陷紊流。
5. 回報：參數表、每支模擬的時間、四種波的截圖、P05 掃描的估計時間 → 填 §7 的「階段 0 後填」。

### 10.1 階段 0 結果（2026-11-17；截圖在 `notes\stage0\`，原始資料在 `codes\data\stage0\`，程式 `codes\sims\stage0_*.py`）

**粒子模擬的參數（本系列自訂，寫在 `pam.Params` 預設值；用 `pam.params(ρ0, ε)` 取）**

| 參數 | 值 | 為什麼 |
|---|---|---|
| $\sigma_0$ | 0.45 | $\rho_0\pi\sigma_0^2=0.9$ 落在 $\rho_0\approx1.4$（接近最密堆積 0.907） |
| $\lambda$ | 0.05 | 從 Fig. 3(a) 的 $\varphi$ 振幅推得；本系列同步態量到 $\varphi$ 振幅 7.5%（論文約 10%） |
| $U_0$、$\mu$ | 1、0.1 | $\mu=1$ 時高密度排斥太硬，$dt=10^{-3}$ 會發散 |
| $\mu_\theta$ | 0.7 | 1.5 時 $\rho_0=1.6$ 就卡住；0.7 讓卡住落在 $\rho_0\approx1.9$ |
| $D$ | 0.05 | $D=0$ 時低密度的粒子碰不到彼此、完全不同步（$\langle r\rangle=0.03$）；0.05 時 $\rho_0=0.8$ 的 $\langle r\rangle=0.84$ |
| $D_\theta$、$\omega$ | 0.1、1 | |
| $dt$ | $2\times10^{-3}$（$\rho_0\ge1.65$ 用 $10^{-3}$） | 2e-3、1e-3、5e-4 的平均量一致；$\rho_0=1.7$ 用 2e-3 會發散 |

**$\varepsilon=10$ 沿 $\rho_0$ 的三種態（$N=4000$、40 圈，隨機初值）**：$\rho_0=1.6$ 同步轉動（$\langle r\rangle=0.99$、$\langle\nu\rangle=0.79$）→
1.7 波（0.77、0.31）→ 1.8 卡住的背景裡有波（0.73、0.26）→ 1.9 卡住（1.00、0.00）。論文：同步 $\rho_0<1.5$、卡住 $\rho_0>1.8$；本系列的同步區延伸到 1.6。

**四種波**
- 平面波：設 $\theta=4\pi x/L$ 的初值，$\rho_0=1.7$ 維持 40 圈（`w7_sheet.png`），$\langle\nu\rangle=0.66$，**比同密度的均勻態（0.31）高**——正是論文說的「波讓大家能繼續轉」。
- 缺陷紊流：$N=16000$ 隨機初值自己長出來，$\rho_0=1.6$（$\mu_\theta=1$，`w4`）、1.7（`w5`）都有多個會動的螺旋缺陷，成對生滅。
- 卡住背景裡的波帶，兩端各一個缺陷（論文 Fig. 1(d) 的描述）：$\rho_0=1.8$、$N=16000$（`w6_sheet.png`）。
- 同心圓：$N=4000$、$\rho_0=1.6$、$\mu_\theta=1$ 時自己出現週期性脈動的同心圓（`s7_16.png`）；刻意設的同心圓初值（$\rho_0=1.55$）會退化成全域同步。
- ~~還沒得到~~ 不動的螺旋（論文 Fig. 1(b)）：階段 0 的 `w2` 兩個缺陷互相靠近；**2026-11-18 正式數據已得到**——$N=16000$、$\rho_0=1.6$ 設一對 ±1，40 圈兩個缺陷都停在原位（見 §10.3）。

**$\varphi$ 與 $\nu$（P03）**：同步態（$\rho_0=1.4$–1.6）的週期 7.9–9.7（自由轉 6.28，被擠得變慢）；$\nu$ 落後 $\varphi$ 約 **106°**（基頻；論文說相差 $\pi/2$）；
$\varphi$ 振幅 7.5%、$\nu$ 振幅約 0.5（論文約 0.2）。

**和論文不同的地方（要在字幕或導讀說明）**：波態的 $\langle\nu\rangle$ 只有 0.3–0.66，論文說除了卡住區 $\langle\nu\rangle\approx1$；本系列的波多半是「卡住的寬帶＋快速移動的窄波前」。

**速度**（每步，20 執行緒）：$N=1000$ 136 μs、4000 385 μs、16000 1374 μs。$dt=2\times10^{-3}$ 時一圈 3142 步 → 0.4、1.2、4.3 秒；$dt=10^{-3}$ 加倍。
實例：$N=16000$、40 圈、$dt=10^{-3}$ 約 7 分鐘。**P05 掃描估計**：$\rho_0$ 9 點 × $\varepsilon$ 7 點 = 63 點，$N=4000$、40 圈，背景約 2 小時（$N=1000$ 只要 30 分鐘，但小盒子長不出波）。

**流體（式 (7)）**：$D_\theta=1$、$\omega=2$、$\lambda=0.05$、$c=0.0025\rho_0^{20}$ 時四區相圖和 Fig. 4(a) 幾乎一樣（`h5_map.png`）；分類已和直接積分式 (7) 核對。
加噪音（$D=10$、噪音倍數 0.3）：隨機初值的缺陷互相湮滅，最後剩一對一直旋轉的螺旋（`h5_run_*.png`，到 $t=300$ 都是 2 個）。
**論文的「缺陷不停生滅」沒有重現**：試過 $D=1$–10、噪音 0.3–2、$\lambda=0.05$–0.5、CCW 與 A 交界兩側；$D=1$、噪音 1 時有 14 個缺陷，但整片是網格尺度的雜訊。

**畫面時間**：同步態一圈 7.9–9.7 個模擬時間單位；要對上 84 BPM 的兩拍（1.4286 秒），每幕的換算是「畫面秒 = 模擬時間 × 1.4286 / 該態的週期」。
粒子畫面：`codes\utils\pam_raster.py`（Pillow，720×720 一幀 0.1 秒；自訂的 6 錨點 OKLab 循環色環）。

### 10.2 P05 相圖掃描（2026-11-18；`codes\sims\p05_scan.py`，圖 `notes\stage0\p05_map.png`、72 張最後一幀 `p05_sheet.png`）

格點 $\rho_0$ = 0.8 1.0 1.2 1.4 1.5 1.6 1.7 1.8 1.9 × $\varepsilon$ = 1 2 3 5 8 10 14 20（72 點），$N=4000$，隨機相位起跑 40 圈，統計後半段；共約 1.9 小時。
數據 `codes\data\p05\`（`scan.txt` 原始、`scan_cls.txt` 新分類＋缺陷對數、每點 npz；$\varepsilon=10$ 那列另存最後 2 圈的幀，給 P05「走一條路」）。

**分類**（本系列自己的判準，看過 72 張截圖後定）：C 同步轉動 22 點、A 卡住 13 點、W 圖樣／波 20 點、K 都在轉但沒對齊 17 點。
K 是低密度（$\rho_0\le1.2$）的「粗化中的同步區塊＋渦旋」，$\langle\nu\rangle\approx1$——不是波；最初的判準把它算成波，已改。

**和論文 Fig. 2(a) 對照**
- 三塊區域和兩條邊界的走向都對：$\varepsilon_{b,1}$ 隨 $\rho_0$ 減小（$\rho_0=1.0$ 要 $\varepsilon\ge14$、1.2 要 $\ge5$）；$\varepsilon_{b,2}$ 隨 $\rho_0$ 增大（小 $\varepsilon$ 時 1.4 起就有圖樣，大 $\varepsilon$ 時同步轉動撐到 1.6）；$\varepsilon_{b,3}\approx1.8$，幾乎不看 $\varepsilon$。
- 位置不同：本系列整體往高密度移約 0.2（論文的同步轉動只到 1.5，波在 1.4–1.8）；$\varepsilon_{b,1}$ 比論文高很多（論文 $\rho_0=0.8$ 時約 4，本系列到 20 都還沒對齊）。低密度可能是 40 圈還沒粗化完（$D=0.05$ 很小、粒子少碰面），不一定是真的邊界——字幕要說「40 圈內」。
- 新發現：小 $\varepsilon$（1–3）、$\rho_0=1.6$–1.7 有最漂亮的螺旋與缺陷紊流（$\varepsilon=1$、$\rho_0=1.7$ 有 7 對缺陷）；論文說波在大 $\varepsilon$。$\rho_0=1.8$、$\varepsilon=5$–10 是卡住背景裡的波帶，兩端各一個缺陷（Fig. 1(d)）。
- Var($\nu$)：同步轉動區越靠近 $\varepsilon_{b,2}$ 越大（$\rho_0=1.6$ 達 0.16），進入波區就掉下來——對應 Fig. 3(c) 的「在相界附近突變」。

**P05「走一條路」（$\varepsilon=10$）**：0.8 K（$r$ 0.48）→ 1.0 K（0.75）→ 1.2–1.6 C（0.97–0.99，$\nu$ 0.97→0.77）→ 1.7 W（0.77，$\nu$ 0.31）→ 1.8 W 波帶（0.72，0.26）→ 1.9 A（1.00，0）。

### 10.3 場景用的正式數據（2026-11-18；`codes\sims\production.py`，數據 `codes\data\prod\`，截圖 `notes\stage0\prod_*.png`）

數據 443 MB，不進 git，**要保留**（使用者 2026-11-18：「以後數據有用」）。粒子工作存「前段每 1/4 圈一幀＋最後 dense 圈每圈 24 幀」，場景用 FrameFlip 換幀（相位可在兩幀間內插）。共跑約 45 分鐘。

| 工作 | 設定 | 結果 | 給哪幕 |
|---|---|---|---|
| `p03_sync` | $\rho_0=1.4$、$\varepsilon=10$、$N=4000$、隨機 | $\langle r\rangle=0.989$、$\langle\nu\rangle=0.919$；$\varphi$ 相對振幅 **9.8%**（論文約 10%）、$\nu$ 振幅 0.35 | P01-3、P03 |
| `p03_plane` | 同上、平面波初值（2 個波長） | 40 圈穩定；$\langle r\rangle=0.13$、$\langle\nu\rangle=0.931$；$\varphi$ 振幅只有 **0.2%**、$\nu$ 振幅 0.014 | P03-4（同一點的兩態對照） |
| `p06_plane` | $\rho_0=1.7$、$N=4000$、平面波初值、60 圈 | 0 個缺陷；$\langle\nu\rangle=0.665$ | P06 |
| `p06_spiral` | $\rho_0=1.6$、$N=16000$、一對 ±1、40 圈 | **兩個缺陷 40 圈不動**、不停放出螺旋波（Fig. 1(b)） | P06 |
| `p06_target` | $\rho_0=1.6$、$\mu_\theta=1$、$N=4000$、隨機 | 缺陷消失後成同心圓狀、週期性脹縮；$\langle\nu\rangle=0.48$ | P06 |
| `p06_turb` | $\rho_0=1.7$、$N=16000$、隨機、60 圈 | 5 圈內從 385 對降到 5–9 對，之後 5 對為主，缺陷一直在動 | P06、P08-4 |
| `p06_band` | $\rho_0=1.8$、$N=16000$、隨機、60 圈 | 卡住背景裡一條波帶、兩端各一個缺陷，約每 6.5 圈出現一次（$r$、$\nu$ 跟著起伏） | P04-4、P06 |
| `hyst_rho1.30` | $N=4000$、$\varepsilon$ 0→15 再 15→0，每個 $\varepsilon$ 15 圈、狀態接續 | 上行 $\varepsilon=1$、2 時 $\langle r\rangle$ 0.45、0.77；下行 0.89、0.94——**有遲滯**（同論文 Fig. 2(b)） | P05-5 |
| `hyst_rho0.80` | 同上 | 上行到 $\varepsilon=15$ 只到 0.68，下行一直 0.9 左右——遲滯很大；論文說 0.8 是連續、無遲滯。多半是低密度粗化太慢（同 §10.2） | P05-5（要說明） |
| `p07_map` | 流體均勻態 241×241（$\omega=2$、$c=0.0025\rho_0^{20}$） | D 12%、CW 17%、CCW 34%、A 37% | P07-5 |
| `p08_hydro` | $\rho_0=1.38$、$\bar\varepsilon=8$、$D=10$、噪音 0.3、$t=300$、每 0.25 一幀 | 缺陷數 5592 →（$t=10$）4 →（$t\ge25$）2，之後一對一直旋轉 | P08 |

**階段 0 的三個問題，現況**
1. 不動的螺旋：已得到（上表 `p06_spiral`）。
2. 缺陷不停生滅：粒子紊流裡缺陷一直在動，但對數幾乎不變（5 對為主，偶爾 6–9）；流體版最後只剩一對。論文說的「成對生成、湮滅」只在最初幾圈看得到——字幕照實說。
3. 波態 $\langle\nu\rangle$ 偏低（0.15–0.67）：沒有改變；同一密度的平面波比均勻態高（1.7：0.665 vs 0.31），這一點和論文的精神一致。

## 11. 音效（2026-11-17 使用者要求：有音效、和動畫完美配合）

**音效庫**：taira-komori.net 的免費音效，本機 `C:\MyFortran\workspall\downweb104\files_2026-10-20\taira-komori.net\sound_os2`（1948 個檔；walkart 有聲版用的同一個庫）。
原檔與處理過的 wav（`codes\data\sfx\`）都不進 git。

**程式**：`codes\utils\pam_sound.py`（`PS`）。挑好的 28 個音效登記在 `PS.SFX`（key → 來源、擷取段、音量、用途）；自動切掉開頭的靜音（對齊才準）、統一音量
（事件音峰值 −11／−15 dBFS，鋪底平均 −34 dBFS）。用 ManimGL 內建的 `scene.add_sound` 放在場景時間上，所以改 run_time、連續播放 `PamDemo` 都對得上。
- `PS.cue(self, key, at=秒)`：這次 play 開始後 `at` 秒響；`PS.at_progress(run_time, rate_func, s)` 算「動畫進度到 s 的時刻」。
- `PS.beats(self, t0, period, n)`、`PS.phase_hits(ts, θ)`：**心跳對齊脈動**——粒子每長到最大（$\theta\equiv\pi/2$）一聲撲通。
- `PS.cue_series`：一串點陸續出現時限速（最多 16 聲、間隔 ≥ 0.15 秒、越後越輕）；`PS.bed(self, key, duration)`：鋪底剛好 duration 秒、頭尾淡入淡出。
- 試聽：`python -X utf8 utils\pam_sound.py --preview`（在 `codes\`）→ `codes\data\sfx\_preview.wav`（81 秒）＋`_preview.txt` 對照表；自我測試 `--check`。
- 環境變數 `PAM_SFX=0` 關掉全部音效。

**核心點子：用耳朵聽序參數。** 心跳聲就是 $\theta\equiv\pi/2$ 的時刻：
同步時全部粒子一起撲通（響而整齊）；相位錯開時撲通散成一片（P02 先聽到兩聲錯開、同步後合成一聲）；波態時整體的 $\varphi$ 幾乎不擺，心跳變輕；卡住時心跳停。

**每幕共用**：標題 `title`、開場問題 `question`、式子寫完 `eq`（單項亮起 `term`）、核對相等 `correct`、鏡頭拉近 `zoom`、收束字幕 `close`。下表只列各幕特有的。

| 幕・步驟 | 畫面事件 | 音效（對齊的時刻） |
|---|---|---|
| P01-2 | 一顆粒子脹縮、色輪指針轉 | `beats`：每次長到最大一聲 `beat`；第一圈加 `inflate`（脹大的那半圈） |
| P01-3 | 一盒粒子同時長到最大，「塞得下嗎？」→ 揭曉 0.891 | 長到最大時 `squeeze`；數字出現 `reveal` |
| P01-4 | $\lambda=0.05$ 的整片：大小幾乎不變 | 心跳降 6 dB（「看顏色，不看大小」） |
| P02-2 | 兩顆相差 120° 對齊 | 兩顆各自 `phase_hits` 的 `beat`（一開始一前一後兩聲，越來越近）；相差 < 10° 時 `sync` |
| P02-3 | $U(a)$ 的圖，$a<1$ 區塊亮起 | `term` |
| P02-4 | 兩顆碰到、脹得慢縮得快 | 碰到（$a=1$）的瞬間 `bump`（`at_progress`）；被推開 `spring` |
| P02-5 | 七顆一朵、加噪音 | 七顆各自的 `beat`（`phase_hits`，−6 dB）；噪音出現 `noise` |
| P03-2 | 同步態：$\varphi$ 與 $\nu$ 兩條曲線＋游標 | $\varphi$ 每次到最大一聲 `beat`（模擬的時刻）；游標每走一拍 `tick` |
| P03-4 | 同一點的波態：振幅變小 | `beat` 降到 −10 dB 而且散開（聽得出「不再一起擠」） |
| P04-2 | 搓衣板上的珠子，$K=0.6,0.9,0.99$ | 珠子每滾過一個凹槽一聲 `tick`：間隔 7.854 → 14.415 → 44.54（換成畫面秒數）——聽得到越轉越慢 |
| P04-3 | $K\ge\omega$ 卡住 | 停下的瞬間 `stuck`，之後沒有 tick |
| P04-4 | 噪音把珠子踢過凹槽；整片裡有的轉有的卡 | 每次被踢過 `noise` |
| P05-2 | 色輪箭頭相加成 $r$ | 每根箭頭 `dot`（`cue_series`）；合成那一根 `merge` |
| P05-3 | 沿 $\rho_0$ 走一條路 | `bed("scan")` 整段；同步段有整齊的 `beat`、波段散、卡住段沒有心跳 |
| P05-4 | 相圖的點陸續出現、三條邊界 | 點 `dot`（`cue_series`）；每塊區域填色 `region` |
| P06-2 | 四種波各 15–20 秒 | `bed("wave_bed")` 鋪滿整幕；每種波出現 `wave` |
| P06-3 | 繞螺旋中心一圈、缺陷生滅 | 繞完一圈 `wind`；缺陷成對出生／湮滅 `defect`（模擬的時刻，`cue_series`） |
| P06-4 | 拉近七顆一朵 | `zoom`；七顆錯開的 `beat`（−8 dB） |
| P07-2 | 粗粒化：箭頭相加 | `dot` 一串，合成 `merge` |
| P07-3 | 所有相位一起轉 $\Phi$ | `rotate`（轉的那段）；重疊變化處 `bump` |
| P07-4 | $\Omega$ 變號 CW → CCW；又是搓衣板 | 變號瞬間 `flip`；搓衣板並排時用 P04 的 `tick` 節奏 |
| P07-5 | 流體相圖四區 | 每區填色 `region` |
| P08-3 | 二維擬譜模擬，缺陷生滅 | `bed("hydro_bed")`；缺陷生滅 `defect`（限速） |
| P08-5 | 心臟、纖維性顫動 | 先規律的 `beat`，再不規則的 `beat`（隨機間隔，固定種子），最後 `close` |

**音量原則**：同一時刻最多三個事件音；鋪底只在整片模擬的段落出現；收束字幕前 1 秒內不放其他事件音，讓 `close` 單獨響。
**音效庫的條款**：照 walkart 的做法，只混進影片，原檔不重新散布（所以不進 git、不打包進 combkit）；條款以 taira-komori.net 網站為準（本機未另存）。

## 12. 背景音樂（2026-11-17 使用者要求；提示詞在 `notes\music_prompts.md`）

- 使用者用 Suno 或 Gemini 生成：M0 片頭片尾、M1（P01–P02）、M2（P03–P04）、M3（P05–P06）、M4（P07–P08）；存 `codes\data\music\M0–M4.mp3`（不進 git）。
- **速度一律 84 BPM**：一拍 0.714 秒。**畫面上同步態的脈動週期定為兩拍 = 1.4286 秒**（和音效的心跳間隔 1.40 秒、音樂拍子三者對齊）；
  階段 0 定 $\omega$ 時，把模擬時間換成畫面秒數的比例選成讓同步態一圈剛好 1.4286 秒（P01、P02、P03 的 `beats` 就用這個 period）。
- **音樂在 render 之後才混**（不寫進場景）：換音樂不必重 render。之後寫 `codes\music.py`（ffmpeg）：
  1. 量每首的實際 BPM 與第一拍位置（起音偵測＋自相關；librosa 沒裝，用 numpy 做），差 84 超過 2 就報錯請使用者重生成；
  2. 依幕剪段、循環時交叉淡化、頭尾淡入淡出，第一拍對齊每幕的第一次 `beat`；
  3. 音效出現時音樂自動壓低（ffmpeg `sidechaincompress`，以影片原本的音效軌為觸發），整體再 `loudnorm`；
  4. 輸出 `codes\renders\music\<場景>.mp4`（影像直接複製，原本只有音效的版本保留不覆寫）。
- 音樂的音量比音效低：音樂平均約 −28 dBFS，音效出現時再壓 6 dB。

## 13. 配音（2026-11-17 使用者要求：每句字幕用 edge-tts 配音）

- **程式**：`codes\utils\pam_voice.py`（`PV`）。edge-tts 裝在獨立的 conda 環境 `tts`（不進 base）；合成要連網，結果快取在 `codes\data\voice\`（不進 git），render 時不需要網路。
- **聲音**：`zh-TW-HsiaoChenNeural`（台灣女聲；**使用者 2026-11-17 試聽後選定**），速度 −5%；備選 `zh-TW-HsiaoYuNeural`（女）、`zh-TW-YunJheNeural`（男）。改 `PV.VOICE` 一處即可。
- **字幕就是講稿**：`PV.say(self, "中文", "$數學$", ...)` 會把數學自動轉成念法（希臘字母用英文名：theta、omega、epsilon、rho、phi…；分數「N 分之 1」；`=` 念「等於」）；
  轉不了就報錯，用 `speak="..."` 指定念法。字幕的字和念的字可以不同（字幕精簡、念的口語）。
- **時間怎麼配**：
  1. 下一句字幕出現前，一定等上一句念完再留 0.35 秒（`PV.PAD`），不會兩句疊在一起；
  2. `wait=True`（預設）：念完才往下；`wait=False`：接著的動畫在念的時候播，之後 `PV.wait_voice(self)`；
  3. 安排動畫長度可先問 `PV.say_len(...)`（念這句要幾秒），讓重點畫面剛好落在說到那個詞的時候。
- **長度**：試念計畫裡 19 句問題、收束與式子，平均每句 4.06 秒；每句字幕 ≤ 30 字 → 最長約 7 秒。每幕 20–25 句，光是念就約 1.5 分鐘，**每幕會從約 2 分鐘變成約 2.5–3 分鐘**。
- **音量**：語音峰值 −3 dBFS；音效峰值 −11／−15；音樂在最下面，語音或音效出現時自動壓低（§12 的 sidechain 以整條原音軌觸發，語音也算）。
- **試聽**：在 `codes\` 執行 `python -X utf8 utils\pam_voice.py --demo` → `codes\data\voice\_demo.wav`（三種聲音念同一句＋19 句）與 `_demo.txt`；自我測試 `--check`。
- `PAM_VOICE=0` 關掉配音（字幕照常，不念、不等）。
