// Проверка нового интерфейса в браузере: размеры окна × масштаб Windows × язык × тема.
// Ищет: обрезанный текст (без многоточия), налезающие надписи, горизонтальную прокрутку,
// ошибки JavaScript. Скриншоты — в папку out.
//   node tools/web_matrix.js out [--quick]
// Нужны: Node с Playwright, Python (tools/webui_dev.py поднимает страницу с демо-данными).
const pw = require("playwright");
const ENGINE = process.env.BROWSER || "chromium";      // webkit — движок Safari, как окно программы на Mac
const { spawn } = require("child_process");
const path = require("path");
const fs = require("fs");

const ROOT = path.join(__dirname, "..");
const out = process.argv[2] || "web-screens";
const quick = process.argv.includes("--quick");
fs.mkdirSync(out, { recursive: true });

// окно программы в CSS-пикселях = экран (без панели задач и рамки) / масштаб Windows
// Mac (Retina ×2): MacBook Air 13 — 2880×1800 (1440×900 точек), MacBook Pro 14 — 3024×1964 (1512×982)
// Windows: самые частые экраны ноутбуков и мониторов и масштабы, которые Windows предлагает для них (100–300%)
const SCREENS = [[2880, 1800, 2], [3024, 1964, 2],
  [1280, 720, 1], [1280, 800, 1], [1366, 768, 1], [1366, 768, 1.25], [1440, 900, 1], [1536, 864, 1], [1536, 864, 1.25], [1600, 900, 1],
  [1680, 1050, 1], [1920, 1080, 1], [1920, 1080, 1.25], [1920, 1080, 1.5], [1920, 1200, 1.25], [1920, 1200, 1.5],
  [2560, 1440, 1], [2560, 1440, 1.25], [2560, 1440, 1.5], [2560, 1600, 1.5], [2560, 1600, 2], [2880, 1920, 2],
  [3840, 2160, 1.5], [3840, 2160, 2], [3840, 2160, 2.5], [3840, 2160, 3]];
const opt = k => { const a = process.argv.find(x => x.startsWith(`--${k}=`)); return a && a.split("=")[1].split(","); };
const LANGS = opt("langs") || (quick ? ["ru"] : ["ru", "en", "uk"]);
const THEMES = opt("themes") || (quick ? ["light"] : ["light", "dark", "night", "mint", "graphite"]);
const ONLY = opt("screens");
const ZOOMS = (opt("zooms") || ["1"]).map(Number);   // масштаб в программе (кнопки − и +)            // например --screens=1366x768@1.25,1920x1080@1

function server(lang, port) {
  const p = spawn(process.env.PYTHON || "python3", ["-u", path.join(ROOT, "tools", "webui_dev.py"), "--demo", "--port", String(port), "--lang", lang],
    { stdio: ["ignore", "pipe", "inherit"], env: { ...process.env, PYTHONUNBUFFERED: "1" } });
  return new Promise((res, rej) => {
    const t = setTimeout(() => { p.kill(); rej(new Error("страница с демо-данными не запустилась за 60 с")); }, 60000);
    p.stdout.on("data", d => { if (String(d).includes("http")) { clearTimeout(t); res(p); } });
    p.on("exit", c => { clearTimeout(t); rej(new Error("webui_dev.py завершился с кодом " + c)); });
  });
}

