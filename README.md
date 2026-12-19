# 胡瑞財 Richer Hu｜導演作品網站

MV、廣告、短片導演胡瑞財（阿財）的介紹網站：作品、經歷、得獎、導演筆記與合作聯絡。

網站：https://junny0204.github.io/richer-hu/

## 頁面

| 路徑 | 內容 |
|---|---|
| `/` | 首頁：精選作品、汽機車廣告（在路上）、MV 牆、導演筆記、得獎、合作品牌、片場照片 |
| `/works/` | 全部 221 支公開作品，可依類別篩選、搜尋、排序，網址參數 `?cat=mv&q=告五人&sort=hot` |
| `/about/` | 經歷、年表、完整得獎與入選紀錄、訪談 |
| `/en/` | English summary |

## 結構

純靜態網站（HTML、CSS、少量 JavaScript），GitHub Pages 直接發布 `main` 分支根目錄；HTML 由 Python 腳本產生後一起提交。

```
index.html, works/, about/, en/, 404.html   ← 由 tools/build.py 產生
assets/css/style.css                         ← 樣式
assets/js/main.js                            ← 選單、進場動畫、數字動畫、影片燈箱、作品篩選
assets/fonts/*.woff2                         ← 子集化後的網頁字型（tools/subset_fonts.py 產生）與 OFL 授權
assets/thumbs/*.webp                         ← 作品縮圖（640×360，取自 YouTube 縮圖）
assets/img/                                  ← 人像、片場照片、公司 Logo（SVG）、毛筆字名字、分享預覽圖
data/works.json                              ← 作品資料
data/noembed.json                            ← 影片擁有者不允許在其他網站播放的影片（tools/check_embed.py 產生）
tools/                                       ← 產生網站與素材的腳本
tools/brand-src/                             ← 公司 Logo 原檔（向量化的來源）
```

## 修改內容

文案、精選作品、得獎、年表都寫在 `tools/build.py` 的「內容」區。需要 Python 3.10 以上與：

```
pip install budoux playwright fonttools brotli
python -m playwright install chromium
```

改完依序執行：

```
python tools/check_embed.py    # 新增作品時：查哪些影片不允許在其他網站播放（用 YouTube oEmbed，不需要金鑰）
python tools/build.py          # 產生所有 HTML、sitemap.xml、robots.txt，刪除沒用到的縮圖
python tools/subset_fonts.py   # 文案出現新的字時：依實際用字重做字型子集，最後會自動再跑一次 build.py
```

Logo 有更新時：把新的原檔換掉 `tools/brand-src/hooray-pictures-logo.png`，再執行 `python tools/trace_logo.py`（另需 `pip install potracer opencv-python-headless scipy`）與 `python tools/make_brand.py`（重做分享預覽圖，參數寫在檔案開頭）。

- 只改樣式（`style.css`、`main.js`）也要跑 `build.py`：網頁引用檔案時帶著內容雜湊 `?v=`，訪客才會拿到新版，不會用到快取裡的舊檔。
- 沒跑 `subset_fonts.py` 的新字會用訪客電腦的系統字型顯示（不會變方塊），只是字體不一致。原始字型放在 `tools/fonts-src/`（太大，不進 git），下載位置寫在 `subset_fonts.py` 開頭。
- 中文標題用 [BudouX](https://github.com/google/budoux) 依詞組加上可斷行的位置（`<wbr>`），配合 CSS `word-break: keep-all`，避免「夜生／活」這種斷法。人名、品牌、作品名不拆，清單在 `build.py` 的 `KEEP`，看到斷錯的詞就加進去。

作品資料 `data/works.json` 整理自胡瑞財的 YouTube 作品清單（[播放清單](https://www.youtube.com/playlist?list=PLAjamVOSbwTV3yYBs1bAeBeNCo58SQiRI)）。`tools/build_data.py` 記錄了分類修正、同一支廣告各秒數版本的合併與顯示名稱；新增作品時可以直接編輯 `works.json`，欄位如下：

```json
{"id": "YouTube 影片 ID", "cat": "mv|ad|game|film|other", "title": "顯示名稱", "a": "歌手或品牌", "b": "歌名或篇名",
 "note": "副標", "role": "導演", "year": 2026, "date": "20260101", "dur": 240, "views": 123456,
 "versions": [{"id": "其他版本 ID", "label": "15 秒", "dur": 15}], "main": "正片"}
```

縮圖放在 `assets/thumbs/<id>.webp`。

## 素材說明

- 影片皆以 youtube-nocookie 嵌入播放，著作權屬各權利人所有；觀看次數為建置當日的 YouTube 數字。
- 有 31 支影片（多為遊戲與品牌廣告）的擁有者關閉了外站播放，燈箱改顯示縮圖與「到 YouTube 觀看」按鈕，清單在 `data/noembed.json`。
- 人像與片場照片取自胡瑞財 Instagram [@hooray_richer](https://www.instagram.com/hooray_richer/) 與提案簡報。
- 頁首、頁尾、網站圖示與聯絡區浮水印用的是恭喜發財映画 HOORAY PICTURES 的正式 Logo。原檔是 YouTube 頻道「胡瑞財導演」頭像的原始上傳檔（1755×1760），以 potrace 描成向量（`tools/trace_logo.py`），渲染回原尺寸比對，非反鋸齒像素只有約 0.04% 不同。90px 以下的位置用「圓圈＋財」，因為 HOORAY PICTURES 字樣縮到那麼小只剩一道細線；完整 Logo 在 `assets/img/logo.svg`。
- 毛筆字「胡瑞財」以[李羽菲行草](https://github.com/funshare1997/lee-yu-fei-xingcao)排版後轉成 SVG（`tools/make_brand.py`），網站不含這套字型檔。
- 網頁字型：Noto Serif TC、Noto Sans TC、Instrument Serif、JetBrains Mono，皆為 SIL Open Font License 1.1（全文在 `assets/fonts/OFL-*.txt`）。字型檔放在網站自己的主機上，只保留網站用到的字，全站約 500 KB，不向 Google Fonts 或其他第三方載入。
