"""把阿財公司「恭喜發財映画 HOORAY PICTURES」的 Logo 描成向量，產生網站的標誌與圖示。

原檔 tools/brand-src/hooray-pictures-logo.png 是 YouTube 頻道「胡瑞財導演」頭像的原始上傳檔
（1755×1760 PNG，已裁掉最底下一列匯出時多出的白線）。圖是平塗的三色：紅、墨、墨綠。

描圖用 potrace（Inkscape「描繪點陣圖」用的同一套演算法，這裡用 Python 版 potracer）：
  1. 每個像素拆成三色的混合比例（反鋸齒的邊緣是兩色混合），得到「墨＋墨綠」與「墨綠」的覆蓋率。
  2. 以 50% 為界二值化，potrace 再把像素邊界擬合成平滑的貝茲曲線（參數用 potrace 預設值）。
  3. 墨色層畫「墨 ∪ 墨綠」，墨綠層疊在上面，兩層交界不會透出紅色細縫。
  用 Chrome 渲染回原尺寸比對，非反鋸齒像素只有約 0.04% 不同。

輸出：
  assets/img/logo.svg       完整 Logo：原圖構圖、紅底、含 HOORAY PICTURES
  assets/img/logo-ink.svg   完整 Logo 的單色版（只有墨色、透明底）：聯絡區的浮水印
  assets/img/seal.svg       紅色圓 + 圓圈 + 財：頁首、頁尾等 90px 以下的位置。
                            HOORAY PICTURES 縮到這麼小只剩一道細線，所以拿掉
  favicon.svg               同 seal.svg
  favicon-32.png、apple-touch-icon.png  從原圖直接縮小，不經過描圖

  python tools/trace_logo.py
"""
from pathlib import Path

import cv2
import numpy as np
import potrace
import potrace.potrace as _pt
from PIL import Image
from scipy import ndimage

_opti_penalty = _pt.opti_penalty


def _safe_opti_penalty(*args):
    """potracer 在曲線很彎時會對負數開根號而報錯；C 版 potrace 在同一處得到 NaN，結果是放棄合併這段曲線。這裡照 C 版處理。"""
    try:
        return _opti_penalty(*args)
    except ValueError:
        return 1


_pt.opti_penalty = _safe_opti_penalty

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tools" / "brand-src" / "hooray-pictures-logo.png"
IMG = ROOT / "assets" / "img"
RED, INK, GREEN = (231, 26, 44), (8, 4, 4), (21, 67, 36)
HEX = lambda c: "#%02x%02x%02x" % c  # noqa: E731
UP = 1          # 描圖前放大倍數。放大 2 倍反而曲線段變多、檔案大 2.5 倍，精度幾乎一樣
OPTTOL = 0.2    # potrace 合併曲線的容許誤差（預設 0.2）
ALPHAMAX = 1.0  # potrace 轉角門檻（預設 1.0）
MARGIN = 1.07   # 小標誌的紅色圓比圓圈外緣大 7%


def coverage(rgb):
    """每個像素看成紅、墨、墨綠的混合，回傳三色比例（最小平方解，比例總和 = 1）。"""
    A = np.vstack([np.array([RED, INK, GREEN], float).T, np.full((1, 3), 100.0)])
    b = np.vstack([rgb.reshape(-1, 3).T.astype(float), np.full((1, rgb.shape[0] * rgb.shape[1]), 100.0)])
    w = (np.linalg.pinv(A) @ b).T.clip(0, None)
    w /= w.sum(axis=1, keepdims=True)
    return w.reshape(*rgb.shape[:2], 3)


def analyse():
    """讀原圖，分出：外圈和圈裡的「財」（keep）、圈外的 HOORAY PICTURES（text），以及外圈的外接圓。"""
    rgb = np.asarray(Image.open(SRC).convert("RGB"))
    w = coverage(rgb)
    dark, green = 1 - w[..., 0], w[..., 2]
    m = dark > 0.5
    lab, n = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    ring = 1 + int(np.argmax(sizes))
    disk = ndimage.binary_fill_holes(lab == ring)
    inside = np.zeros(n + 1, bool)
    for i, (cy, cx) in enumerate(ndimage.center_of_mass(m, lab, range(1, n + 1)), 1):
        inside[i] = disk[int(round(cy)), int(round(cx))]
    keep = inside[lab] & m
    text = m & ~keep
    ys, xs = np.nonzero(lab == ring)
    (cx, cy), r = cv2.minEnclosingCircle(np.stack([xs, ys], 1).astype(np.float32))
    return dict(rgb=rgb, dark=dark, green=green, keep=keep, text=text, circle=(cx, cy, r))


