"""產生品牌素材：印章「財」、毛筆名字「胡瑞財」、favicon、社群分享圖（OG）。

字形來自真正的書法字型「李羽菲行草 Bold」（CC BY-ND 4.0，另明文允許用於商業與非商業成品），
這裡只把字排出來並輸出成 SVG／PNG 成品，不含字型檔本身。

  python tools/make_brand.py --font LeeYuFeiXingCao-Bold.ttf --serif NotoSerifTC-VF.ttf --hero assets/img/richer-hero.jpg
"""
import argparse
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "assets" / "img"
RED, INK, PAPER = "#e0392e", "#120e0c", "#f3ece1"


def glyph(gs, cmap, ch, scale, dx, dy):
    """字形輪廓 → SVG path，縮放後放到 (dx, dy)，回傳 path 與寬高。"""
    g = gs[cmap[ord(ch)]]
    bp = BoundsPen(gs)
    g.draw(bp)
    x0, y0, x1, y1 = bp.bounds
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    g.draw(TransformPen(pen, (scale, 0, 0, -scale, dx - x0 * scale, dy + y1 * scale)))
    return pen.getCommands(), (x1 - x0) * scale, (y1 - y0) * scale


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", required=True)
    ap.add_argument("--serif", required=True)
    ap.add_argument("--hero", default=str(IMG / "richer-hero.jpg"))
    a = ap.parse_args()
    f = TTFont(a.font, lazy=True)
    gs, cmap = f.getGlyphSet(), f.getBestCmap()

    # 印章：紅色圓 + 墨色「財」，微微傾斜像手蓋的
    d, w, h = glyph(gs, cmap, "財", 0.0236, 0, 0)
    seal = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="財">'
            f'<circle cx="50" cy="50" r="50" fill="{RED}"/>'
            f'<g transform="rotate(-6 50 50) translate({(100 - w) / 2:.1f} {(100 - h) / 2 + 1:.1f})">'
            f'<path fill="{INK}" d="{d}"/></g></svg>')
    (IMG / "seal.svg").write_text(seal, encoding="utf-8")
    (ROOT / "favicon.svg").write_text(seal, encoding="utf-8")

    # 名字：橫排「胡瑞財」，字距收緊一點，基線依字形底部對齊
    paths, x, hmax = [], 0, 0
    for i, ch in enumerate("胡瑞財"):
        dd, ww, hh = glyph(gs, cmap, ch, 0.1, x, 0)
        paths.append(dd)
        x += ww + 18
        hmax = max(hmax, hh)
    name = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x - 18:.0f} {hmax:.0f}" role="img" aria-label="胡瑞財">'
            f'<path fill="{PAPER}" d="{" ".join(paths)}"/></svg>')
    (IMG / "name.svg").write_text(name, encoding="utf-8")

    # favicon PNG：直接用字型排字
    brush = lambda size: ImageFont.truetype(a.font, size)
    for px, out in ((32, ROOT / "favicon-32.png"), (180, ROOT / "apple-touch-icon.png"), (512, IMG / "icon-512.png")):
        S = px * 4
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.ellipse((0, 0, S - 1, S - 1), fill=RED)
        lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((S / 2, S / 2 + S * 0.01), "財", font=brush(int(S * 0.72)), fill=INK, anchor="mm")
        im.alpha_composite(lay.rotate(6, resample=Image.BICUBIC, center=(S / 2, S / 2)))
        im.resize((px, px), Image.LANCZOS).save(out)

    # OG 分享圖 1200×630
    W, H = 1200, 630
    og = Image.new("RGB", (W, H), (12, 11, 10))
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((700, 40, 1260, 600), fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    og.paste(Image.new("RGB", (W, H), (150, 30, 24)), (0, 0), glow)
    hero = Image.open(a.hero).convert("RGB")
    hh = H
    hw = round(hero.width * hh / hero.height)
    hero = hero.resize((hw, hh), Image.LANCZOS)
    mask = Image.new("L", (hw, hh), 255)
    md = ImageDraw.Draw(mask)
    fade = 300
    for i in range(fade):  # 左緣淡出，避免看出人像照片的邊界
        md.line([(i, 0), (i, hh)], fill=int(255 * (i / fade) ** 1.6))
    og.paste(hero, (W - hw, 0), mask)
    dr = ImageDraw.Draw(og)
    dr.text((72, 250), "胡瑞財", font=brush(168), fill=PAPER, anchor="ls")
    serif = ImageFont.truetype(a.serif, 40)
    try:
        serif.set_variation_by_name("Bold")
    except Exception:
        pass
    small = ImageFont.truetype(a.serif, 26)
    dr.text((76, 330), "Richer Hu ・ 導演", font=serif, fill=PAPER)
    dr.text((78, 396), "MV ・ 品牌廣告 ・ 短片", font=small, fill=(200, 190, 178))
    dr.text((78, 438), "恭喜發財映画 HOORAY PICTURES", font=small, fill=(200, 190, 178))
    sd = 92
    st = Image.new("RGBA", (sd * 4, sd * 4), (0, 0, 0, 0))
    sdr = ImageDraw.Draw(st)
    sdr.ellipse((0, 0, sd * 4 - 1, sd * 4 - 1), fill=RED)
    lay = Image.new("RGBA", st.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((sd * 2, sd * 2 + 4), "財", font=brush(int(sd * 4 * 0.72)), fill=INK, anchor="mm")
    st.alpha_composite(lay.rotate(6, resample=Image.BICUBIC, center=(sd * 2, sd * 2)))
    st = st.resize((sd, sd), Image.LANCZOS)
    og.paste(st, (78, 500), st)
    og.save(IMG / "og.jpg", quality=88)
    print("ok", (IMG / "seal.svg").stat().st_size, (IMG / "name.svg").stat().st_size)


if __name__ == "__main__":
    main()
