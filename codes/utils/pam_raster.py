"""
pam_raster.py —— 把粒子畫成點陣圖（numpy＋Pillow，不用 manim）；之後場景用 combkit ds_draw.FrameFlip 換幀。

    from utils import pam_raster as PR
    img = PR.particles(x, y, theta, L, sigma, size=720)     # Pillow RGBA 影像
    rgb = PR.phase_rgb(theta)                                 # 相位 → 顏色（循環色環「脈動」）

色環：6 個錨點在 OKLab 裡內插（亮度相近），和論文的色環不同；背景 #12151C。
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

BG = (0x12, 0x15, 0x1C)
# 循環色環的錨點（θ = 0, π/3, …）：琥珀、珊瑚、洋紅、紫、藍、青綠
ANCHORS = ["#F2B640", "#FF6B5A", "#D8509E", "#8A6BE0", "#3E8EDB", "#3EC8B4"]


def _hex(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def _to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])


def _oklab(rgb):
    lms = _to_lin(rgb) @ _M1.T
    return np.cbrt(lms) @ _M2.T


def _from_oklab(lab):
    lms = (lab @ np.linalg.inv(_M2).T) ** 3
    return _to_srgb(lms @ np.linalg.inv(_M1).T)


_LAB = np.array([_oklab(_hex(h)) for h in ANCHORS])


def phase_rgb(theta):
    """θ（任意實數）→ sRGB（0–1），形狀 (..., 3)。"""
    t = np.mod(np.asarray(theta, float), 2 * np.pi) / (2 * np.pi) * len(ANCHORS)
    i = np.floor(t).astype(int) % len(ANCHORS)
    f = (t - np.floor(t))[..., None]
    lab = (1 - f) * _LAB[i] + f * _LAB[(i + 1) % len(ANCHORS)]
    return _from_oklab(lab)


def particles(x, y, theta, L, sigma, size=720, ss=2, bg=BG, alpha_bg=255, crop=None):
    """畫粒子：每顆一個實心圓（半徑 = σ(θ)），顏色 = 相位。ss 倍超取樣後縮小（反鋸齒）。
    crop = (x0, y0, w)：只畫盒子裡的一個正方形窗口（拉近用）。週期邊界：靠邊的粒子在對側也畫。"""
    x0, y0, w = crop if crop is not None else (0.0, 0.0, L)
    S = size * ss
    k = S / w
    img = Image.new("RGBA", (S, S), bg + (alpha_bg,))
    dr = ImageDraw.Draw(img)
    col = (phase_rgb(theta) * 255).astype(np.uint8)
    for sx in (-L, 0.0, L):
        for sy in (-L, 0.0, L):
            px = (x + sx - x0) * k
            py = S - (y + sy - y0) * k
            rr = sigma * k
            m = (px > -rr) & (px < S + rr) & (py > -rr) & (py < S + rr)
            for X, Y, R, C in zip(px[m], py[m], rr[m], col[m]):
                dr.ellipse((X - R, Y - R, X + R, Y + R), fill=(int(C[0]), int(C[1]), int(C[2]), 255))
    return img.resize((size, size), Image.LANCZOS) if ss > 1 else img


def color_wheel(size=200):
    """相位色輪（圖例）。"""
    yy, xx = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]
    rgb = phase_rgb(np.arctan2(-yy, xx))
    r = np.hypot(xx, yy)
    a = ((r < 1) & (r > 0.55)).astype(float)
    out = np.concatenate([rgb, a[..., None]], -1)
    return Image.fromarray((out * 255).astype(np.uint8), "RGBA")
