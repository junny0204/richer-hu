"""把網站實際用到的字從原始字型挑出來，做成小的 woff2 放在 assets/fonts/，並改寫 style.css 開頭的 @font-face。

  python tools/build.py          # 先產生 HTML
  python tools/subset_fonts.py   # 再依 HTML 子集化字型

做法和 glyphhanger、字蛛（font-spider）相同：用瀏覽器打開每一頁（桌機與手機寬度），
記下每段文字實際套用的字型、字重、樣式，每個組合只保留用到的字；燈箱裡由 JavaScript 填入的
標題、說明、版本名稱也一併算進去。中文字型一套數 MB，用 Google Fonts 的分片載入時，
一頁要下載三、四 MB；子集化後整站只剩幾百 KB，而且各頁共用、會被快取。

文案改了（出現新的字）就要重跑；沒重跑的話，缺的字會用訪客電腦的系統字型顯示，不會變成方塊。

需要：pip install playwright fonttools brotli，python -m playwright install chromium

原始字型放在 tools/fonts-src/（太大，不進 git），都取自 Google Fonts 的官方庫
https://github.com/google/fonts/tree/main/ofl ：
  notosanstc/NotoSansTC[wght].ttf        notoseriftc/NotoSerifTC[wght].ttf
  jetbrainsmono/JetBrainsMono[wght].ttf
  instrumentserif/InstrumentSerif-Regular.ttf、InstrumentSerif-Italic.ttf
四套字型都是 SIL Open Font License 1.1，授權全文在 assets/fonts/OFL-*.txt。
"""
import hashlib
import http.server
import io
import re
import sys
import threading
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tools" / "fonts-src"
OUT = ROOT / "assets" / "fonts"
CSS = ROOT / "assets" / "css" / "style.css"
sys.path.insert(0, str(ROOT / "tools"))
from build import BASE  # noqa: E402

PREFIX = urlparse(BASE).path  # /richer-hu/
PAGES = ["", "works/", "about/", "en/", "404.html"]
VIEWPORTS = [dict(viewport={"width": 1440, "height": 900}),
             dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=3)]

SOURCES = {  # 字型名稱 → {樣式: 原始檔}
    "Noto Sans TC": {"normal": "NotoSansTC[wght].ttf"},
    "Noto Serif TC": {"normal": "NotoSerifTC[wght].ttf"},
    "JetBrains Mono": {"normal": "JetBrainsMono[wght].ttf"},
    "Instrument Serif": {"normal": "InstrumentSerif-Regular.ttf", "italic": "InstrumentSerif-Italic.ttf"},
}
# 拉丁字型沒有的字（中文）在 style.css 的字型堆疊裡交給下一套，子集也要照這個順序分配
FALLBACK = {"JetBrains Mono": "Noto Sans TC", "Instrument Serif": "Noto Serif TC"}
ALWAYS = "".join(chr(c) for c in range(0x20, 0x7F)) + "「」『』（），。、：；！？…—・〈〉《》｜％＋"
FEATURES = subset.Options().layout_features + ["palt", "halt", "vpal", "vhal", "kern"]

