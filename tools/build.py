"""產生網站的靜態 HTML：首頁、作品、關於、英文頁、404、sitemap。

  python tools/build.py

作品資料在 data/works.json（由 tools/build_data.py 從 YouTube 播放清單中繼資料整理），
文案在本檔的 CONTENT 區。所有連結都是相對路徑，放在 GitHub Pages 子路徑底下也能用。

標題類文字用 Google 的 BudouX 依詞組斷行（pip install budoux），避免「夜生／活」這種拆法；
不允許外站播放的影片清單在 data/noembed.json（tools/check_embed.py 產生）。
"""
import html
import json
import re
from datetime import date
from pathlib import Path

try:
    import budoux
except ImportError:  # pragma: no cover
    raise SystemExit("需要 BudouX 做中文斷行：pip install budoux")

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://junny0204.github.io/richer-hu/"
WORKS = json.loads((ROOT / "data" / "works.json").read_text(encoding="utf-8"))
YEAR_FIX = {"ELad7LYiuMo": 2022,  # INF 2022 SS 概念影片，2024 年才上傳到 YouTube
            # 中華汽車三支由公司頻道在 2025-02-07 一次補傳，年份依維基百科
            "X-JoyOdaV4I": 2020, "7uc40x-m0lQ": 2022, "cpicZqEpI7Q": 2022}
for _w in WORKS:
    _w["year"] = YEAR_FIX.get(_w["id"], _w["year"])
W = {w["id"]: w for w in WORKS}
_NOEMBED_FILE = ROOT / "data" / "noembed.json"
NOEMBED = set(json.loads(_NOEMBED_FILE.read_text(encoding="utf-8"))) if _NOEMBED_FILE.exists() else set()
TODAY = date.today().isoformat()
TOTAL_VIEWS = sum(w["views"] for w in WORKS)
E = html.escape

IG = "https://www.instagram.com/hooray_richer/"
THREADS = "https://www.threads.com/@hooray_richer"
YT_LIST = "https://www.youtube.com/playlist?list=PLAjamVOSbwTV3yYBs1bAeBeNCo58SQiRI"
VIMEO = "https://vimeo.com/hooraypictures"
MAIL = "hooraypicturesltd@gmail.com"  # 恭喜發財映画業務信箱，公開於 linktr.ee/hooraypictures
LINKTREE = "https://linktr.ee/hooraypictures"
# 城市遊牧影展座談紀錄：原網站目前 SSL 錯誤（526）打不開，改連網頁封存
URBANNOMAD = ("https://web.archive.org/web/20260809130757/http://urbannomad.tw/"
              "%E3%80%90%E5%BA%A7%E8%AB%87%E7%B4%80%E9%8C%84%E3%80%91%E7%95%B6%E9%9F%B3%E6%A8%82%E9%81%87%E4%B8%8A%E5%BD%B1%E5%83%8F/")

CAT = {"mv": "MV", "ad": "品牌廣告", "game": "遊戲廣告", "film": "短片・微電影", "other": "其他"}
CAT_SHORT = {"mv": "MV", "ad": "廣告", "game": "遊戲廣告", "film": "短片", "other": "其他"}
CAT_EN = {"mv": "Music Video", "ad": "Commercial", "game": "Game Ad", "film": "Short Film", "other": "Other"}

ICON = {
    "play": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15l13-7.5z"/></svg>',
    "arrow": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M4 12h15M13 6l6 6-6 6"/></svg>',
    "ext": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.3" cy="6.7" r=".9" fill="currentColor"/></svg>',
    "close": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M5 5l14 14M19 5 5 19"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>',
    "mail": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="m4 7 8 6 8-6"/></svg>',
    "yt": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="2.5" y="5.5" width="19" height="13" rx="3.5"/><path d="M10 9.2v5.6l4.8-2.8z" fill="currentColor"/></svg>',
}


# ---------------------------------------------------------------- 工具
def views_zh(n):
    if n >= 100_000_000:
        return f"{n / 100_000_000:.1f} 億".replace(".0 ", " ")
    if n >= 10_000:
        return f"{round(n / 10_000):,} 萬"
    return f"{n:,}"


def views_en(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 1_000:
        return f"{round(n / 1_000)}K"
    return str(n)


def attr(s):
    return E(str(s), quote=True)


# ---------------------------------------------------------------- 中文斷行
_BX = budoux.load_default_traditional_chinese_parser()
# BudouX 不認得人名、品牌、校名，會拆成「中／租控股」「廣／電研究所」「恭喜發／財映画」，這些詞不拆
KEEP = ["胡瑞財", "阿財", "恭喜發財映画", "世新大學", "廣電研究所", "中國文化大學", "新聞系", "藝術創作碩士", "臺南",
        "東京國際短片影展", "布宜諾斯艾利斯國際影展", "時報廣告金像獎", "廣告金像獎", "金投賞", "創意獎", "城市遊牧影展",
        "金穗獎", "金片子", "百萬首獎", "自行車新文化基金會", "交通部", "左左右右", "小蜜蜂", "導演筆記", "中租控股",
        "中華汽車", "格上租車", "大菱利", "微電影", "最佳導演", "最佳劇情短片", "最佳短片", "音樂錄影帶", "演唱會",
        "台新法人金融", "碧桂園", "恆隆行", "護脊椅", "夢幻誅仙", "高雄電影獎", "台北電影節", "國際學生金獅獎",
        "公視人生劇展", "總舖師", "糯米糰", "湖南衛視", "幻樂之城", "金曲獎", "特別貢獻獎", "林煌坤", "觀看逾",
        # 繁中模型切錯的一般詞（逐句檢查全站斷點後補上）
        "說故事的人", "得獎", "一首", "兒歌", "逃走", "來得及", "順其自然", "觀看", "累計", "品牌", "主題曲", "說走就走",
        "左轉右轉停下來", "律動椅", "定義", "奢華", "少女", "燉雞湯", "江湖", "情歌", "為時已晚", "叫做", "念念不忘",
        "正式", "超展開", "觀摩", "金勳章", "特別獎", "人物", "專訪", "微勢力", "我繼續", "愛上", "第一集", "第三名", "開放"]
# 斷行禁則：開括號不留在行尾，收尾的括號、標點、間隔號、分隔線「｜」不放在行首
NO_END = set("「『（〈《【〔［｛“‘([{")
NO_START = set("」』）〉》】〕］｝”’)]}，。、；：！？,.;:!?%％・…—－ー｜")


def _keep_spans(text):
    names = KEEP + [w["a"] for w in WORKS] + MARQUEE + [c for _, cs in CLIENTS for c in cs]
    spans = []
    for k in set(names):
        if len(k) < 2:
            continue
        start = 0
        while (i := text.find(k, start)) >= 0:
            spans.append((i, i + len(k)))
            start = i + 1
    # 十二個字以內的書名、引號內文字整段不拆：〈帶我去找夜生活〉〈愛在夏天－盛夏之約〉
    spans += [m.span() for m in re.finditer(r"[〈《「『][^〈《「『〉》」』]{1,12}[〉》」』]", text)]
    return spans


def bx(text):
    """依 BudouX 詞組在可斷行處加 <wbr>，配合 CSS 的 word-break: keep-all 使用。回傳已跳脫的 HTML。"""
    if not text or not re.search(r"[\u3400-\u9fff]", text):
        return E(text or "")
    cuts, pos = [], 0
    for p in _BX.parse(text)[:-1]:
        pos += len(p)
        cuts.append(pos)
    spans = _keep_spans(text)

    def ok(c):
        a, b = text[c - 1], text[c]
        return (0 < c < len(text) and not any(x < c < y for x, y in spans)
                and a not in NO_END and b not in NO_START and not a.isspace() and not b.isspace()  # 空白本來就能斷
                and not (a.isascii() and a.isalnum() and b.isascii() and b.isalnum()))  # 英文單字、數字不拆：WORLD、WAY
    # 「品牌｜標題」：斷在分隔線之後，不要斷在之前
    cuts = sorted({c + 1 if text[c] == "｜" else c for c in cuts})
    cuts = [c for c in cuts if ok(c)]
    parts, prev = [], 0
    for c in cuts:
        parts.append(E(text[prev:c]))
        prev = c
    parts.append(E(text[prev:]))
    return "<wbr>".join(parts)


def label_en(s):
    """版本名稱的英文：15 秒 → 15s。"""
    m = re.fullmatch(r"(\d+) 秒版?(?:（(\d)）)?", s)
    if m:
        return f"{m[1]}s" + (f" ({m[2]})" if m[2] else "")
    return {"完整版": "Full", "正片": "Main", "MV 版": "MV", "微電影版": "Short film", "導演版": "Director's cut",
            "戲劇版": "Drama cut"}.get(s, s)


def video_attrs(w, root, note="", en=False):
    """作品按鈕的 data-*：燈箱用。x: 1 表示這個版本不允許外站播放。"""
    lab = label_en if en else (lambda s: s)
    vers = [{"id": v["id"], "label": lab(v["label"]), **({"x": 1} if v["id"] in NOEMBED else {})} for v in w["versions"]]
    meta = (f"{CAT_EN[w['cat']]} · {w['year']}" if en else f"{CAT[w['cat']]} · {w['year']} · {w['role']}")
    if w["views"] >= 10_000:
        meta += f" · {views_en(w['views'])} views" if en else f" · YouTube {views_zh(w['views'])}次觀看"
    sub = w.get("note") or ""
    full_note = " ".join(x for x in (sub, note) if x)
    out = (f'id="v-{w["id"]}" data-video="{w["id"]}" data-title="{attr(w["title"])}" data-meta="{attr(meta)}"'
           f' data-note="{attr(full_note)}" data-thumb="{root}assets/thumbs/{w["id"]}.webp"')
    if w["id"] in NOEMBED:
        out += ' data-noembed="1"'
    if vers:
        out += f' data-versions="{attr(json.dumps(vers, ensure_ascii=False))}" data-main-label="{attr(lab(w.get("main") or "正片"))}"'
    return out


def card(w, root, note="", big=False, chips=False, en=False, lazy=True, priority=False, cls="", show_sub=True, hx="h3"):
    """作品卡片。標題裡的按鈕用 ::after 撐滿整張卡片（Inclusive Components 的卡片做法），
    按鈕的名稱就是看得到的標題，讀螢幕軟體不必聽完整段說明。"""
    lab = label_en if en else (lambda s: s)
    meta = f"{(CAT_EN if en else CAT_SHORT)[w['cat']]} · {w['year']}"
    if w["views"] >= 10_000:
        meta += f' · <b>{views_en(w["views"]) + " views" if en else views_zh(w["views"]) + "次觀看"}</b>'
    sub = f'<p class="card__sub">{E(w["note"])}</p>' if (w.get("note") and show_sub) else ""
    nt = f'<p class="card__note">{note}</p>' if note else ""
    load = ' loading="lazy" decoding="async"' if lazy else (' fetchpriority="high"' if priority else "")
    chip_html = ""
    if chips and w["versions"]:
        cs = [f'<button type="button" class="chip" data-open="v-{w["id"]}" data-start="{w["id"]}">{E(lab(w.get("main") or "正片"))}</button>']
        cs += [f'<button type="button" class="chip" data-open="v-{w["id"]}" data-start="{v["id"]}">{E(lab(v["label"]))}</button>' for v in w["versions"]]
        chip_html = f'<div class="chips" role="group" aria-label="{"Versions" if en else "版本"}">{"".join(cs)}</div>'
    return (f'<article class="card{" card--big" if big else ""}{(" " + cls) if cls else ""}">'
            f'<div class="card__media"><img src="{root}assets/thumbs/{w["id"]}.webp" alt="" width="640" height="360"{load}>'
            f'<span class="card__play" aria-hidden="true">{ICON["play"]}</span></div>'
            f'<div class="card__body"><p class="card__meta">{meta}</p>'
            f'<{hx} class="card__title"><button type="button" class="card__btn" {video_attrs(w, root, strip_tags(note) if note else "", en)}>'
            f'<span class="sr-only">{"Play: " if en else "播放："}</span>{bx(w["title"])}</button></{hx}>{sub}{nt}</div>{chip_html}</article>')


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)