def num(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def trace(mask):
    """布林陣列（True = 上色）→ SVG path 的 d。

    座標用原圖像素的整數（誤差半個像素，縮到網頁上的尺寸看不出來），用相對座標，
    同一個指令連續出現時省略字母，負號本身就能分隔數字：都是為了讓檔案小。"""
    bm = potrace.Bitmap(~mask)  # potracer 會先把輸入反相，所以傳「背景 = True」
    P = lambda q: (round(q.x / UP), round(q.y / UP))  # noqa: E731
    out, last = [], ""

    def emit(cmd, nums):
        nonlocal last
        s = "" if cmd == last else cmd
        for i, v in enumerate(nums):
            s += str(v) if (v < 0 or (i == 0 and cmd != last)) else " " + str(v)
        out.append(s)
        last = cmd

    for c in bm.trace(turdsize=2, alphamax=ALPHAMAX, opticurve=True, opttolerance=OPTTOL):
        cur = P(c.start_point)
        out.append(f"M{cur[0]} {cur[1]}")
        last = "M"
        for s in c.segments:
            pts = [P(s.c), P(s.end_point)] if s.is_corner else [P(s.c1), P(s.c2), P(s.end_point)]
            if s.is_corner:
                emit("l", [pts[0][0] - cur[0], pts[0][1] - cur[1], pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]])
            else:
                emit("c", [v for q in pts for v in (q[0] - cur[0], q[1] - cur[1])])
            cur = pts[-1]
        out.append("z")
        last = "z"
    return "".join(out)


def layers(a, region):
    """在 region（原圖大小的布林陣列）範圍內，描出「墨 ∪ 墨綠」與「墨綠」兩層。"""
    reg = np.asarray(Image.fromarray(ndimage.binary_dilation(region, iterations=3)).resize(
        (region.shape[1] * UP, region.shape[0] * UP), Image.NEAREST))
    big = lambda f: np.asarray(Image.fromarray(f.astype(np.float32)).resize(  # noqa: E731
        (f.shape[1] * UP, f.shape[0] * UP), Image.BICUBIC))
    dark, green = big(a["dark"]), big(a["green"])
    union = (dark > 0.5) & reg
    greenm = union & (green > dark - green)  # 墨綠比墨多的地方
    return trace(union), trace(greenm)


def svg(viewbox, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}" role="img" aria-label="{label}">'
            f'{body}</svg>\n')


def mark_image(a, px, square=False):
    """小尺寸圖示直接從原圖縮小：去掉圈外字樣，裁成紅色圓（square=True 則是紅色方形，給 iOS 主畫面圖示）。"""
    rgb = a["rgb"].copy()
    rgb[ndimage.binary_dilation(a["text"], iterations=4)] = RED
    cx, cy, r = a["circle"]
    R = r * (MARGIN + (0.1 if square else 0))
    im = Image.fromarray(rgb).crop((round(cx - R), round(cy - R), round(cx + R), round(cy + R)))
    S = px * 4
    im = im.resize((S, S), Image.LANCZOS).convert("RGBA")
    if not square:
        mask = Image.new("L", (S, S), 0)
        from PIL import ImageDraw
        ImageDraw.Draw(mask).ellipse((0, 0, S - 1, S - 1), fill=255)
        im.putalpha(mask)
    return im.resize((px, px), Image.LANCZOS)


def main():
    a = analyse()
    H, W = a["dark"].shape
    cx, cy, r = a["circle"]
    label = "恭喜發財映画 Hooray Pictures"

    ink_all, green_all = layers(a, a["keep"] | a["text"])
    (IMG / "logo.svg").write_text(svg(
        f"0 0 {W} {H}",
        f'<rect width="{W}" height="{H}" fill="{HEX(RED)}"/>'
        f'<path fill="{HEX(INK)}" d="{ink_all}"/><path fill="{HEX(GREEN)}" d="{green_all}"/>', label), encoding="utf-8")

    ys, xs = np.nonzero(a["dark"] > 0.5)
    pad = 12
    x0, y0, x1, y1 = xs.min() - pad, ys.min() - pad, xs.max() + 1 + pad, ys.max() + 1 + pad
    (IMG / "logo-ink.svg").write_text(svg(
        f"{x0} {y0} {x1 - x0} {y1 - y0}", f'<path fill="{HEX(INK)}" d="{ink_all}"/>', label), encoding="utf-8")

    ink_mark, green_mark = layers(a, a["keep"])
    R = r * MARGIN
    seal = svg(f"{num(cx - R)} {num(cy - R)} {num(2 * R)} {num(2 * R)}",
               f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(R)}" fill="{HEX(RED)}"/>'
               f'<path fill="{HEX(INK)}" d="{ink_mark}"/><path fill="{HEX(GREEN)}" d="{green_mark}"/>', label)
    (IMG / "seal.svg").write_text(seal, encoding="utf-8")
    (ROOT / "favicon.svg").write_text(seal, encoding="utf-8")

    mark_image(a, 32).save(ROOT / "favicon-32.png", optimize=True)
    mark_image(a, 180, square=True).convert("RGB").save(ROOT / "apple-touch-icon.png", optimize=True)
    for f in ("logo.svg", "logo-ink.svg", "seal.svg"):
        print(f, (IMG / f).stat().st_size, "bytes")
    print("circle", tuple(round(v, 1) for v in a["circle"]), "| text px", int(a["text"].sum()))


if __name__ == "__main__":
    main()
