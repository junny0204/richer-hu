/* 胡瑞財 Richer Hu — 網站互動：頁首、選單、進場動畫、數字、影片燈箱、作品篩選 */
(() => {
  const d = document;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const L = d.documentElement.lang.startsWith("en")
    ? { main: "Main", close: "Close", yt: "Watch on YouTube ↗", play: "Play" }
    : { main: "正片", close: "關閉", yt: "在 YouTube 觀看 ↗", play: "播放" };

  /* 頁首：捲動後加底色 */
  const head = d.querySelector(".site-head");
  const onScroll = () => head && head.classList.toggle("is-solid", scrollY > 30);
  onScroll();
  addEventListener("scroll", onScroll, { passive: true });

  /* 手機選單 */
  const menuBtn = d.querySelector(".menu-btn");
  const setNav = (open) => {
    d.body.classList.toggle("nav-open", open);
    if (menuBtn) menuBtn.setAttribute("aria-expanded", String(open));
  };
  if (menuBtn) menuBtn.addEventListener("click", () => setNav(!d.body.classList.contains("nav-open")));
  d.querySelectorAll(".nav a").forEach((a) => a.addEventListener("click", () => setNav(false)));

  /* 進場動畫 */
  const reveals = d.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && !reduce) {
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
    }), { rootMargin: "0px 0px -6% 0px" });
    reveals.forEach((el) => io.observe(el));
  } else reveals.forEach((el) => el.classList.add("is-in"));

  /* 數字跑動 */
  const counters = d.querySelectorAll("[data-count]");
  const runCount = (el) => {
    const end = parseFloat(el.dataset.count), dec = +(el.dataset.dec || 0), t0 = performance.now(), dur = 1500;
    const step = (t) => {
      const p = Math.min(1, (t - t0) / dur), v = end * (1 - Math.pow(1 - p, 3));
      el.textContent = v.toFixed(dec);
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };
  if ("IntersectionObserver" in window && !reduce) {
    const cio = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { runCount(e.target); cio.unobserve(e.target); }
    }), { threshold: .6 });
    counters.forEach((el) => cio.observe(el));
  }

  /* 影片燈箱 */
  const lb = d.getElementById("lightbox");
  if (lb) {
    const frame = lb.querySelector(".lightbox__frame");
    const title = lb.querySelector(".lightbox__title");
    const meta = lb.querySelector(".lightbox__meta");
    const note = lb.querySelector(".lightbox__note");
    const chips = lb.querySelector(".chips");
    const yt = lb.querySelector(".lightbox__yt");
    const closeBtn = lb.querySelector(".lightbox__close");
    let lastFocus = null;

    const play = (id, label) => {
      frame.innerHTML = "";
      const f = d.createElement("iframe");
      f.src = `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0&playsinline=1`;
      f.title = `${title.textContent}${label ? "（" + label + "）" : ""}`;
      f.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
      f.allowFullscreen = true;
      frame.appendChild(f);
      yt.href = `https://www.youtube.com/watch?v=${id}`;
      chips.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", String(c.dataset.id === id)));
    };

    const open = (btn, startId) => {
      lastFocus = btn;
      const vers = JSON.parse(btn.dataset.versions || "[]");
      title.textContent = btn.dataset.title || "";
      meta.textContent = btn.dataset.meta || "";
      note.textContent = btn.dataset.note || "";
      note.hidden = !btn.dataset.note;
      chips.innerHTML = "";
      if (vers.length) {
        [{ id: btn.dataset.video, label: btn.dataset.mainLabel || L.main }, ...vers].forEach((v) => {
          const c = d.createElement("button");
          c.type = "button"; c.className = "chip"; c.dataset.id = v.id; c.textContent = v.label;
          c.addEventListener("click", () => play(v.id, v.label));
          chips.appendChild(c);
        });
      }
      chips.hidden = !vers.length;
      lb.hidden = false;
      d.body.classList.add("lb-open");
      const startLabel = (vers.find((v) => v.id === startId) || {}).label;
      play(startId || btn.dataset.video, startLabel);
      closeBtn.focus();
    };

    const close = () => {
      lb.hidden = true;
      frame.innerHTML = "";
      d.body.classList.remove("lb-open");
      if (lastFocus) lastFocus.focus();
    };

    d.addEventListener("click", (e) => {
      const ver = e.target.closest("[data-open]");
      if (ver) {
        const main = d.getElementById(ver.dataset.open);
        if (main) { e.preventDefault(); open(main, ver.dataset.start); }
        return;
      }
      const btn = e.target.closest("[data-video]");
      if (btn && !lb.contains(btn)) { e.preventDefault(); open(btn, btn.dataset.video); }
    });
    closeBtn.addEventListener("click", close);
    lb.addEventListener("click", (e) => { if (e.target === lb) close(); });
    d.addEventListener("keydown", (e) => {
      if (lb.hidden) return;
      if (e.key === "Escape") close();
      if (e.key === "Tab") { /* 焦點留在燈箱內 */
        const f = [...lb.querySelectorAll("button, a[href], iframe")].filter((x) => !x.closest("[hidden]"));
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && d.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && d.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
  }

  /* 作品頁：分類、搜尋、排序，狀態寫進網址 */
  const grid = d.querySelector(".works-grid");
  if (grid) {
    const cards = [...grid.querySelectorAll(".card")];
    const tabs = d.querySelectorAll(".tab");
    const q = d.getElementById("q"), sort = d.getElementById("sort");
    const count = d.getElementById("count"), empty = d.querySelector(".empty");
    const params = new URLSearchParams(location.search);
    let cat = params.get("cat") || "all";
    if (![...tabs].some((t) => t.dataset.cat === cat)) cat = "all";
    q.value = params.get("q") || "";
    if (params.get("sort")) sort.value = params.get("sort");
    const norm = (s) => s.toLowerCase().replace(/\s+/g, "");
    const by = {
      new: (a, b) => b.dataset.date.localeCompare(a.dataset.date),
      old: (a, b) => a.dataset.date.localeCompare(b.dataset.date),
      hot: (a, b) => b.dataset.views - a.dataset.views,
    };
    const apply = (push) => {
      const term = norm(q.value);
      cards.sort(by[sort.value] || by.new).forEach((c) => grid.appendChild(c));
      let n = 0;
      cards.forEach((c) => {
        const ok = (cat === "all" || c.dataset.cat === cat) && (!term || c.dataset.q.includes(term));
        c.hidden = !ok;
        if (ok) n++;
      });
      count.textContent = n;
      empty.hidden = n > 0;
      tabs.forEach((t) => t.setAttribute("aria-pressed", String(t.dataset.cat === cat)));
      if (push !== false) {
        const p = new URLSearchParams();
        if (cat !== "all") p.set("cat", cat);
        if (q.value.trim()) p.set("q", q.value.trim());
        if (sort.value !== "new") p.set("sort", sort.value);
        history.replaceState(null, "", (p.toString() ? "?" + p : location.pathname) + location.hash);
      }
    };
    tabs.forEach((t) => t.addEventListener("click", () => { cat = t.dataset.cat; apply(); }));
    q.addEventListener("input", () => apply());
    sort.addEventListener("change", () => apply());
    d.querySelectorAll("[data-reset]").forEach((b) => b.addEventListener("click", () => { cat = "all"; q.value = ""; apply(); }));
    apply(false);
  }
})();