def ver(path):
    """CSS、JS、Logo、圖示網址後面加內容雜湊（?v=），改版後訪客不會拿到快取裡的舊檔。
    先把 CRLF 換成 LF：Windows 上 git 取出的文字檔是 CRLF，換行不同不該讓網址改變。"""
    import hashlib
    return hashlib.sha1((ROOT / path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]


def tile(w, root, en=False):
    views = views_en(w["views"]) + " views" if en else views_zh(w["views"]) + "次觀看"
    return (f'<button type="button" class="tile" {video_attrs(w, root, en=en)}><span class="sr-only">{"Play: " if en else "播放："}</span>'
            f'<img src="{root}assets/thumbs/{w["id"]}.webp" alt="" width="640" height="360" loading="lazy" decoding="async">'
            f'<span class="tile__cap"><b>{bx(w["title"])}</b><span>{w["year"]} · {views}</span></span></button>')


# ---------------------------------------------------------------- 版面
def head(title, desc, path, root, lang="zh-Hant-TW", jsonld=None, alt_en=None, alt_zh=None, noindex=False):
    """字型在 style.css 開頭的 @font-face（tools/subset_fonts.py 產生），不再向 Google Fonts 要整套中文字型。"""
    url = BASE + path
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    alts = ""
    if alt_en or alt_zh:
        alts = (f'<link rel="alternate" hreflang="zh-Hant" href="{BASE + (alt_zh if alt_zh is not None else path)}">'
                f'<link rel="alternate" hreflang="en" href="{BASE + (alt_en if alt_en is not None else path)}">'
                f'<link rel="alternate" hreflang="x-default" href="{BASE + (alt_zh if alt_zh is not None else path)}">')
    canon = '<meta name="robots" content="noindex">' if noindex else f'<link rel="canonical" href="{url}">{alts}'
    og_url = "" if noindex else f'\n<meta property="og:url" content="{url}">'
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{E(title)}</title>
<meta name="description" content="{attr(desc)}">
{canon}
<meta name="theme-color" content="#0c0b0a">
<meta property="og:type" content="website">
<meta property="og:site_name" content="胡瑞財 Richer Hu">
<meta property="og:title" content="{attr(title)}">
<meta property="og:description" content="{attr(desc)}">{og_url}
<meta property="og:image" content="{BASE}assets/img/og.jpg?v={ver("assets/img/og.jpg")}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{"en_US" if lang == "en" else "zh_TW"}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{root}favicon.svg?v={ver("favicon.svg")}" type="image/svg+xml">
<link rel="icon" href="{root}favicon-32.png?v={ver("favicon-32.png")}" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{root}apple-touch-icon.png?v={ver("apple-touch-icon.png")}">
<link rel="stylesheet" href="{root}assets/css/style.css?v={ver("assets/css/style.css")}">
<script>document.documentElement.classList.add("js")</script>{ld}
</head>
"""


def header(root, current, en=False):
    if en:
        items = [("en/#works", "Works", "works"), ("en/#about", "About", "about"), ("en/#contact", "Contact", "contact")]
        lang = f'<a class="nav-lang" href="{root}" hreflang="zh-Hant" lang="zh-Hant">中文</a>'
        home = f"{root}en/"
    else:
        items = [("works/", "作品", "works"), ("about/", "關於", "about"), ("#contact" if current == "home" else "about/#contact", "聯絡", "contact")]
        lang = f'<a class="nav-lang" href="{root}en/" hreflang="en" lang="en">EN</a>'
        home = root or "./"
    links = "".join(
        f'<a href="{root}{h}"{" aria-current=\"page\"" if k == current else ""}>{t}</a>' for h, t, k in items)
    return f"""<body>
<a class="skip" href="#main">{"Skip to content" if en else "跳到主要內容"}</a>
<header class="site-head">
  <div class="wrap">
    <a class="brand" href="{home}">
      <img src="{root}assets/img/seal.svg?v={ver("assets/img/seal.svg")}" alt="" width="38" height="38">
      <span><b>胡瑞財</b><small>RICHER HU</small></span><span class="sr-only">{" (home)" if en else "（回首頁）"}</span>
    </a>
    <button type="button" class="menu-btn" aria-expanded="false" aria-controls="site-nav" aria-label="{"Menu" if en else "選單"}"><span></span><span></span></button>
    <nav class="nav" id="site-nav" aria-label="{"Main" if en else "主選單"}">
      {links}
      <a class="nav-ig" href="{IG}" target="_blank" rel="noopener">{ICON["ig"]}<span><span class="sr-only">Instagram </span>hooray_richer</span></a>
      {lang}
    </nav>
  </div>
</header>
"""


def footer(root, en=False):
    if en:
        about = ("Richer Hu (胡瑞財) is a Taiwanese director of music videos, commercials and short films, "
                 "and founder of Hooray Pictures (恭喜發財映画).")
        cols = [("Site", [(f"{root}en/", "Home"), (f"{root}works/", "All works (Chinese)"), (f"{root}", "中文網站")]),
                ("Contact", [(f"mailto:{MAIL}", MAIL), (IG, "Instagram"), (THREADS, "Threads"), (YT_LIST, "YouTube works playlist"), (VIMEO, "Vimeo"), (LINKTREE, "Linktree")])]
        legal = ("Videos are embedded from YouTube; all rights belong to their respective owners. "
                 f"View counts as of {TODAY}.")
        colophon = "Brush lettering set in 李羽菲行草 (Lee Yu Fei Xingcao)."
    else:
        about = "胡瑞財（阿財），臺南出身的影像導演，2012 年起執導 MV，2018 年成立恭喜發財映画 HOORAY PICTURES。"
        cols = [("網站", [(f"{root}works/", "全部作品"), (f"{root}about/", "關於阿財"), (f"{root}en/", "English")]),
                ("聯絡與追蹤", [(f"mailto:{MAIL}", MAIL), (IG, "Instagram"), (THREADS, "Threads"), (YT_LIST, "YouTube 作品清單"), (VIMEO, "Vimeo"), (LINKTREE, "Linktree")])]
        legal = f"本站影片皆嵌入自 YouTube，著作權屬各權利人所有。觀看次數統計至 {TODAY}。"
        colophon = "毛筆字：李羽菲行草"
    col_html = "".join(
        f'<div><h2>{h}</h2><ul>{"".join(f"<li><a href=\"{u}\"{" target=\"_blank\" rel=\"noopener\"" if u.startswith("http") else ""}>{t}</a></li>" for u, t in ls)}</ul></div>'
        for h, ls in cols)
    return f"""<footer class="site-foot">
  <div class="wrap">
    <div class="foot-grid">
      <div>
        <div class="foot-brand"><img src="{root}assets/img/seal.svg?v={ver("assets/img/seal.svg")}" alt="" width="46" height="46"><div><b>胡瑞財</b><span>Richer Hu</span></div></div>
        <p class="foot-about">{about}</p>
      </div>
      {col_html}
    </div>
    <div class="foot-legal"><span>{legal}</span><span>© {date.today().year} 胡瑞財 Richer Hu ・ {colophon}</span></div>
  </div>
</footer>
<div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-labelledby="lb-title" hidden>
  <button type="button" class="lightbox__close" aria-label="{"Close" if en else "關閉"}">{ICON["close"]}</button>
  <div class="lightbox__inner">
    <div class="lightbox__frame">
      <div class="lightbox__blocked" hidden>
        <div class="lightbox__blocked-box">
          <p>{"The owner of this video only allows it to be watched on YouTube." if en else bx("影片擁有者只開放在 YouTube 上觀看這支影片。")}</p>
          <a class="btn btn--red" href="#" target="_blank" rel="noopener">{ICON["yt"]}{"Watch on YouTube" if en else "到 YouTube 觀看"}</a>
        </div>
      </div>
    </div>
    <div class="lightbox__info">
      <div><h2 class="lightbox__title" id="lb-title">{"Video" if en else "影片"}</h2><p class="lightbox__meta"></p><p class="lightbox__note" hidden></p><div class="chips" role="group" aria-label="{"Versions" if en else "版本"}" hidden></div></div>
      <a class="lightbox__yt" href="#" target="_blank" rel="noopener">{"Watch on YouTube ↗" if en else "在 YouTube 觀看 ↗"}</a>
    </div>
  </div>
</div>
<script src="{root}assets/js/main.js?v={ver("assets/js/main.js")}" defer></script>
</body>
</html>
"""


def write(path, text):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- 內容
FEATURED = [  # (id, 說明)
    ("W9Fq1HC_5hg", "阿財身兼編劇：一個來到城市的人，發現自己沒那麼特別，仍決定追尋自己。"),
    ("VS1lvYuW3LQ", "導演筆記：<q>我和你，看不到盡頭；但是，我不會逃走</q>"),
    ("6Xu-TGL-_qk", "2021 年的〈盛夏之約〉版本，樂園實景拍攝，觀看逾 2,000 萬次。導演筆記：<q>最好的時光，都在那個樂園裡。</q>"),
    ("L8sE0uaQj60", "與林俊傑再度合作，遠赴美國大峽谷，在不對觀光客開放的保留區與印地安酋長協助下拍攝。"),
    ("ELad7LYiuMo", "獲 2022 東京國際短片影展最佳導演、布宜諾斯艾利斯國際影展最佳劇情短片。"),
    ("Qly4kNtckkg", "從 2014 年高雄氣爆第一線人員的不離不棄出發。導演筆記：<q>愛不會消逝，只是換個方式延續</q>"),
    ("jd3LfcI4HvE", "海岸公路、逆光與海風，一趟沒有計畫、和旅伴一起出發的公路旅行。"),
    ("aF2Ow7QEsP8", "麥香原創歌曲廣告，校園裡的年輕群像，觀看逾 1,250 萬次。"),
    ("saiJbqHBuew", "導演筆記：<q>好多，怪奇的珍珠，在發光</q>"),
]
ROAD = ["p5Uhb4xKZ_E", "B-wc4W6GWa0", "Lt5HbuEpZQM", "X-JoyOdaV4I", "7uc40x-m0lQ", "cpicZqEpI7Q",
        "A6wyT4teWM8", "WqkdhD9abSQ", "s7Vao61aufo"]
ROAD_NOTES = {"WqkdhD9abSQ": "2017 TOYOTA PRIUS c 廣告曲", "s7Vao61aufo": "企業形象影片，結合 AI 製作片段；15 秒版觀看逾千萬次",
              "A6wyT4teWM8": "MV 版、微電影版與 30 秒版", "Lt5HbuEpZQM": "廣告 MV，feat. 艾文"}
NOTES = [  # 阿財導演筆記（Instagram）
    ("我和你，看不到盡頭；但是，我不會逃走", "VS1lvYuW3LQ", "DWWOSuOiXx-"),
    ("黑暗中的吶喊，海的另一邊，能聽見嗎？", "dAJrw5x3b4w", "DYxCE7BzBsp"),
    ("愛不會消逝，只是換個方式延續", "Qly4kNtckkg", "DUwMpjYE7JE"),
    ("最好的時光，都在那個樂園裡。", "6Xu-TGL-_qk", "DVdpWXnAcSM"),
    ("荒蕪的世界，需要愛灌溉", "ydgupiJDSo4", "DTvnXl3Ezfr"),
    ("遺憾，還來得及彌補嗎？", "Z7hyNxqVwFw", "DUL7c0OEwdn"),
    ("謝謝丁叔，教會我順其自然", "CYlXud2uFIE", "DTlHneKAcEx"),
    ("千禧年，是最酷的時代", "kELXLkU08aY", "DURILCiExwt"),
]
AWARDS = [  # (年, 獎項, 作品, 是否重點)
    ("2022", "東京國際短片影展 Tokyo International Short Film Festival｜最佳導演", "INF《觀落陰 Translate.》", True),
    ("2022", "布宜諾斯艾利斯國際影展 Buenos Aires International Film Festival｜最佳劇情短片", "INF《觀落陰 Translate.》", True),
    ("2022", "入選 Cannes Indie Shorts Awards、Around International Film Festival Berlin、Mumbai International Film Festival", "INF《觀落陰 Translate.》", False),
    ("2020", "第 43 屆時報廣告金像獎｜數位行銷類 家庭及個人用品項 佳作", "恆隆行 Style 護脊椅《誰是綁架犯》", True),
    ("2019", "金投賞 第三季「信任是金」品牌創意大賽｜季軍", "碧桂園《火星篇》", False),
    ("2019", "4A 創意獎｜入圍 最佳影片系列廣告", "台新法人金融「很小也能偉大」系列", False),
    ("2018", "LAIFF Awards 洛杉磯獨立影展｜最佳音樂錄影帶 決選", "李玖哲〈Stay〉", False),
    ("2018", "Around International Film Festival｜最佳短片、最佳導演 決選", "林俊傑《我繼續》微電影、《迷語》", False),
    ("2017", "MOD 微電影暨金片子創作大賽｜百萬首獎", "《迷語 Please Come Home》", True),
    ("2017", "第 40 屆時報廣告金像獎｜入圍 最佳廣告影片、最佳文案", "", False),
    ("2017", "4A 創意獎｜最佳影片廣告文案 佳作；入圍 最佳長秒數影片、最佳病毒影片", "夢幻誅仙《她跟你一樣篇》", True),
    ("2017", "美國金勳章國際影片競賽 The Accolade Global Film Competition｜電影短片卓越獎", "《夢的記憶》", False),
    ("2018", "第 40 屆金穗獎 影展觀摩", "《迷語 Please Come Home》", False),
    ("2018", "城市遊牧影展 台灣 MV 競賽｜入選", "林瑪黛《迷語 Please Come Home》", False),
    ("2017", "城市遊牧影展 台灣 MV 競賽｜入選", "〈蛙〉MV", False),
    ("2014", "MOD 微電影創作大賽｜校園組特別獎、中華電信百萬合作獎", "《CAN'T STOP》", False),
    ("2012", "Street Voice 音樂小電影募集｜第三名", "踩騎歌〈身心靈不全〉", False),
]
AWARDS.sort(key=lambda a: -int(a[0]))
CLIENTS = [
    ("汽機車・移動・金融", ["YAMAHA", "中華汽車", "格上租車", "中租控股", "台新金控", "信義房屋", "亞太電信"]),
    ("品牌・企業", ["Google Pixel", "統一麥香", "台灣啤酒", "福樂", "味之素", "雀巢", "New Balance", "碧桂園",
                  "三花棉業", "京盛宇", "好自在", "諾優能", "INF"]),
    ("遊戲・娛樂", ["FINAL FANTASY 最終幻想：覺醒", "夢幻誅仙", "神都夜行錄", "寒霜啟示錄", "盜墓筆記", "死神：羈絆之刃",
                  "天命三國志", "龍之谷", "奇蹟MU", "金曲獎", "湖南衛視《幻樂之城》"]),
]
MARQUEE = ["林俊傑", "王心凌", "告五人", "玖壹壹", "梁靜茹", "魏如萱", "蕭煌奇", "張信哲", "盧廣仲", "魚丁糸", "李玖哲",
           "方泂鑌", "艾怡良", "張惠妹", "徐若瑄", "任賢齊", "吳克群", "江美琪", "鄭宜農", "梁文音", "丁噹", "趙傳",
           "MC HotDog 熱狗", "八三夭", "新寶島康樂隊", "草屯囝仔", "蔡旻佑", "徐懷鈺", "郭書瑤", "戴愛玲", "黃妃", "小男孩樂團"]
GALLERY = [  # 每排三張 (檔名, 說明, 寬, 高)：同一排依原圖比例分寬、等高，照片不裁切；手機改成左右滑動
    [("directing", "工作中的阿財", 1046, 1046), ("onset-windmill", "海邊風車下的拍攝現場", 1080, 1080),
     ("red-cap", "招牌紅帽", 900, 1125)],
    [("concert-credit", "演唱會大螢幕上的「影像導演 胡瑞財」", 960, 960), ("crew-stadium", "球場拍攝的劇組合照", 1080, 720),
     ("thumbs-up", "私下的阿財", 900, 900)],
]


def artists_count():
    names = set()
    for w in WORKS:
        if w["cat"] == "mv":
            names.add(w["a"].split(" ")[0])
    return len(names)


def person_ld():
    return {
        "@context": "https://schema.org", "@type": "Person", "name": "胡瑞財", "alternateName": ["Richer Hu", "阿財導演"],
        "jobTitle": "導演", "birthPlace": "臺南", "url": BASE, "image": BASE + "assets/img/richer-hero.jpg",
        "worksFor": {"@type": "Organization", "name": "恭喜發財映画 HOORAY PICTURES"},
        "alumniOf": [{"@type": "CollegeOrUniversity", "name": "世新大學"}, {"@type": "CollegeOrUniversity", "name": "中國文化大學"}],
        "award": [f"{y} {a}（{w}）" for y, a, w, k in AWARDS if k],
        "sameAs": [IG, THREADS, YT_LIST, VIMEO, LINKTREE],
    }


def gallery_html(root, credit=True):
    rows = "".join(
        '<div class="gallery__row">' + "".join(
            f'<figure class="reveal" style="--r:{w / h:.3f}"><img src="{root}assets/img/{f}.webp" alt="{attr(t)}" width="{w}" height="{h}"'
            f' loading="lazy" decoding="async"><figcaption>{E(t)}</figcaption></figure>' for f, t, w, h in row) + "</div>"
        for row in GALLERY)
    cr = '<p class="photo-credit">照片來源：胡瑞財 Instagram @hooray_richer</p>' if credit else ""
    return f'<div class="gallery">{rows}</div>{cr}'


def cta(root, en=False):
    if en:
        return f"""<section class="cta" id="contact" aria-labelledby="cta-title">
  <img class="cta__mark" src="{root}assets/img/logo-ink.svg?v={ver("assets/img/logo-ink.svg")}" alt="">
  <div class="wrap">
    <p class="eyebrow">Contact</p>
    <h2 id="cta-title">Have a song, a brand or a story to tell?</h2>
    <p>For music videos, commercials and short films, email Hooray Pictures or send Richer a message on Instagram.</p>
    <div class="cta__acts">
      <a class="btn btn--light" href="mailto:{MAIL}">{ICON["mail"]}{MAIL}</a>
      <a class="btn btn--line" href="https://ig.me/m/hooray_richer" target="_blank" rel="noopener">{ICON["ig"]}Message on Instagram</a>
      <a class="btn btn--line" href="{YT_LIST}" target="_blank" rel="noopener">{ICON["yt"]}YouTube playlist</a>
    </div>
  </div>
</section>
"""
    return f"""<section class="cta" id="contact" aria-labelledby="cta-title">
  <img class="cta__mark" src="{root}assets/img/logo-ink.svg?v={ver("assets/img/logo-ink.svg")}" alt="">
  <div class="wrap">
    <p class="eyebrow">Contact ・ 合作洽詢</p>
    <h2 id="cta-title">{bx("有一首歌、一個品牌，")}<br>{bx("或一個故事想拍嗎？")}</h2>
    <p>MV、廣告、形象影片與短片的合作邀約，歡迎來信恭喜發財映画，或直接私訊阿財的 Instagram。</p>
    <div class="cta__acts">
      <a class="btn btn--light" href="mailto:{MAIL}">{ICON["mail"]}{MAIL}</a>
      <a class="btn btn--line" href="https://ig.me/m/hooray_richer" target="_blank" rel="noopener">{ICON["ig"]}Instagram 私訊</a>
      <a class="btn btn--line" href="{YT_LIST}" target="_blank" rel="noopener">{ICON["yt"]}YouTube 作品清單</a>
      <a class="btn btn--line" href="{THREADS}" target="_blank" rel="noopener">Threads</a>
    </div>
  </div>
</section>
"""


# ---------------------------------------------------------------- 首頁
def build_home():
    root = ""
    n_art = artists_count()
    feat = "".join(card(W[i], root, note=n, big=(k == 0)) for k, (i, n) in enumerate(FEATURED))  # 都在第一屏之外，延後載入
    road = "".join(card(W[i], root, note=E(ROAD_NOTES.get(i, "")), chips=True, show_sub=False) for i in ROAD)
    used = {i for i, _ in FEATURED} | set(ROAD)
    mvs = [w for w in sorted(WORKS, key=lambda w: -w["views"]) if w["cat"] == "mv" and w["id"] not in used][:16]
    wall = "".join(tile(w, root) for w in mvs)
    notes = "".join(
        f'<article class="note"><q>{bx(q)}</q><footer><cite><b>{E(W[v]["title"])}</b>阿財導演筆記</cite>'
        f'<span class="note__acts"><button type="button" class="icon-btn" data-open="v-{v}" data-start="{v}" aria-label="播放 {attr(W[v]["title"])}">{ICON["play"]}</button>'
        f'<a class="icon-btn" href="https://www.instagram.com/hooray_richer/reel/{ig}/" target="_blank" rel="noopener" aria-label="在 Instagram 閱讀完整筆記">{ICON["ext"]}</a></span></footer></article>'
        for q, v, ig in NOTES)
    hidden_btns = "".join(f'<button type="button" hidden {video_attrs(W[v], root)}></button>' for _, v, _ in NOTES
                          if v not in used and v not in {m["id"] for m in mvs})
    key_awards = [a for a in AWARDS if a[3]]
    awards = "".join(f'<li class="award award--key reveal"><time>{y}</time><h3>{bx(a)}</h3><p>{bx(w)}</p></li>' for y, a, w, k in key_awards)
    clients = "".join(f'<div class="reveal"><h3>{h}</h3><ul>{"".join(f"<li>{bx(c)}</li>" for c in cs)}</ul></div>' for h, cs in CLIENTS)
    marquee = "".join(f"<span>{E(m)}</span>" for m in MARQUEE) + "".join(f'<span class="dup">{E(m)}</span>' for m in MARQUEE)
    bike = W["zhEafhxWeJk"]
    total_yi = TOTAL_VIEWS / 100_000_000

    ld = [person_ld(), {"@context": "https://schema.org", "@type": "WebSite", "name": "胡瑞財 Richer Hu", "url": BASE, "inLanguage": "zh-Hant-TW"},
          {"@context": "https://schema.org", "@type": "ItemList", "name": "精選作品", "itemListElement": [
              {"@type": "ListItem", "position": k + 1, "item": {
                  "@type": "VideoObject", "name": W[i]["title"], "description": strip_tags(n) or W[i]["title"],
                  "thumbnailUrl": f"{BASE}assets/thumbs/{i}.webp", "uploadDate": f'{W[i]["date"][:4]}-{W[i]["date"][4:6]}-{W[i]["date"][6:]}',
                  "embedUrl": f"https://www.youtube-nocookie.com/embed/{i}", "director": {"@type": "Person", "name": "胡瑞財"}}}
              for k, (i, n) in enumerate(FEATURED)]}]
    page = head("胡瑞財 Richer Hu｜MV・廣告・短片導演", "胡瑞財（阿財），臺南出身的影像導演，恭喜發財映画 HOORAY PICTURES 創辦人。執導林俊傑、王心凌、告五人、玖壹壹等超過 300 部 MV 與廣告，2022 年獲東京國際短片影展最佳導演。",
                "", root, jsonld=ld, alt_en="en/", alt_zh="")
    page += header(root, "home")
    page += f"""<main id="main">
<section class="hero" aria-labelledby="hero-title">
  <div class="wrap">
    <div class="hero__copy">
      <p class="eyebrow reveal">Director <i>✦</i> 恭喜發財映画 Hooray Pictures</p>
      <h1 class="hero__name reveal reveal-d1" id="hero-title">
        <img src="assets/img/name.svg" alt="胡瑞財" width="840" height="300" fetchpriority="high">
        <img class="hero__seal" src="assets/img/seal.svg?v={ver("assets/img/seal.svg")}" alt="" width="88" height="88">
      </h1>
      <p class="hero__en reveal reveal-d1">Richer Hu<span>Film &amp; Music Video Director</span></p>
      <p class="hero__tag reveal reveal-d2">{bx("把音樂變成影像，把影像變成故事。")}</p>
      <p class="hero__lead reveal reveal-d2">大家都叫他「阿財」。臺南出身的影像導演，2012 年開始執導 MV，作品橫跨音樂錄影帶、品牌廣告、遊戲廣告與短片，累計超過 300 部。從林俊傑、王心凌、告五人到玖壹壹，他用電影的敘事與質感，讓一首歌被看見、被記住。</p>
      <div class="hero__cta reveal reveal-d3">
        <a class="btn btn--red" href="#featured">觀看精選作品 {ICON["arrow"]}</a>
        <a class="btn btn--ghost" href="about/">認識阿財</a>
      </div>
    </div>
    <div class="hero__photo">
      <img src="assets/img/richer-hero.webp" alt="胡瑞財導演，穿紅色連帽外套、手拿黑色棒球帽的人像" width="767" height="1167" fetchpriority="high">
      <span class="hero__caption" aria-hidden="true">HU JUI-TSAI ・ TAINAN ・ DIRECTOR</span>
    </div>
  </div>
</section>

<div class="marquee" aria-hidden="true"><div class="marquee__track">{marquee}</div></div>

<section class="section" aria-labelledby="stats-title">
  <div class="wrap">
    <h2 class="sr-only" id="stats-title">數字</h2>
    <div class="stats">
      <div class="stat reveal"><b><span data-count="300">300</span><small>+</small></b><span>{bx("部執導作品（MV 與廣告）")}</span></div>
      <div class="stat reveal reveal-d1"><b><span data-count="{total_yi:.1f}" data-dec="1">{total_yi:.1f}</span><small>億+</small></b><span>{bx("次 YouTube 累計觀看")}*</span></div>
      <div class="stat reveal reveal-d2"><b><span data-count="{n_art // 10 * 10}">{n_art // 10 * 10}</span><small>+</small></b><span>{bx("組合作音樂人")}</span></div>
      <div class="stat reveal reveal-d3"><b><span data-count="2012">2012</span></b><span>{bx("開始執導 MV，2018 年成立恭喜發財映画")}</span></div>
    </div>
    <p class="stats-note">* 本站收錄 {len(WORKS)} 支公開作品（含同一支廣告的各秒數版本）之 YouTube 觀看數加總，統計至 {TODAY}。</p>
  </div>
</section>

<section class="section section--paper" aria-labelledby="intro-title">
  <div class="wrap intro">
    <div class="intro__photo reveal">
      <img src="assets/img/richer-portrait.webp" alt="胡瑞財導演戴棒球帽、穿深色外套的人像" width="1080" height="1080" loading="lazy">
      <img class="stamp" src="assets/img/seal.svg?v={ver("assets/img/seal.svg")}" alt="" width="84" height="84">
    </div>
    <div class="reveal reveal-d1">
      <p class="eyebrow">About <i>✦</i> 認識阿財</p>
      <h2 class="sec-title" id="intro-title">{bx("從新聞系走到片場的")}<br>{bx("說故事的人")}</h2>
      <div class="prose" style="margin-top:28px">
        <p>阿財在臺南長大，大學念中國文化大學新聞系，後來進入世新大學廣電研究所，取得藝術創作碩士。求學時期就參與公視人生劇展《雨》、短片《下落村的來電》等作品的製作，這些作品陸續獲得高雄電影獎、台北電影節與國際學生金獅獎的肯定。</p>
        <p>2012 年起執導 MV，2018 年成立「恭喜發財映画 HOORAY PICTURES」。他的作品風格多變、題材廣泛：可以是告五人〈帶我去找夜生活〉裡在城市夜色中尋找自己的年輕人，也可以是李玖哲〈Will You Remember Me〉裡讓人鼻酸的人間故事。</p>
      </div>
      <blockquote class="pull">擅長實景結合精緻特效，講究電影美學，營造吸睛視覺；運用扣人心弦的細膩敘事，呈現大場面調度的震撼氣氛。<cite>—— 摘自導演簡歷</cite></blockquote>
      <dl class="facts">
        <div class="fact"><dt>暱稱</dt><dd>阿財</dd></div>
        <div class="fact"><dt>出身</dt><dd>臺南</dd></div>
        <div class="fact"><dt>學歷</dt><dd>{bx("世新大學廣電研究所 藝術創作碩士")}</dd></div>
        <div class="fact"><dt>公司</dt><dd>{bx("恭喜發財映画 HOORAY PICTURES")}</dd></div>
      </dl>
      <a class="btn btn--ghost" href="about/">完整經歷與得獎 {ICON["arrow"]}</a>
    </div>
  </div>
</section>

<section class="section" id="featured" aria-labelledby="featured-title">
  <div class="wrap">
    <div class="sec-head">
      <div><p class="eyebrow">Selected Works <i>✦</i> 精選</p><h2 class="sec-title" id="featured-title">精選作品<em>Selected Works</em></h2></div>
      <a class="link-more" href="works/">全部 {len(WORKS)} 支作品 {ICON["arrow"]}</a>
    </div>
    <div class="feature-grid">{feat}</div>
  </div>
</section>

<section class="section section--paper" id="road" aria-labelledby="road-title">
  <div class="wrap">
    <div class="sec-head">
      <div>
        <p class="eyebrow">On the Road <i>✦</i> 汽機車與移動</p>
        <h2 class="sec-title" id="road-title">在路上<em>On the Road</em></h2>
        <p class="sec-desc">從機車、汽車到租車與租賃品牌，阿財把產品放進日常的人情與旅途裡。以下是汽機車相關廣告的精選，每支都可以切換完整版與短秒數版本。</p>
      </div>
      <a class="link-more" href="works/?cat=ad">全部品牌廣告 {ICON["arrow"]}</a>
    </div>
    <div class="road-grid">{road}</div>
    <div class="road-extra reveal">
      <div>{card(bike, root, show_sub=False)}</div>
      <div><p class="eyebrow">Also on two wheels</p><h3>{bx("用一首兒歌，教大家騎車打手勢")}</h3><p>自行車新文化基金會與交通部合作，用兒歌〈小蜜蜂〉改編，由左左右右演唱，教大家騎單車時用手勢表明轉彎與停車。</p></div>
    </div>
  </div>
</section>

<section class="section" id="mv" aria-labelledby="mv-title">
  <div class="wrap">
    <div class="sec-head">
      <div>
        <p class="eyebrow">Music Videos <i>✦</i> 音樂錄影帶</p>
        <h2 class="sec-title" id="mv-title">{bx(f"與 {n_art // 10 * 10}+ 組音樂人合作")}<em>MV</em></h2>
        <p class="sec-desc">從華語天后、台語歌王到嘻哈團體與獨立樂團，抒情、搖滾、饒舌、台語歌都拍過。以下依觀看次數排列。</p>
      </div>
      <a class="link-more" href="works/?cat=mv">全部 {sum(w["cat"] == "mv" for w in WORKS)} 支 MV {ICON["arrow"]}</a>
    </div>
    <div class="mv-wall">{wall}</div>
  </div>
</section>

<section class="section section--ink2" id="notes" aria-labelledby="notes-title">
  <div class="wrap">
    <div class="sec-head">
      <div>
        <p class="eyebrow">Director's Notes <i>✦</i> 阿財導演筆記</p>
        <h2 class="sec-title" id="notes-title">{bx("一支 MV，一段筆記")}</h2>
        <p class="sec-desc">2026 年起，阿財在 Instagram 寫「阿財導演筆記」，一支一支回頭聊拍過的 MV：當時怎麼想、和誰一起拍。他說，在 AI 充斥的時代，想多分享一些接地氣、有溫度、像「人類」做出來的影像和文字。</p>
      </div>
      <a class="link-more" href="{IG}" target="_blank" rel="noopener">在 Instagram 閱讀 {ICON["ext"]}</a>
    </div>
    <div class="notes">{notes}</div>{hidden_btns}
  </div>
</section>

<section class="section section--paper" id="awards" aria-labelledby="awards-title">
  <div class="wrap">
    <div class="sec-head">
      <div><p class="eyebrow">Awards <i>✦</i> 得獎</p><h2 class="sec-title" id="awards-title">{bx("得獎與肯定")}<em>Awards</em></h2></div>
      <a class="link-more" href="about/#awards">完整得獎與入選紀錄 {ICON["arrow"]}</a>
    </div>
    <ol class="awards">{awards}</ol>
  </div>
</section>

<section class="section" id="clients" aria-labelledby="clients-title">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow">Clients <i>✦</i> 合作品牌</p><h2 class="sec-title" id="clients-title">合作品牌<em>Clients</em></h2></div></div>
    <div class="clients">{clients}</div>
  </div>
</section>

<section class="section section--ink2" id="behind" aria-labelledby="behind-title">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow">Behind the Scenes <i>✦</i> 片場</p><h2 class="sec-title" id="behind-title">片場與日常<em>Behind the Scenes</em></h2></div>
      <a class="link-more" href="{IG}" target="_blank" rel="noopener">@hooray_richer {ICON["ext"]}</a></div>
    {gallery_html(root)}
  </div>
</section>
</main>
"""
    page += cta(root)
    page += footer(root)
    write("index.html", page)


# ---------------------------------------------------------------- 作品頁
def build_works():
    root = "../"
    counts = {c: sum(w["cat"] == c for w in WORKS) for c in CAT}
    tabs = f'<button type="button" class="tab" data-cat="all" aria-pressed="true">全部<small>{len(WORKS)}</small></button>' + "".join(
        f'<button type="button" class="tab" data-cat="{c}" aria-pressed="false">{CAT[c]}<small>{counts[c]}</small></button>' for c in CAT)
    cards = []
    for k, w in enumerate(WORKS):
        q = " ".join([w["title"], w["a"], w["b"], w.get("note", ""), CAT[w["cat"]], str(w["year"]), w["role"]]).lower().replace(" ", "")
        c = card(w, root, hx="h2", lazy=k >= 4, priority=k == 0)  # 第一排在第一屏，不延後載入
        c = c.replace('<article class="card">', f'<article class="card" data-cat="{w["cat"]}" data-date="{w["date"]}" data-views="{w["views"]}" data-q="{attr(q)}">', 1)
        cards.append(c)
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "胡瑞財 作品", "url": BASE + "works/",
           "about": {"@type": "Person", "name": "胡瑞財"}, "numberOfItems": len(WORKS)}]
    page = head("作品｜胡瑞財 Richer Hu", f"胡瑞財導演的 {len(WORKS)} 支公開作品：MV、品牌廣告、遊戲廣告與短片。可依類別、關鍵字搜尋，並直接播放。",
                "works/", root, jsonld=ld)
    page += header(root, "works")
    page += f"""<main id="main">
<section class="page-hero">
  <div class="wrap">
    <p class="eyebrow">Works <i>✦</i> 作品索引</p>
    <h1 class="page-title">作品<em>Works</em></h1>
    <p class="page-lead">這裡收錄 {len(WORKS)} 支可以公開觀看的作品，資料來自胡瑞財的 YouTube 作品清單。同一支廣告的不同秒數版本合併為一筆，點開後可切換。</p>
  </div>
</section>
<div class="filters">
  <div class="wrap">
    <div class="tabs" role="group" aria-label="作品類別">{tabs}</div>
    <div class="tools">
      <label class="field"><span class="sr-only">搜尋作品</span>{ICON["search"]}<input id="q" type="search" placeholder="歌手、品牌或片名" autocomplete="off"></label>
      <label class="field"><span class="sr-only">排序</span><select id="sort"><option value="new">最新</option><option value="hot">觀看最多</option><option value="old">最早</option></select></label>
    </div>
  </div>
</div>
<section class="wrap" aria-label="作品列表">
  <p class="result-line" aria-live="polite"><span>顯示 <b id="count">{len(WORKS)}</b> 支作品</span><span>點擊卡片即可播放</span></p>
  <div class="works-grid">{"".join(cards)}</div>
  <div class="empty" hidden><b>找不到符合的作品</b>換個關鍵字試試，或 <button type="button" class="link-more" data-reset>顯示全部作品</button></div>
</section>
</main>
"""
    page += footer(root)
    write("works/index.html", page)


# ---------------------------------------------------------------- 關於頁
TIMELINE = [
    ("求學時期", "從新聞系到廣電研究所", "中國文化大學新聞系畢業，進入世新大學廣電研究所，取得藝術創作碩士。參與公視人生劇展《雨》（製片統籌、協力剪接）、短片《下落村的來電》（策劃、記錄攝影師、演員），也擔任陳綺貞、盧廣仲 DVD 的紀錄攝影。"),
    ("2012", "開始執導 MV", "〈身心靈不全〉獲 Street Voice 音樂小電影募集第三名。"),
    ("2013", "電影《總舖師》主題曲", "擔任糯米糰〈三八阿花吹喇叭〉MV 執行導演。"),
    ("2014", "MOD 微電影創作大賽", "《CAN'T STOP》獲校園組特別獎與中華電信百萬合作獎，之後以百萬製作費完成《夢的記憶》。同年與盧廣仲共同執導〈天然的最好〉。"),
    ("2016", "與魏如萱合作", "魏如萱〈你啊你啊〉；再與盧廣仲共同執導〈手機仔（二）〉。"),
    ("2017", "得獎年", "《迷語 Please Come Home》獲 MOD 金片子百萬首獎；夢幻誅仙《她跟你一樣篇》獲 4A 創意獎最佳影片廣告文案佳作。同年拍攝方泂鑌〈最笨的人是我〉、李玖哲〈Stay〉與〈Will You Remember Me〉。"),
    ("2018", "成立恭喜發財映画", "成立 HOORAY PICTURES。執導林俊傑〈小瓶子〉與《我繼續》微電影、王心凌〈大眠〉，參與 Google Pixel 3 創作影片計畫《靈光》，並為湖南衛視《幻樂之城》拍攝鞠婧禕〈忘年〉。"),
    ("2019", "玖壹壹〈來個蹦蹦〉", "觀看逾 7,100 萬次，是他目前觀看次數最高的作品。碧桂園《火星篇》獲金投賞「信任是金」品牌創意大賽季軍。"),
    ("2020", "告五人〈帶我去找夜生活〉", "觀看逾 4,600 萬次；同年拍攝王心凌〈MY! CYNDI!〉。Style 護脊椅廣告《誰是綁架犯》獲第 43 屆時報廣告金像獎數位行銷類佳作。"),
    ("2021", "〈愛在夏天－盛夏之約〉與〈終點起點〉", "告五人〈愛在夏天－盛夏之約〉、梁靜茹〈昨天，一點愛〉、魚丁糸〈終點起點〉。"),
    ("2022", "東京最佳導演", "INF《觀落陰 Translate.》獲東京國際短片影展最佳導演、布宜諾斯艾利斯國際影展最佳劇情短片。"),
    ("2024", "演唱會與影集", "張惠妹 ASMR MaXXX 演唱會前夜微電影《分手票》；告五人〈從未見過的海〉（Netflix 影集《影后》序曲）。"),
    ("2025", "中租控股企業形象", "中租控股企業形象影片，結合 AI 製作片段，15 秒版〈成為關鍵力量〉觀看逾千萬次。"),
    ("2026", "阿財導演筆記", "在 Instagram 開始撰寫「阿財導演筆記」。執導蔡旻佑〈改口〉、徐若瑄〈莫等以後〉，以及第 37 屆金曲獎特別貢獻獎（林煌坤）典禮影片。"),
]
EARLY = [
    ("公視人生劇展《雨》", "製片統籌、協力剪接｜高雄電影獎評審團特別獎、國際學生金獅獎銅獅獎，入選法國克萊蒙費宏影展"),
    ("短片《下落村的來電》", "策劃、記錄攝影師、演員｜台北電影節最佳短片、國際學生金獅獎金獅獎、金穗獎優等"),
    ("陳綺貞《A Piece of Summer 2》、盧廣仲《Good Morning, Good Evening》", "DVD 紀錄攝影"),
    ("梁文音〈寂寞之光〉", "副導演"),
    ("Google Pixel 3《靈光》", "Google 邀請盧建彰、黃信堯、沈可尚等七位導演及攝影師，用 Pixel 3 拍攝的創作計畫"),
]
PRESS = [  # (年, 標題, 來源, 網址, 影片 id 或 None)
    ("2026", "【人物專訪】從新聞到影像創作：胡瑞財用鏡頭說故事", "medianewsonline", None, "2vIYgAL3mk4"),
    ("2026", "【君の人生學長】EP8 Guest 胡瑞財", "Podcast・Theseus 忒修斯", None, "3oJCwysAXdI"),
    ("2018", "《2017 電影微勢力》第一集", "愛爾達綜合台", None, "zL1WyTkhjxc"),
]


def build_about():
    root = "../"
    tl = "".join(f'<li class="tl reveal"><time>{E(y)}</time><h3>{bx(t)}</h3><p>{E(d)}</p></li>' for y, t, d in TIMELINE)
    aw = "".join(f'<li class="award{" award--key" if k else ""}"><time>{y}</time><h3>{bx(a)}</h3><p>{bx(w)}</p></li>' for y, a, w, k in AWARDS)
    early = "".join(f"<li><b>{bx(a)}</b><span>{E(b)}</span></li>" for a, b in EARLY)
    press_cards = []
    for y, t, src, url, vid in PRESS:
        if vid:
            thumb = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            blocked = ' data-noembed="1"' if vid in NOEMBED else ""
            press_cards.append(
                f'<article class="card"><div class="card__media"><img src="{thumb}" alt="" loading="lazy" decoding="async" width="480" height="360">'
                f'<span class="card__play" aria-hidden="true">{ICON["play"]}</span></div>'
                f'<div class="card__body"><p class="card__meta">{E(src)} · {y}</p><h3 class="card__title">'
                f'<button type="button" class="card__btn" id="v-{vid}" data-video="{vid}" data-title="{attr(t)}" data-meta="{attr(src + " · " + y)}"'
                f' data-thumb="{thumb}"{blocked}><span class="sr-only">播放：</span>{bx(t)}</button></h3></div></article>')
    ld = [person_ld()]
    page = head("關於阿財｜胡瑞財 Richer Hu", "胡瑞財（阿財）的經歷、得獎紀錄與訪談：從文化大學新聞系、世新廣電所到成立恭喜發財映画，2022 年獲東京國際短片影展最佳導演。",
                "about/", root, jsonld=ld)
    page += header(root, "about")
    page += f"""<main id="main">
<section class="page-hero">
  <div class="wrap about-hero">
    <div class="about-hero__photo reveal"><img src="{root}assets/img/richer-portrait.webp" alt="胡瑞財導演人像" width="1080" height="1080" fetchpriority="high"></div>
    <div class="reveal reveal-d1">
      <p class="eyebrow">About <i>✦</i> 關於</p>
      <h1 class="page-title">關於阿財<em>About</em></h1>
      <p class="page-lead">胡瑞財，大家叫他阿財。臺南出身的影像導演，恭喜發財映画 HOORAY PICTURES 創辦人。2012 年起執導 MV，十多年來累計超過 300 部 MV 與廣告作品，合作過林俊傑、王心凌、告五人、玖壹壹、梁靜茹、魏如萱等音樂人，以及 YAMAHA、中華汽車、Google、台灣啤酒、中租控股等品牌。</p>
      <dl class="facts">
        <div class="fact"><dt>暱稱</dt><dd>阿財</dd></div>
        <div class="fact"><dt>出身</dt><dd>臺南</dd></div>
        <div class="fact"><dt>學歷</dt><dd>{bx("世新大學廣電研究所 藝術創作碩士")}<br>{bx("中國文化大學新聞系")}</dd></div>
        <div class="fact"><dt>公司</dt><dd>{bx("恭喜發財映画 HOORAY PICTURES（2018）")}</dd></div>
        <div class="fact"><dt>作品類型</dt><dd>{bx("MV、品牌廣告、遊戲廣告、短片、演唱會影像")}</dd></div>
        <div class="fact"><dt>代表獎項</dt><dd>{bx("2022 東京國際短片影展 最佳導演")}</dd></div>
      </dl>
    </div>
  </div>
</section>

<section class="section section--paper" aria-labelledby="style-title">
  <div class="wrap two-col">
    <div class="reveal">
      <p class="eyebrow">Style <i>✦</i> 創作</p>
      <h2 class="sec-title" id="style-title">{bx("風格多變，")}<br>{bx("但總是在說人的故事")}</h2>
    </div>
    <div class="prose reveal reveal-d1">
      <p>阿財的作品很難用一種風格歸類：有〈帶我去找夜生活〉在城市夜色裡尋找自己的年輕人，有〈愛在夏天－盛夏之約〉的樂園實景，也有〈Will You Remember Me〉以警察為主角、源自 2014 年高雄氣爆的人間故事。Google 在 2018 年 Pixel 3 創作計畫的導演簡介裡，形容他風格多變、題材廣泛，擅長掌握敘事節奏、帶出人文色彩，也精於視覺強烈的奇幻與實驗類型，用實拍結合數位科技營造場面。</p>
      <p>他擅長把實景和精緻特效結合在一起，講究電影美學，也重視細膩的敘事。近年的作品開始結合 AI 製作片段，例如中租控股的企業形象影片；但他在「阿財導演筆記」裡也說，想多分享一些接地氣、有溫度、像「人類」做出來的影像。</p>
      <blockquote class="pull">我就是喜歡說故事，想要說故事，若沒有故事，我不知道我為什麼要拍MV。<cite>—— 胡瑞財，<a href="{URBANNOMAD}" target="_blank" rel="noopener">2018 城市遊牧影展座談〈當音樂遇上影像〉</a></cite></blockquote>
      <p>在同一場座談裡他也說，給他最大啟發的是身邊的人，所以他的 MV 片尾一定放上工作人員名單，就算只出現幾秒鐘。</p>
    </div>
  </div>
  <div class="wrap two-col" style="margin-top:clamp(84px, 11vw, 150px)">
    <div class="reveal"><p class="eyebrow">Timeline <i>✦</i> 年表</p><h2 class="sec-title" id="tl-title">年表<em>Timeline</em></h2></div>
    <ol class="timeline" aria-labelledby="tl-title">{tl}</ol>
  </div>
</section>

<section class="section" id="awards" aria-labelledby="aw-title">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow">Awards <i>✦</i> 得獎與入選</p><h2 class="sec-title" id="aw-title">得獎與入選<em>Awards &amp; Selections</em></h2></div></div>
    <ol class="awards">{aw}</ol>
    <p class="awards-legend" style="color:var(--mute-d)">重點獎項</p>
  </div>
</section>

<section class="section section--ink2" aria-labelledby="early-title">
  <div class="wrap two-col">
    <div class="reveal"><p class="eyebrow">Before &amp; Beyond <i>✦</i> 其他經歷</p><h2 class="sec-title" id="early-title">其他經歷<em>Credits</em></h2>
      <p class="sec-desc">執導之前與之外，阿財參與過的製作與計畫。</p></div>
    <ul class="credit-list reveal reveal-d1">{early}</ul>
  </div>
</section>

<section class="section" id="press" aria-labelledby="press-title">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow">Press <i>✦</i> 訪談與媒體</p><h2 class="sec-title" id="press-title">訪談與媒體<em>Press</em></h2></div></div>
    <div class="press-grid">{"".join(press_cards)}</div>
  </div>
</section>

<section class="section section--ink2" aria-labelledby="behind-title">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow">Behind the Scenes <i>✦</i> 片場</p><h2 class="sec-title" id="behind-title">片場與日常<em>Behind the Scenes</em></h2></div></div>
    {gallery_html(root)}
  </div>
</section>
</main>
"""
    page += cta(root)
    page += footer(root)
    write("about/index.html", page)


# ---------------------------------------------------------------- 英文頁
EN_FEATURED = [
    ("W9Fq1HC_5hg", "Accusefive — “Night Life. Take Us to the Light”", "Written and directed by Richer. 46M+ views on YouTube."),
    ("VS1lvYuW3LQ", "Cyndi Wang — 大眠", "Director's note: “You and I can't see the end — but I won't run away.”"),
    ("6Xu-TGL-_qk", "Accusefive — “Love in Summer” (盛夏之約, 2021)", "Shot on location in an amusement park; 20M+ views."),
    ("L8sE0uaQj60", "JJ Lin — “Eagle's Eye” micro-movie", "Shot in a Grand Canyon reservation closed to tourists, with the help of a Native American chief."),
    ("ELad7LYiuMo", "INF — “Translate.” (觀落陰)", "Best Director, Tokyo International Short Film Festival 2022."),
    ("Qly4kNtckkg", "Nicky Lee — “Will You Remember Me”", "Inspired by first responders of the 2014 Kaohsiung gas explosions."),
    ("jd3LfcI4HvE", "Men Envy Children — “Road Trip”", "Coastal highways, backlight and sea breeze: a road trip with no plan."),
    ("aF2Ow7QEsP8", "Uni-President Mai Hsiang tea — “Big Can” (配大罐篇)", "An original-song commercial with a youthful school ensemble; 12.5M+ views."),
    ("saiJbqHBuew", "Waa Wei — “Only You”", "Director's note: “So many strange pearls, shining.”"),
]
EN_ROAD = {  # 汽機車廣告的英文標題（括號內為原篇名）
    "p5Uhb4xKZ_E": "YAMAHA FORCE — “EDM” (電音篇)",
    "B-wc4W6GWa0": "YAMAHA Limi — “Dare to Be Cool” (敢帥篇)",
    "Lt5HbuEpZQM": "YAMAHA Cygnus — 勁未來 music video, feat. 艾文",
    "X-JoyOdaV4I": "China Motor Veryca — “The Big One” (大ㄟ篇)",
    "7uc40x-m0lQ": "China Motor — “I've Got This” (我來篇)",
    "cpicZqEpI7Q": "China Motor — “Buying a Bed” (買床篇)",
    "A6wyT4teWM8": "Car Plus — “On the Road” (說走就走)",
    "WqkdhD9abSQ": "Eve Ai — “Guess I'm Pretty Good”, 2017 Toyota Prius c theme song",
    "s7Vao61aufo": "Chailease — “Key Strength for Every Key Era” (corporate film)",
}


def build_en():
    root = "../"
    feats = []
    for k, (i, t, n) in enumerate(EN_FEATURED):
        w = dict(W[i])
        w["title"] = t
        w["note"] = ""
        feats.append(card(w, root, note=E(n), big=(k == 0), en=True))
    road = []
    for i in ROAD:
        w = dict(W[i])
        w["title"] = EN_ROAD[i]
        w["note"] = ""
        road.append(card(w, root, chips=True, en=True))
    aw_en = [
        ("2022", "Best Director — Tokyo International Short Film Festival", "INF “Translate.”"),
        ("2022", "Best Narrative Short — Buenos Aires International Film Festival", "INF “Translate.”"),
        ("2020", "Times Advertising Awards (43rd) — Merit, Digital Marketing", "Style ergonomic chair, “Who's the Kidnapper?”"),
        ("2019", "ROI Festival (金投賞) Brand Creative Competition — 3rd Place", "Country Garden “Mars”"),
        ("2018", "LAIFF Awards — Best Music Video, Finalist", "Nicky Lee “Stay”"),
        ("2017", "MOD Golden Short Film Competition — Grand Prize (NT$1,000,000)", "Short film “Please Come Home”"),
        ("2017", "4A Creative Awards — Merit, Best Film Copywriting", "Fantasy Zhu Xian “She's Just Like You”"),
        ("2017", "The Accolade Global Film Competition — Award of Excellence", "“Memories of Dreams”"),
    ]
    aw = "".join(f'<li class="award award--key"><time>{y}</time><h3>{E(a)}</h3><p>{E(w)}</p></li>' for y, a, w in aw_en)
    page = head("Richer Hu (胡瑞財) — Music Video & Commercial Director, Taiwan",
                "Richer Hu is a Taiwanese director of 300+ music videos and commercials for JJ Lin, Cyndi Wang, Accusefive and more. Best Director, Tokyo International Short Film Festival 2022.",
                "en/", root, lang="en", jsonld=[person_ld()], alt_en="en/", alt_zh="")
    page += header(root, "home", en=True)
    page += f"""<main id="main">
<section class="hero" aria-labelledby="hero-title">
  <div class="wrap">
    <div class="hero__copy">
      <p class="eyebrow">Director <i>✦</i> Hooray Pictures</p>
      <h1 class="hero__name" id="hero-title"><img src="{root}assets/img/name.svg" alt="胡瑞財 Richer Hu" width="840" height="300" fetchpriority="high"><img class="hero__seal" src="{root}assets/img/seal.svg?v={ver("assets/img/seal.svg")}" alt="" width="88" height="88"></h1>
      <p class="hero__en">Richer Hu<span>Film &amp; Music Video Director</span></p>
      <p class="hero__tag" lang="en" style="letter-spacing:.02em;font-family:var(--latin);font-style:italic;font-weight:400;font-size:clamp(26px,2.8vw,36px)">Turning music into images, and images into stories.</p>
      <p class="hero__lead">Known to friends and crews as “Ah-Tsai”, Richer Hu is a director from Tainan, Taiwan. Since 2012 he has directed more than 300 music videos and commercials — for artists such as JJ Lin, Cyndi Wang, Accusefive and Nine One One, and brands such as YAMAHA, Google and China Motor Corporation — and founded his own studio, Hooray Pictures (恭喜發財映画), in 2018.</p>
      <div class="hero__cta"><a class="btn btn--red" href="#works">Selected works {ICON["arrow"]}</a><a class="btn btn--ghost" href="#about">About</a></div>
    </div>
    <div class="hero__photo"><img src="{root}assets/img/richer-hero.webp" alt="Portrait of director Richer Hu in a red hooded jacket" width="767" height="1167" fetchpriority="high"></div>
  </div>
</section>

<section class="section" id="works" aria-labelledby="works-title">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow">Selected Works</p><h2 class="sec-title" id="works-title" style="letter-spacing:.01em">Selected Works</h2></div>
      <a class="link-more" href="{root}works/">All {len(WORKS)} works {ICON["arrow"]}</a></div>
    <div class="feature-grid">{"".join(feats)}</div>
  </div>
</section>

<section class="section section--paper" aria-labelledby="road-title">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow">On the Road</p><h2 class="sec-title" id="road-title" style="letter-spacing:.01em">Automotive &amp; Mobility</h2>
      <p class="sec-desc">Commercials for YAMAHA scooters, CMC (China Motor Corporation), Car Plus car rental and Chailease. Each one has its full-length and short cut versions.</p></div></div>
    <div class="road-grid">{"".join(road)}</div>
  </div>
</section>

<section class="section" id="about" aria-labelledby="about-title">
  <div class="wrap intro">
    <div class="intro__photo"><img src="{root}assets/img/richer-portrait.webp" alt="Richer Hu in a cap and dark jacket" width="1080" height="1080" loading="lazy"></div>
    <div>
      <p class="eyebrow">About</p>
      <h2 class="sec-title" id="about-title" style="letter-spacing:.01em">A storyteller from journalism school</h2>
      <div class="prose" style="margin-top:28px">
        <p>Richer studied journalism at Chinese Culture University and earned an MFA from Shih Hsin University's Graduate Institute of Radio, Television &amp; Film. As a student he worked on award-winning films, including the PTS television film 《雨》, as production coordinator and co-editor.</p>
        <p>His style shifts from project to project — a newcomer finding their own way through the city at night in Accusefive's “Night Life” (which he also wrote), the theme-park summer of “Love in Summer – 盛夏之約”, the heartbreaking police drama of Nicky Lee's “Will You Remember Me”. He likes to combine real locations with refined visual effects, cinematic aesthetics and intimate storytelling.</p>
        <p>In 2026 he started writing <i>Director's Notes</i> on Instagram, revisiting each music video and the people who made it.</p>
      </div>
    </div>
  </div>
</section>

<section class="section section--paper" aria-labelledby="awards-title">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow">Awards</p><h2 class="sec-title" id="awards-title" style="letter-spacing:.01em">Awards &amp; Recognition</h2></div>
      <a class="link-more" href="{root}about/#awards">Full list (Chinese) {ICON["arrow"]}</a></div>
    <ol class="awards">{aw}</ol>
  </div>
</section>
</main>
"""
    page += cta(root, en=True)
    page += footer(root, en=True)
    write("en/index.html", page)


def build_misc():
    root = "/richer-hu/"
    page = head("找不到頁面｜胡瑞財 Richer Hu", "找不到這個頁面。", "404.html", root, noindex=True)
    page += header(root, "")
    page += f"""<main id="main"><section class="page-hero" style="min-height:70vh"><div class="wrap">
<p class="eyebrow">404</p><h1 class="page-title">{bx("找不到這個頁面")}</h1>
<p class="page-lead">這個網址可能已經改變。回到首頁看看阿財的作品吧。</p>
<div class="hero__cta"><a class="btn btn--red" href="{root}">回到首頁</a><a class="btn btn--ghost" href="{root}works/">全部作品</a></div>
</div></section></main>
"""
    page += footer(root)
    write("404.html", page)
    urls = ["", "works/", "about/", "en/"]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{BASE}{u}</loc><lastmod>{TODAY}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")
    write(".nojekyll", "")


def main():
    build_home()
    build_works()
    build_about()
    build_en()
    build_misc()
    used = {w["id"] for w in WORKS}
    extra = [p for p in (ROOT / "assets" / "thumbs").glob("*.webp") if p.stem not in used]
    for p in extra:
        p.unlink()
    print("built; removed unused thumbs:", len(extra), "| works:", len(WORKS), "| views:", TOTAL_VIEWS,
          "| no-embed:", len(NOEMBED))


if __name__ == "__main__":
    main()
