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

純靜態網站（HTML、CSS、少量 JavaScript），不需要建置工具，GitHub Pages 直接發布 `main` 分支根目錄。

```
index.html, works/, about/, en/, 404.html   ← 由 tools/build.py 產生
assets/css/style.css                         ← 樣式
assets/js/main.js                            ← 選單、進場動畫、數字動畫、影片燈箱、作品篩選
assets/thumbs/*.webp                         ← 作品縮圖（640×360，取自 YouTube 縮圖）
assets/img/                                  ← 人像、片場照片、毛筆字標誌、分享預覽圖
data/works.json                              ← 作品資料
tools/                                       ← 產生網站與素材的腳本
```

## 修改內容

文案、精選作品、得獎、年表都寫在 `tools/build.py` 的「內容」區，改完執行：

```
python tools/build.py
```

會重新產生所有 HTML、`sitemap.xml`、`robots.txt`，並刪除沒用到的縮圖。

作品資料 `data/works.json` 整理自胡瑞財的 YouTube 作品清單（[播放清單](https://www.youtube.com/playlist?list=PLAjamVOSbwTV3yYBs1bAeBeNCo58SQiRI)）。`tools/build_data.py` 記錄了分類修正、同一支廣告各秒數版本的合併與顯示名稱；新增作品時可以直接編輯 `works.json`，欄位如下：

```json
{"id": "YouTube 影片 ID", "cat": "mv|ad|game|film|other", "title": "顯示名稱", "a": "歌手或品牌", "b": "歌名或篇名",
 "note": "副標", "role": "導演", "year": 2026, "date": "20260101", "dur": 240, "views": 123456,
 "versions": [{"id": "其他版本 ID", "label": "15 秒", "dur": 15}], "main": "正片"}
```

縮圖放在 `assets/thumbs/<id>.webp`。

## 素材說明

- 影片皆以 youtube-nocookie 嵌入播放，著作權屬各權利人所有；觀看次數為建置當日的 YouTube 數字。
- 人像與片場照片取自胡瑞財 Instagram [@hooray_richer](https://www.instagram.com/hooray_richer/) 與提案簡報。
- 毛筆字「胡瑞財」與印章「財」以[李羽菲行草](https://github.com/funshare1997/lee-yu-fei-xingcao)排版後轉成 SVG（`tools/make_brand.py`），網站不含字型檔。
- 網頁字型：Noto Serif TC、Noto Sans TC、Instrument Serif、JetBrains Mono（Google Fonts）。
