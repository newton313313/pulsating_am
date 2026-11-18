"""
music_analyze.py —— 量 codes\\data\\music\\src\\ 每首的長度、BPM（起音自相關）、響度、亮度、低頻比例、音量起伏（在 codes\\ 執行）

    python -X utf8 sims\\music_analyze.py      → 印出表格；codes\\data\\music\\analysis.json、analysis.png（每首的音量包絡與頻譜）
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
SRC = HERE / "data" / "music" / "src"
SR = 22050


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def bpm(x):
    """起音強度（頻譜通量）的自相關 → 50–160 BPM 的最佳週期；回傳 (bpm, 信心)。"""
    hop, n = 512, 2048
    frames = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
    S = np.abs(np.fft.rfft(frames, axis=1))
    S = np.log1p(S)
    flux = np.maximum(np.diff(S, axis=0), 0).sum(1)
    flux = flux - np.convolve(flux, np.ones(16) / 16, "same")
    flux = np.maximum(flux, 0)
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    fps = SR / hop
    lags = np.arange(len(ac)) / fps
    m = (lags > 60 / 160) & (lags < 60 / 50)
    i = np.argmax(ac[m])
    lag = lags[m][i]
    conf = ac[m][i] / ac[0]
    return 60 / lag, float(conf), flux, fps


def main():
    rows = {}
    for f in sorted(SRC.glob("*.mp3")):
        x = load(f)
        dur = len(x) / SR
        c = np.concatenate([[0.0], np.cumsum(x * x)])                 # 1 秒窗的 RMS，每 0.5 秒一點（累加和，O(N)）
        idx = np.arange(0, len(x) - SR, SR // 2)
        rms = np.sqrt((c[idx + SR] - c[idx]) / SR)
        db = 20 * np.log10(rms + 1e-9)
        spec = np.abs(np.fft.rfft(x[: SR * 60] if dur > 60 else x))
        fr = np.fft.rfftfreq(min(len(x), SR * 60), 1 / SR)
        cent = float((fr * spec).sum() / spec.sum())
        low = float(spec[fr < 150].sum() / spec.sum())
        mid = float(spec[(fr > 300) & (fr < 4000)].sum() / spec.sum())
        b, conf, _, _ = bpm(x)
        lead = float(np.argmax(np.abs(x) > 0.01) / SR)
        rows[f.stem] = dict(dur=round(dur, 1), bpm=round(b, 1), bpm_conf=round(conf, 3),
                            mean_db=round(float(20 * np.log10(np.sqrt((x * x).mean()) + 1e-9)), 1),
                            peak_db=round(float(20 * np.log10(np.abs(x).max() + 1e-9)), 1),
                            loud_range=round(float(np.percentile(db, 95) - np.percentile(db, 10)), 1),
                            centroid=round(cent), low=round(low, 3), mid=round(mid, 3), lead_silence=round(lead, 2),
                            env=[round(float(v), 1) for v in db[::4]])
        r = rows[f.stem]
        print(f"{f.stem:24s} {r['dur']:6.1f}s  BPM {r['bpm']:6.1f}({r['bpm_conf']:.2f})  mean {r['mean_db']:6.1f}  "
              f"peak {r['peak_db']:5.1f}  range {r['loud_range']:4.1f}  cent {r['centroid']:5d}  low {r['low']:.2f}  "
              f"mid {r['mid']:.2f}  lead {r['lead_silence']}", flush=True)
    (HERE / "data" / "music" / "analysis.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(len(rows), 1, figsize=(10, 1.1 * len(rows)), dpi=90, sharex=True)
    for ax, (k, r) in zip(axs, rows.items()):
        t = np.arange(len(r["env"])) * 2.0
        ax.plot(t, r["env"], lw=0.8)
        ax.set_ylim(-60, 0)
        ax.text(1, -12, f"{k}  {r['bpm']} BPM", fontsize=7)
        ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(HERE / "data" / "music" / "analysis.png")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