COLLECT = r"""() => {
  const out = {};
  const keyOf = (cs) => cs.fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '') + '|' + cs.fontWeight + '|' + cs.fontStyle;
  const add = (cs, text) => {
    if (!text) return;
    if (cs.textTransform === 'uppercase') text += text.toUpperCase();
    if (cs.textTransform === 'lowercase') text += text.toLowerCase();
    const k = keyOf(cs); out[k] = (out[k] || '') + text;
  };
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode());) {
    const el = n.parentElement;
    if (el && !el.closest('script, style, noscript, template')) add(getComputedStyle(el), n.data);
  }
  for (const el of document.body.querySelectorAll('*')) {
    for (const pe of ['::before', '::after']) {
      const cs = getComputedStyle(el, pe), c = cs.content;
      if (c && c.startsWith('"')) for (const m of c.matchAll(/"((?:[^"\\]|\\.)*)"/g)) add(cs, m[1]);
    }
    if (el.tagName === 'Q') { const cs = getComputedStyle(el); add(cs, cs.quotes.replace(/["\s]/g, '')); }
    if (el.placeholder) add(getComputedStyle(el), el.placeholder);
  }
  // 燈箱：標題、說明、版本按鈕由 JavaScript 填入，用暫時的元素量它們的樣式
  const lb = document.getElementById('lightbox');
  if (lb) {
    const styleOf = (sel, tag, cls) => {
      const parent = lb.querySelector(sel) || lb, e = document.createElement(tag);
      if (cls) e.className = cls;
      parent.appendChild(e);
      const cs = getComputedStyle(e);
      const r = { fontFamily: cs.fontFamily, fontWeight: cs.fontWeight, fontStyle: cs.fontStyle, textTransform: cs.textTransform };
      e.remove(); return r;
    };
    const all = (a) => [...document.querySelectorAll('[' + a + ']')].map((e) => e.getAttribute(a)).join('');
    add(styleOf('.lightbox__info > div', 'h2', 'lightbox__title'), all('data-title'));
    add(styleOf('.lightbox__info > div', 'p', 'lightbox__meta'), all('data-meta'));
    add(styleOf('.lightbox__info > div', 'p', 'lightbox__note'), all('data-note'));
    const labels = [...document.querySelectorAll('[data-versions]')].map((e) =>
      JSON.parse(e.dataset.versions).map((v) => v.label).join('') + (e.dataset.mainLabel || '')).join('');
    add(styleOf('.chips', 'button', 'chip'), labels);
  }
  return out;
}"""


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def translate_path(self, path):
        if path.startswith(PREFIX):
            path = "/" + path[len(PREFIX):]
        return super().translate_path(path)

    def log_message(self, *a):
        pass


def collect():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}{PREFIX}"
    faces = defaultdict(set)
    try:
        with sync_playwright() as p:
            try:
                b = p.chromium.launch()
            except Exception:  # 沒裝 Playwright 的 Chromium 時改用電腦上的 Chrome
                b = p.chromium.launch(channel="chrome")
            for vp in VIEWPORTS:
                ctx = b.new_context(**vp)
                pg = ctx.new_page()
                for page in PAGES:
                    pg.goto(base + page, wait_until="load")
                    for k, text in pg.evaluate(COLLECT).items():
                        fam, w, st = k.split("|")
                        faces[(fam, int(float(w)), "italic" if st.startswith(("italic", "oblique")) else "normal")] |= set(text)
                ctx.close()
            b.close()
    finally:
        srv.shutdown()
    return faces


def cmap(path, cache={}):
    if path not in cache:
        cache[path] = set(TTFont(path, lazy=True).getBestCmap())
    return cache[path]


def assign(faces):
    """把每個（字型、字重、樣式）用到的字分給實際會畫出它的那套字型。"""
    out = defaultdict(set)
    for (fam, w, st), chars in faces.items():
        if fam not in SOURCES:
            print(f"  略過 {fam} {w} {st}（不是網站字型）：{''.join(sorted(chars))[:40]}")
            continue
        if st not in SOURCES[fam]:  # 沒有斜體的字型併入正體，由瀏覽器自動傾斜（和 Google Fonts 時一樣）
            st = "normal"
        src = SRC / SOURCES[fam][st]
        have = cmap(src)
        chars = {c for c in chars if not c.isspace()} | set(ALWAYS)
        mine = {c for c in chars if ord(c) in have}
        out[(fam, w, st)] |= mine
        rest = chars - mine - set(ALWAYS)
        if rest and fam in FALLBACK:
            out[(FALLBACK[fam], w, "normal")] |= rest | set(ALWAYS)
    return out