// аудит страницы (выполняется в браузере)
function audit() {
  const probs = [];
  const vw = document.documentElement.clientWidth;
  if (document.documentElement.scrollWidth > vw + 1) probs.push(`горизонтальная прокрутка страницы (${document.documentElement.scrollWidth} > ${vw})`);
  const vh = window.innerHeight;
  const app = document.querySelector("#app").getBoundingClientRect();
  if (app.bottom > vh + 2) probs.push(`окно выше экрана: низ на ${Math.round(app.bottom)}, а высота ${vh}`);
  const foot = document.querySelector("#conn")?.getBoundingClientRect();
  if (foot && (foot.bottom > vh + 2 || foot.height < 10)) probs.push(`строка состояния не видна (низ ${Math.round(foot.bottom)} из ${vh})`);
  const tabs = document.querySelector("#tabs");
  if (tabs && tabs.scrollWidth > tabs.clientWidth + 2) probs.push("вкладки не помещаются по ширине");
  const det = document.querySelector(".p3-det"), lst = document.querySelector(".p3-list");
  if (det && det.offsetParent && document.querySelector(".p3") && getComputedStyle(document.querySelector(".p3")).display === "grid") {
    if (det.clientWidth < 380) probs.push(`подробностям мало места: ${det.clientWidth} px`);
    if (lst && lst.clientWidth < 200) probs.push(`списку деталей мало места: ${lst.clientWidth} px`);
  }
  const tb = document.querySelector(".p3-tb");
  if (tb && tb.offsetParent) { const bs = [...tb.querySelectorAll(".btn")].map(b => b.getBoundingClientRect());
    if (bs.some(b => b.right > tb.getBoundingClientRect().right + 1)) probs.push("кнопки в заголовке подробностей не помещаются"); }
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && +s.opacity !== 0; };
  const leaves = [];
  const modalOpen = !document.querySelector("#modal").hidden;
  for (const el of document.querySelectorAll(modalOpen ? "#modal *" : "#app *")) {
    if (!vis(el) || el.closest("[hidden]") || el.closest("svg") || el.closest(".sr-only")) continue;
    if (el.closest("details:not([open]) > :not(summary)")) continue;      // свёрнутое содержимое <details> не рисуется   // .sr-only — только для экранного диктора
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    const s = getComputedStyle(el);
    // обрезано без многоточия (кроме прокручиваемых блоков, полей ввода и графика)
    const scrollable = /(auto|scroll)/.test(s.overflowX) || /(auto|scroll)/.test(s.overflowY) || el.matches("input,textarea,select,pre,.chart,.chart *");
    if (own && !scrollable && s.textOverflow !== "ellipsis") {
      if (el.scrollWidth > el.clientWidth + 2 && s.overflowX !== "visible") probs.push(`обрезан по ширине: «${el.textContent.trim().slice(0, 40)}»`);
      if (el.scrollHeight > el.clientHeight + 2 && s.overflowY !== "visible" && s.overflowY !== "clip") probs.push(`обрезан по высоте: «${el.textContent.trim().slice(0, 40)}»`);
    }
    // выходит за край своего прокручиваемого контейнера или окна по горизонтали
    if (own) {
      const r = el.getBoundingClientRect();
      let p = el.parentElement, box = { left: 0, right: vw };
      while (p) { const ps = getComputedStyle(p); if (/(auto|scroll|hidden)/.test(ps.overflowX)) { const pr = p.getBoundingClientRect(); box = { left: Math.max(box.left, pr.left), right: Math.min(box.right, pr.right) }; } p = p.parentElement; }
      let ell = false; for (let a = el; a; a = a.parentElement) if (getComputedStyle(a).textOverflow === "ellipsis") { ell = true; break; }
      if ((r.right > box.right + 2 || r.left < box.left - 2) && !ell) probs.push(`за краем: «${el.textContent.trim().slice(0, 40)}»`);
      // видимая часть: прямоугольники строк, обрезанные прокручиваемыми контейнерами
      const clip = []; let q = el.parentElement;
      while (q) { if (getComputedStyle(q).overflowY !== "visible" || getComputedStyle(q).overflowX !== "visible") clip.push(q.getBoundingClientRect()); q = q.parentElement; }
      // закреплённая полоса с кнопками закрывает прокрученный под неё текст — это не наложение
      const tbar = el.closest(".p3-det") && !el.closest(".p3-tb") ? document.querySelector(".p3-tb")?.getBoundingClientRect() : null;
      const rects = [...el.getClientRects()].map(r => {
        let L = r.left, T = r.top, R = r.right, B = r.bottom;
        if (tbar) T = Math.max(T, tbar.bottom);
        for (const c of clip) { L = Math.max(L, c.left); T = Math.max(T, c.top); R = Math.min(R, c.right); B = Math.min(B, c.bottom); }
        return { left: L, top: T, right: R, bottom: B };
      }).filter(r => r.right - r.left > 1 && r.bottom - r.top > 1);
      if (rects.length) leaves.push([el, rects]);
    }
  }
  // налезающие надписи (не вложенные друг в друга)
  for (let i = 0; i < leaves.length; i++) for (let j = i + 1; j < leaves.length; j++) {
    const [a, ras] = leaves[i], [b, rbs] = leaves[j];
    if (a.contains(b) || b.contains(a)) continue;
    const hit = ras.some(ra => rbs.some(rb => Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left) > 3 &&
                                             Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top) > 3));
    if (hit) probs.push(`налезают: «${a.textContent.trim().slice(0, 25)}» и «${b.textContent.trim().slice(0, 25)}»`);
  }
  return [...new Set(probs)].slice(0, 15);
}

