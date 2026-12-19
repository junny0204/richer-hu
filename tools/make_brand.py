"""產生品牌素材：毛筆名字「胡瑞財」、社群分享圖（OG）。

名字的字形來自真正的書法字型「李羽菲行草 Bold」（CC BY-ND 4.0，另明文允許用於商業與非商業成品），
這裡只把字排出來並輸出成 SVG／JPG 成品，不含字型檔本身。
Logo（印章、favicon）是阿財公司的正式 Logo，由 tools/trace_logo.py 產生；OG 圖裡的 Logo 也從那裡取。

  python tools/make_brand.py --font LeeYuFeiXingCao-Bold.ttf --serif NotoSerifTC-VF.ttf --hero assets/img/richer-hero.jpg
"""
import argparse
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))  # 用 python -I 執行時也找得到同資料夾的 trace_logo
import trace_logo  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "assets" / "img"
PAPER = "#f3ece1"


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

    brush = lambda size: ImageFont.truetype(a.font, size)  # noqa: E731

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
    st = trace_logo.mark_image(trace_logo.analyse(), 96)  # 公司 Logo（圓圈 + 財），從原圖縮小
    og.paste(st, (76, 496), st)
    og.save(IMG / "og.jpg", quality=88)
    print("ok", (IMG / "name.svg").stat().st_size, (IMG / "og.jpg").stat().st_size)


if __name__ == "__main__":
    main()