def make(fam, w, st, chars):
    src = SRC / SOURCES[fam][st]
    font = TTFont(src, lazy=False)
    opts = subset.Options()
    opts.layout_features = FEATURES
    opts.name_IDs = ["*"]          # 保留著作權與授權資訊（OFL 要求）
    opts.name_languages = ["*"]
    opts.hinting = False
    opts.notdef_outline = True
    opts.drop_tables += ["DSIG"]
    s = subset.Subsetter(opts)
    s.populate(unicodes=[ord(c) for c in chars])
    s.subset(font)  # 先子集再定字重：反過來做 fontTools 會在 gvar 出錯，也慢得多
    if "fvar" in font:
        ax = next(a for a in font["fvar"].axes if a.axisTag == "wght")
        font = instancer.instantiateVariableFont(font, {"wght": max(ax.minValue, min(ax.maxValue, w))})
    font.flavor = "woff2"
    # 存檔時 fontTools 預設把 head.modified 改成現在時間，每次產生的檔案（和檔名雜湊）都會不同；
    # 固定成原始字型的時間，用字沒變就產生一模一樣的檔案，訪客的快取不會白白失效
    font.recalcTimestamp = False
    font["head"].modified = TTFont(src, lazy=True)["head"].modified
    buf = io.BytesIO()
    font.save(buf)
    data = buf.getvalue()
    slug = re.sub(r"[^a-z0-9]+", "-", fam.lower()).strip("-")
    name = f"{slug}-{w}{'-italic' if st == 'italic' else ''}.{hashlib.sha1(data).hexdigest()[:8]}.woff2"
    (OUT / name).write_bytes(data)
    have = cmap(src)
    used = sorted(ord(c) for c in chars if ord(c) in have)
    return name, len(data), len(used), used


def ranges(cps):
    out, start, prev = [], None, None
    for c in cps + [None]:
        if start is not None and (c is None or c != prev + 1):
            out.append(f"U+{start:X}" if start == prev else f"U+{start:X}-{prev:X}")
            start = None
        if c is not None and start is None:
            start = c
        prev = c
    return ", ".join(out)


def main():
    missing = [f for v in SOURCES.values() for f in v.values() if not (SRC / f).exists()]
    if missing:
        sys.exit(f"找不到原始字型：{missing}\n請依本檔開頭說明下載到 {SRC}")
    faces = assign(collect())
    OUT.mkdir(parents=True, exist_ok=True)
    old = set(OUT.glob("*.woff2"))
    rules, total = [], 0
    for (fam, w, st), chars in sorted(faces.items()):
        name, size, n, used = make(fam, w, st, chars)
        total += size
        old.discard(OUT / name)
        # 拉丁字型加上 unicode-range，瀏覽器碰到中文時不必先下載它才知道沒有這個字
        ur = f"; unicode-range: {ranges(used)}" if fam in FALLBACK else ""
        rules.append(f'@font-face {{ font-family: "{fam}"; font-style: {st}; font-weight: {w}; font-display: swap; '
                     f'src: url("../fonts/{name}") format("woff2"){ur}; }}')
        print(f"  {fam:16s} {w} {st:6s} {n:5d} 字  {size / 1024:6.1f} KB  {name}")
    for f in old:
        f.unlink()
    block = ("/* ==fonts== 以下由 tools/subset_fonts.py 產生，請勿手改；字型為 SIL OFL 1.1，見 assets/fonts/OFL-*.txt */\n"
             + "\n".join(rules) + "\n/* ==fonts:end== */\n")
    css = CSS.read_text(encoding="utf-8")
    if "/* ==fonts==" in css:
        css = re.sub(r"/\* ==fonts== .*?/\* ==fonts:end== \*/\n", lambda m: block, css, flags=re.S)
    else:
        head_end = css.index("*/") + 3  # 放在檔案開頭的說明註解之後
        css = css[:head_end] + block + css[head_end:]
    CSS.write_text(css, encoding="utf-8")
    print(f"共 {len(rules)} 個字型檔、{total / 1024:.0f} KB；已更新 {CSS.relative_to(ROOT)}，刪除舊檔 {len(old)} 個")
    # style.css 改了，重新產生網頁，讓 style.css?v= 換成新的雜湊，訪客才不會拿到快取裡的舊樣式
    import build
    build.main()


if __name__ == "__main__":
    main()