(async () => {
  const browser = await pw[ENGINE].launch(process.env.CHANNEL ? { channel: process.env.CHANNEL } : {});
  let bad = 0, port = 8790;
  for (const lang of LANGS) {
    const srv = await server(lang, ++port);
    const url = `http://127.0.0.1:${port}/index.html`;
    for (const theme of THEMES) {
      let screens = theme === THEMES[0] || opt("screens") ? SCREENS : [[1366, 768, 1.25]];
      if (ONLY) screens = screens.filter(([w, h, d]) => ONLY.includes(`${w}x${h}@${d}`));
      for (const [sw, sh, dpr] of screens) for (const zoom of ZOOMS) {
        const w = Math.round((sw - 16) / dpr), h = Math.round((sh - 48 - 40) / dpr);   // рамка, панель задач, заголовок
        const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: dpr });
        const pg = await ctx.newPage();
        const errs = [];
        // WebKit сообщает «access control checks», когда обрывает запрос тестового сервера при перезагрузке
        // страницы. В программе этого запроса нет (окно говорит с программой напрямую) — это не ошибка интерфейса.
        const aborted = msg => /\/api\/\w+ due to access control checks/.test(msg);
        pg.on("pageerror", e => { if (!aborted(e.message)) errs.push("JS: " + e.message); });
        pg.on("console", m => { if (m.type() === "error" && !aborted(m.text())) errs.push("console: " + m.text()); });
        await pg.addInitScript("window.SPLASH_MS = 0");
        await pg.goto(url);
        await pg.waitForSelector("#app:not([hidden])");
        await pg.evaluate(t => fetch("/api/set_setting", { method: "POST", body: JSON.stringify(["theme", t]) }), theme);
        await pg.evaluate(z => fetch("/api/set_setting", { method: "POST", body: JSON.stringify(["zoom", z]) }), zoom);
        await pg.reload(); await pg.waitForSelector("#app:not([hidden])"); await pg.waitForTimeout(900);
        const tag = `${sw}x${sh}@${dpr * 100}%_z${zoom}_${lang}_${theme}_${ENGINE}`;
        const probs = [];
        for (const v of ["phone", "parts", "logs", "history", "kb"]) {
          await pg.click(`#tab-${v}`); await pg.waitForTimeout(450);
          for (const p of await pg.evaluate(audit)) probs.push(`${v}: ${p}`);
          if (v === "phone" || v === "parts") {
            await pg.evaluate(() => ["#view-phone", "#view-parts", ".p3", ".p3-scroll", ".p3-det"].forEach(q => document.querySelector(q)?.scrollTo(0, 1e6))); await pg.waitForTimeout(200);
            for (const p of await pg.evaluate(audit)) probs.push(`${v} (низ): ${p}`);
          }
          if (theme === THEMES[0] || v === "phone") await pg.screenshot({ path: `${out}/${tag}_${v}.png` });
        }
        await pg.click("#tab-logs"); await pg.click(".rawbox summary"); await pg.waitForTimeout(300);
        for (const p of await pg.evaluate(audit)) probs.push(`raw: ${p}`);
        await pg.click("#btn-about"); await pg.waitForTimeout(300);
        for (const p of await pg.evaluate(audit)) probs.push(`about: ${p}`);
        await pg.screenshot({ path: `${out}/${tag}_about.png` });
        const all = [...new Set([...errs, ...probs])];
        console.log((all.length ? "✗ " : "✓ ") + tag + (all.length ? "\n    " + all.join("\n    ") : ""));
        bad += !!all.length;
        await ctx.close();
      }
    }
    srv.kill();
  }
  await browser.close();
  console.log(`\nс проблемами: ${bad}`);
  process.exit(bad ? 1 : 0);
})();
