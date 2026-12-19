"""檢查哪些 YouTube 影片被上傳者關閉了「允許嵌入」，結果寫進 data/noembed.json。

  python tools/check_embed.py

用 YouTube 的 oEmbed 端點判斷：回 401 代表影片擁有者不允許在其他網站播放，
燈箱遇到這些影片會改顯示縮圖與「到 YouTube 觀看」按鈕，不讓訪客看到 YouTube 的錯誤畫面。
新增作品後重跑一次，再執行 tools/build.py。

注意：唱片公司的 MV 在自動化瀏覽器（Playwright 等）裡常回傳錯誤 150，
但一般訪客的瀏覽器可以正常播放；那不是這裡要找的情況，以 oEmbed 為準。
"""
import json
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def video_ids():
    works = json.loads((ROOT / "data" / "works.json").read_text(encoding="utf-8"))
    ids = []
    for w in works:
        ids.append(w["id"])
        ids += [v["id"] for v in w["versions"]]
    sys.path.insert(0, str(ROOT / "tools"))
    import build  # 關於頁「訪談與媒體」的影片
    ids += [p[4] for p in build.PRESS if p[4]]
    return ids


def status(vid):
    url = f"https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v={vid}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (embed check)"})
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
        except OSError:
            continue
    return None


def main():
    ids = video_ids()
    with ThreadPoolExecutor(8) as ex:
        res = dict(zip(ids, ex.map(status, ids)))
    blocked = sorted(i for i, s in res.items() if s == 401)
    missing = sorted(i for i, s in res.items() if s in (403, 404))
    failed = sorted(i for i, s in res.items() if s is None)
    if failed:
        sys.exit(f"{len(failed)} 支查詢失敗（網路問題？），沒有更新檔案：{failed[:10]}")
    (ROOT / "data" / "noembed.json").write_text(json.dumps(blocked, indent=1) + "\n", encoding="utf-8")
    print(f"檢查 {len(ids)} 支：{len(blocked)} 支不允許嵌入，已寫入 data/noembed.json")
    if missing:
        print(f"注意：{len(missing)} 支已刪除或設為私人：{missing}")


if __name__ == "__main__":
    main()
