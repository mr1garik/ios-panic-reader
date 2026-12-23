/* iOS Panic Reader — новый интерфейс. Все данные и переводы приходят из Python (webui.Backend). */
"use strict";

// Связь с Python: в программе — pywebview, в тестах — HTTP (tools/webui_dev.py)
const api = new Proxy({}, {
  get: (_, m) => (...a) => window.pywebview && window.pywebview.api
    ? window.pywebview.api[m](...a)
    : fetch("/api/" + m, { method: "POST", body: JSON.stringify(a) }).then(r => r.json()),
});

const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let INFO = null, T = {}, VIEW = "phone", LAST_V = -1, BUSY = false, LAST_STATE = null;
const STATE = { logQ: "", onlyPanic: false, part: null, logSel: null, histQ: "", histSel: null,
  partSel: null, kbQ: "", kbCat: "Все", kbScope: "base_logs", kbModel: "", kbSel: null, logTab: "explain" };

// ---------- значки: набор Lucide (ISC, лицензия в web/LICENSE-lucide.txt), один стиль и толщина линий ----------
const I = {
  phone: '<rect width="14" height="20" x="5" y="2" rx="2" ry="2" /><path d="M12 18h.01" />',
  parts: '<rect width="16" height="16" x="4" y="4" rx="2" /><rect width="6" height="6" x="9" y="9" rx="1" /><path d="M15 2v2" /><path d="M15 20v2" /><path d="M2 15h2" /><path d="M2 9h2" /><path d="M20 15h2" /><path d="M20 9h2" /><path d="M9 2v2" /><path d="M9 20v2" />',
  logs: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" /><path d="M14 2v4a2 2 0 0 0 2 2h4" /><path d="M10 9H8" /><path d="M16 13H8" /><path d="M16 17H8" />',
  history: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" /><path d="M3 3v5h5" /><path d="M12 7v5l4 2" />',
  kb: '<circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" />',
  theme: '<path d="M12 8a2.83 2.83 0 0 0 4 4 4 4 0 1 1-4-4" /><path d="M12 2v2" /><path d="M12 20v2" /><path d="m4.9 4.9 1.4 1.4" /><path d="m17.7 17.7 1.4 1.4" /><path d="M2 12h2" /><path d="M20 12h2" /><path d="m6.3 17.7-1.4 1.4" /><path d="m19.1 4.9-1.4 1.4" />',
  info: '<circle cx="12" cy="12" r="10" /><path d="M12 16v-4" /><path d="M12 8h.01" />',
  plug: '<path d="M12 22v-5" /><path d="M9 8V2" /><path d="M15 8V2" /><path d="M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z" />',
  lock: '<rect width="18" height="11" x="3" y="11" rx="2" ry="2" /><path d="M7 11V7a5 5 0 0 1 10 0v4" />',
  warn: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" /><path d="M12 9v4" /><path d="M12 17h.01" />',
  chip: '<rect width="16" height="16" x="4" y="4" rx="2" /><rect width="6" height="6" x="9" y="9" rx="1" /><path d="M15 2v2" /><path d="M15 20v2" /><path d="M2 15h2" /><path d="M2 9h2" /><path d="M20 15h2" /><path d="M20 9h2" /><path d="M9 2v2" /><path d="M9 20v2" />',
  bolt: '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z" />',
  face: '<path d="M3 7V5a2 2 0 0 1 2-2h2" /><path d="M17 3h2a2 2 0 0 1 2 2v2" /><path d="M21 17v2a2 2 0 0 1-2 2h-2" /><path d="M7 21H5a2 2 0 0 1-2-2v-2" /><path d="M8 14s1.5 2 4 2 4-2 4-2" /><path d="M9 9h.01" /><path d="M15 9h.01" />',
  bat: '<rect width="16" height="10" x="2" y="7" rx="2" ry="2" /><line x1="22" x2="22" y1="11" y2="13" /><line x1="6" x2="6" y1="11" y2="13" /><line x1="10" x2="10" y1="11" y2="13" />',
  file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" /><path d="M14 2v4a2 2 0 0 0 2 2h4" />',
  folder: '<path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2" />',
  clip: '<path d="M15 2H9a1 1 0 0 0-1 1v2c0 .6.4 1 1 1h6c.6 0 1-.4 1-1V3c0-.6-.4-1-1-1Z" /><path d="M8 4H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2M16 4h2a2 2 0 0 1 2 2v2M11 14h10" /><path d="m17 10 4 4-4 4" />',
  pdf: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" /><path d="M14 2v4a2 2 0 0 0 2 2h4" /><path d="M12 18v-6" /><path d="m9 15 3 3 3-3" />',
  wrench: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />',
  gear: '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z" /><circle cx="12" cy="12" r="3" />',
  bug: '<path d="m8 2 1.88 1.88" /><path d="M14.12 3.88 16 2" /><path d="M9 7.13v-1a3.003 3.003 0 1 1 6 0v1" /><path d="M12 20c-3.3 0-6-2.7-6-6v-3a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v3c0 3.3-2.7 6-6 6" /><path d="M12 20v-9" /><path d="M6.53 9C4.6 8.8 3 7.1 3 5" /><path d="M6 13H2" /><path d="M3 21c0-2.1 1.7-3.9 3.8-4" /><path d="M20.97 5c0 2.1-1.6 3.8-3.5 4" /><path d="M22 13h-4" /><path d="M17.2 17c2.1.1 3.8 1.9 3.8 4" />',
  pen: '<path d="M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" /><path d="M18.375 2.625a1 1 0 0 1 3 3l-9.013 9.014a2 2 0 0 1-.853.505l-2.873.84a.5.5 0 0 1-.62-.62l.84-2.873a2 2 0 0 1 .506-.852z" />',
  trash: '<path d="M3 6h18" /><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" /><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" /><line x1="10" x2="10" y1="11" y2="17" /><line x1="14" x2="14" y1="11" y2="17" />',
};
const icon = (k, cls = "") => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">${I[k] || ""}</svg>`;

// ---------- запуск ----------
async function boot() {
  INFO = await api.app_info();
  T = INFO.t;
  applyTheme();
  document.documentElement.lang = INFO.lang;
  $("#ver").textContent = T.version_n.replace("{0}", INFO.version);
  setConn("");
  // масштаб, сохранённый на большом экране, на маленьком уменьшается, чтобы всё помещалось
  let z0 = INFO.zoom || 1;
  while (z0 > ZOOMS[0] && window.innerWidth / z0 < 900) z0 = ZOOMS[Math.max(0, ZOOMS.findIndex(x => x >= z0) - 1)];
  setZoom(z0, false);
  // меню группами-карточками, как в iActivator: телефон и логи | история и поиск | настройки и о программе
  // («Сообщить об ошибке» — в окне «О программе»)
  const nav = $("#nav"), views = ["phone", "parts", "logs", "history", "kb"];
  const item = k => `<button class="nav-item" data-view="${k}" title="${esc(T[k])} (${INFO.mod}+${views.indexOf(k) + 1})">${icon(k)}<span>${esc(T[k])}</span></button>`;
  const tool = (id, ic, label) => `<button class="nav-item" id="${id}" title="${esc(label)}">${icon(ic)}<span>${esc(label)}</span></button>`;
  nav.innerHTML = `<div class="grp">${["phone", "parts", "logs"].map(item).join("")}</div>
    <div class="grp">${["history", "kb"].map(item).join("")}</div>
    <div class="grp">${tool("btn-settings", "gear", T.settings)}${tool("btn-about", "info", T.about)}</div>`;
  nav.onclick = e => { const b = e.target.closest(".nav-item[data-view]"); if (b) show(b.dataset.view); };
  $("#btn-about").onclick = about;
  $("#btn-settings").onclick = settingsDialog;
  document.addEventListener("keydown", keys);
  document.addEventListener("click", e => { if (!e.target.closest("#menu")) $("#menu").hidden = true; });
  document.addEventListener("dragover", e => e.preventDefault());
  document.addEventListener("drop", drop);
  show("phone");
  setTimeout(() => { $("#splash").classList.add("hide"); $("#app").hidden = false; }, window.SPLASH_MS ?? 900);
  setTimeout(() => $("#splash").remove(), (window.SPLASH_MS ?? 900) + 600);
  setInterval(poll, 500);
}

function applyTheme() {
  const r = document.documentElement.style;
  for (const [k, v] of Object.entries(INFO.palette)) r.setProperty("--c-" + k, v);
  if (!INFO.palette.accent2) r.setProperty("--c-accent2", INFO.palette.blue);
  document.body.classList.toggle("dark", INFO.dark);
  document.body.classList.toggle("light", !INFO.dark);
}

const ZOOMS = [0.8, 0.9, 1.0, 1.1, 1.25, 1.4, 1.6];
// Высота окна с учётом масштаба: при CSS-zoom «100vh» растягивается в zoom раз и низ уходит за край
// (так в WebKit на Mac и в Chromium на Windows), поэтому высоту считаем сами.
function fitHeight() {
  const z = INFO?.zoom || 1, w = window.innerWidth / z, h = window.innerHeight / z;
  document.documentElement.style.setProperty("--vh", h + "px");
  const b = document.body.classList;
  b.toggle("w-narrow", w <= 1100); b.toggle("w-compact", w <= 980); b.toggle("w-tiny", w <= 560); b.toggle("h-short", h < 820);
}
window.addEventListener("resize", fitHeight);

function setZoom(z, save = true) {
  document.body.style.zoom = z;
  INFO.zoom = z;
  fitHeight();
  if (save) api.set_setting("zoom", z);
}
function zoomStep(d) {
  let i = ZOOMS.findIndex(z => Math.abs(z - INFO.zoom) < 0.01); if (i < 0) i = 2;
  const z = ZOOMS[Math.max(0, Math.min(ZOOMS.length - 1, i + d))];
  // крупнее — только если окно позволяет (ширина страницы с учётом масштаба)
  if (d > 0 && window.innerWidth / z < 900) return toast("info", T.zoom + ": " + Math.round(INFO.zoom * 100) + "%");
  setZoom(z);
}
function keys(e) {
  const mod = e.ctrlKey || e.metaKey;
  if (mod && /^[1-5]$/.test(e.key)) { e.preventDefault(); show(["phone", "parts", "logs", "history", "kb"][+e.key - 1]); }
  else if (mod && (e.key === "=" || e.key === "+")) { e.preventDefault(); zoomStep(1); }
  else if (mod && e.key === "-") { e.preventDefault(); zoomStep(-1); }
  else if (mod && e.key === "0") { e.preventDefault(); setZoom(1); }
  else if (mod && e.key.toLowerCase() === "f") { e.preventDefault(); show("kb"); setTimeout(() => $("#kb-q")?.focus(), 50); }
  else if (e.key === "Escape") { closeModal(); $("#menu").hidden = true; }
}
async function setTheme(k) { await api.set_setting("theme", k); INFO = await api.app_info(); T = INFO.t; applyTheme(); render(); }
async function setLang(k) {
  if (k === INFO.lang) return;
  await api.set_setting("lang", k);
  confirmBox(T.lang, T.restart_q, T.restart, () => api.restart());
}

// ---------- опрос Python ----------
async function poll() {
  if (BUSY) return;
  BUSY = true;
  try {
    const p = await api.poll();
    for (const n of p.notices) toast(n.kind, n.text);
    if (p.update_info && !UPD_SHOWN && !p.update) { UPD_SHOWN = true; updateDialog(p.update_info); }
    if (p.update) updateProgress(p.update);
    // подключили телефон: «Доверять», снятие логов, результат — сразу на экран телефона (как в прежнем окне)
    if (p.state !== LAST_STATE) {
      const prev = LAST_STATE; LAST_STATE = p.state;
      if (prev !== null && p.state === "reading") STATE.partSel = null;       // новый телефон — сначала главная находка
      if (prev !== null && ["trust", "unlock", "reading", "result"].includes(p.state) && VIEW !== "phone") show("phone");
    }
    if (p.goto && VIEW !== p.goto) { VIEW = p.goto; show(p.goto); }
    if (p.conn !== undefined && p.conn !== CONN) setConn(p.conn);
    if (p.v !== LAST_V) { LAST_V = p.v; await render(); }
  } catch (e) { /* окно закрывается */ }
  BUSY = false;
}

// плашка внизу меню: подключённый iPhone или «Нет устройства»
let CONN = null;
function setConn(label) {
  CONN = label;
  $("#conn .dot").className = "dot " + (label ? "green" : "gray");
  $("#conn").classList.toggle("on", !!label);
  $("#conn-t").textContent = label || T.no_device;
}

// ---------- навигация ----------
// Переход между вкладками без мигания: пункт меню подсвечивается сразу, а сама вкладка собирается
// в скрытом виде и показывается целиком, когда готова (а не пустой и потом по частям).
// Если данные грузятся дольше 250 мс — показываем раньше, чтобы клик не казался зависшим.
let SHOW_GEN = 0;
async function show(v) {
  const gen = ++SHOW_GEN;
  VIEW = v;
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("on", b.dataset.view === v));
  const flip = () => {
    if (gen !== SHOW_GEN) return;                       // уже нажали другую вкладку
    document.querySelectorAll(".view").forEach(s => s.classList.toggle("on", s.id === "view-" + v));
  };
  if ($("#view-" + v).classList.contains("on")) return render();
  const early = setTimeout(flip, 250);
  try { await render(); } finally { clearTimeout(early); flip(); }
}
async function render() {
  const f = { phone: renderPhone, parts: renderParts, logs: renderLogs, history: renderHistory, kb: renderKb }[VIEW];
  if (f) await f();
}

// ---------- экран «Телефон» ----------
async function renderPhone() {
  const el = $("#view-phone");
  const d = await api.phone();
  if (d.state !== "result") {
    const map = { wait: ["plug", T.wait_t, T.wait_s], start: ["plug", T.wait_t, T.wait_s], trust: ["phone", T.trust_t, T.trust_s],
      unlock: ["lock", T.unlock_t, T.unlock_s], reading: [null, T.reading_t, T.reading_s], denied: ["warn", T.denied_t, T.denied_s],
      error: ["warn", T.error_t, d.error], nodriver: ["warn", T.nodriver_t, T.nodriver_s] };
    const [ic, t, s] = map[d.state] || map.wait;
    el.classList.remove("p3view");
    const err = ["error", "denied", "nodriver"].includes(d.state);
    el.innerHTML = `<div class="hero ${err ? "err" : ""}"><div>
      ${ic ? `<div class="ic">${icon(ic)}</div>` : `<div class="spinner" style="margin:0 auto 22px"></div>`}
      <h1>${esc(t)}</h1><p>${esc(s || "")}</p>
      <div class="row" style="justify-content:center">
        ${d.state === "error" ? `<button class="btn primary" data-a="again">${esc(T.again)}</button>` : ""}
        ${d.state === "nodriver" && INFO.win.on ? `<button class="btn primary" data-a="install_driver">${esc(T.drv_install)}</button>` : ""}
        <button class="btn" data-a="open_files">${icon("file")}${esc(T.open_file)}</button>
        <button class="btn" data-a="open_folder">${icon("folder")}${esc(T.open_folder)}</button>
        <button class="btn" data-a="paste">${icon("clip")}${esc(T.paste)}</button>
      </div></div></div>`;
    return bindActions(el);
  }
  // Три колонки, как Почта на Mac: меню | телефон и список деталей | подробности выбранной детали
  el.classList.add("p3view");
  el.innerHTML = `<div class="p3">
    <div class="p3-list">${devhead(d)}<div class="p3-scroll"><div class="plist">${partList(d.parts)}</div>${notes(d)}</div></div>
    <div class="p3-det" id="pdetail"></div></div>`;
  const sel = d.parts.find(r => r.part === STATE.partSel) || d.parts[0];
  STATE.partSel = sel && sel.part;
  const showDetail = () => {
    const pd = $("#pdetail");
    pd.innerHTML = partDetail(d.parts.find(x => x.part === STATE.partSel), d);
    pd.scrollTop = 0; pd.classList.remove("scrolled");
    bindActions(pd);
  };
  // крупный заголовок ушёл вверх — название детали появляется в верхней полосе
  $("#pdetail").onscroll = e => e.target.classList.toggle("scrolled", e.target.scrollTop > 90);
  el.querySelectorAll(".prow").forEach(r => r.onclick = () => {
    STATE.partSel = r.dataset.part;
    el.querySelectorAll(".prow").forEach(x => x.classList.toggle("sel", x === r));
    showDetail();
  });
  bindActions(el.querySelector(".p3-list"));
  if (sel) showDetail();
}

// Шапка средней колонки: что за телефон и его состояние
function devhead(d) {
  const st = Object.fromEntries(d.stats.map(s => [s.key, s]));
  const sub = d.dev.sub.split(" · ");
  const panics = st.panics ? st.panics.value : "";
  const line = [sub[0], d.has_dev ? sub[1] : "", panics ? `${T.panics}: ${panics}` : ""].filter(Boolean).join(" · ");
  const chip = d.chips.find(c => c.kind === "battery");
  const bat = st.battery ? `<div class="small t-${st.battery.level}">${esc(T.battery)} ${esc(chip ? chip.text.replace(" · ", ", ") : st.battery.value)}</div>` : "";
  return `<div class="p3-dev"><div class="dev-art">${phoneSvg(d.dev.model)}</div><div class="dev-txt">
    <div class="nm">${esc(d.dev.model)}${d.chips[0] ? `<small>${esc(d.chips[0].text.split(" · ").pop())}</small>` : ""}</div>
    <div class="muted">${esc(line)}</div>
    ${d.dev.imei ? `<div class="muted small">IMEI ${esc(d.dev.imei)}</div>` : ""}${bat}
    ${d.has_dev ? `<div class="state-pill ${d.connected ? "on" : ""}"><span class="dot ${d.connected ? "green" : "gray"}"></span>${esc(d.connected ? T.dev_connected : T.dev_disconnected)}</div>` : ""}
  </div></div>`;
}

function repairBanner(r) {
  return `<div class="banner"><b>${esc(r.title)}</b><span class="t-${r.level}">${esc(r.text)}</span>
    <button class="btn small" data-a="toggle_after_repair" style="margin-left:auto">${esc(r.after ? T.show_all : T.only_after)}</button></div>`;
}

// Список деталей: сверху со сбоями, ниже исправные — как список писем
function partList(rows) {
  const bad = rows.filter(r => r.level !== "green"), good = rows.filter(r => r.level === "green");
  const row = r => `<div class="prow ${r.level} ${r.part === STATE.partSel ? "sel" : ""}" data-part="${esc(r.part)}">
      <span class="dot ${r.level}"></span>
      <div class="nm"><b>${esc(r.name)}</b>${r.data ? `<span>${esc(r.data)}</span>` : ""}</div>
      <span class="n">${r.n || ""}</span></div>`;
  return (bad.length ? `<div class="grp">${esc(T.faults_grp)}</div>` + bad.map(row).join("") : "") +
    `<div class="grp">${esc(T.ok_grp)}</div>` + good.map(row).join("");
}

// Подробности детали: заголовок с кнопками, вывод, как ведёт себя, почему, что делать, логи
function partDetail(r, d) {
  if (!r) return "";
  const p = r.problem;
  const top = d.parts.find(x => x.level === "red") || d.parts.find(x => x.level === "orange");
  const status = { red: T.st_red, orange: T.st_orange, green: T.st_green }[r.level];
  const whole = !d.problems.length && r === d.parts[0];          // нет проблем: первая строка — вывод про весь телефон
  const cap1 = t => t.charAt(0).toUpperCase() + t.slice(1);
  const lbl = whole ? T.found_none : r.level === "green" ? cap1(T.st_green)
    : r === top ? (r.level === "red" ? T.likely_fault : T.possible_fault) : cap1(status);
  const lblCls = { red: "t-red", orange: "t-orange", green: "t-green" }[r.level];
  let h = `<div class="p3-tb"><span class="status ${r.level}">${esc(status)}</span><h2 class="tb-name">${esc(r.name)}</h2><span class="sp"></span>
      ${d.has_dev ? `<button class="btn" data-a="mark_repair">${icon("wrench")}${esc(T.mark_repair)}</button>` : ""}
      <button class="btn primary" data-a="save_pdf">${icon("pdf")}${esc(T.pdf)}</button></div>
    <div class="p3-body">${d.repair ? repairBanner(d.repair) : ""}
    <div class="verdict"><div class="lbl ${lblCls}">${esc(lbl)}</div>
      <h1>${esc(whole ? T.phone_ok : r.name.replace(/\s*\(.*\)$/, ""))}</h1>
      <p>${r.n ? esc(T.first_last.replace("{0}", r.n).replace("{1}", r.first).replace("{2}", r.last)) : esc(whole ? d.ok_text || T.no_faults : r.data || T.no_faults)}</p></div>`;
  if (p) {
    const hasWhere = p.board && p.board.zone !== "none";
    h += `<div class="facts ${hasWhere ? "" : "no-where"}"><div class="fact"><div class="cap">${esc(T.how)}</div><div>${esc(p.how)}</div></div>
        <div class="fact"><div class="cap">${esc(T.why)}</div><div>${esc(p.why)}</div></div>
      ${hasWhere ? `<div class="fact where-box">${where(p.board, d.dev.model)}</div>` : ""}</div>
      <div class="cap">${esc(T.fix)}</div>
      <ul class="checklist">${p.fix.map(f => `<li><input type="checkbox"><span>${esc(f)}</span></li>`).join("")}</ul>`;
  }
  if (r.chart) h += `<div class="cap">${esc(r.chart.title)}</div>${chart(r.chart, "big")}`;
  if (r.evidence.length) {
    h += `<div class="cap">${esc(T.evidence)} · ${r.n}</div><div class="evidence">${r.evidence.map(e =>
      `<button data-log="${e.id}"><span>${esc(e.date)}</span><span>${esc(e.text)}</span></button>`).join("")}</div>
      <button class="link" data-part="${esc(r.part)}" style="margin-top:6px">${esc(T.all_part_logs.replace("{0}", r.n))} →</button>`;
  }
  return h + "</div>";
}

// Контур задней стороны iPhone: свой для каждого поколения — расположение камер, скругление корпуса.
// Рисуется по названию модели (iPhone 13, iPhone 17 Pro…); цвета из темы. Не схема платы — только чтобы
// мастер узнал телефон и увидел, в какой части корпуса искать.
function phoneKind(name) {
  const n = String(name || "");
  const m = n.match(/iPhone (\d+)/), g = m ? +m[1] : 0, pro = /Pro/.test(n);
  if (/iPhone Air/.test(n)) return { cam: "plateau1", rx: 12 };
  if (/SE \(1st\)/.test(n)) return { cam: "single", rx: 6 };
  if (/SE|iPhone [678](s)?( |$)/.test(n) && !/Plus/.test(n)) return { cam: "single", rx: 9 };
  if (/iPhone [78] Plus/.test(n)) return { cam: "dual_h", rx: 10 };
  if (/iPhone 6s? Plus/.test(n)) return { cam: "single", rx: 10 };
  if (/iPhone X[SR]?( |$)|XS Max/.test(n)) return /XR/.test(n) ? { cam: "single_big", rx: 12 } : { cam: "dual_v", rx: 12 };
  if (/16e/.test(n)) return { cam: "single_big", rx: 12 };
  if (g >= 17) return pro ? { cam: "plateau3", rx: 12 } : { cam: "pill", rx: 12 };   // и следующие (18…), пока нет точного вида
  if (pro && g >= 11) return { cam: "tri", rx: 12, lidar: g >= 12 };
  if (g === 16) return { cam: "pill", rx: 12 };
  if (g >= 13) return { cam: "diag", rx: 12 };
  if (g >= 11) return { cam: "sq_v", rx: 12 };
  return { cam: "sq_v", rx: 12, generic: true };
}
function phoneSvg(name, zone, cls = "") {
  const k = phoneKind(name);
  const L = (x, y, r) => `<circle class="lens" cx="${x}" cy="${y}" r="${r}"/><circle class="lens-in" cx="${x}" cy="${y}" r="${(r * .45).toFixed(1)}"/>`;
  const F = (x, y, r = 1.6) => `<circle class="flash" cx="${x}" cy="${y}" r="${r}"/>`;
  const M = (x, y, w, h, rx) => `<rect class="cam" x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}"/>`;
  const cams = {
    single: L(14, 12, 3.4) + F(22, 12),
    single_big: L(14, 13, 4.4) + F(23, 13),
    dual_h: M(8, 7.5, 21, 10, 5) + L(13, 12.5, 3) + L(24, 12.5, 3) + F(33, 12.5),
    dual_v: M(8, 6, 11, 23, 5.5) + L(13.5, 11.5, 3.2) + L(13.5, 23.5, 3.2) + F(13.5, 17.5, 1.2),
    sq_v: M(7, 6, 25, 25, 7) + L(13.5, 12.5, 4) + L(13.5, 24.5, 4) + F(25.5, 11.5) + F(25.5, 24.5, .8),
    diag: M(7, 6, 25, 25, 7) + L(13.5, 12.5, 4) + L(25.5, 24.5, 4) + F(25.5, 11.5) + F(13.5, 24.5, .8),
    tri: M(6, 5, 28, 28, 8) + L(13, 12, 4.2) + L(13, 26, 4.2) + L(25.5, 19, 4.2) + F(26, 9.5) + (k.lidar ? F(26, 28.5, 1.4) : ""),
    pill: M(8, 6, 12, 25, 6) + L(14, 12.5, 3.6) + L(14, 24.5, 3.6) + F(25, 12.5),
    plateau3: `<rect class="cam" x="4" y="7" width="62" height="28" rx="7" clip-path="url(#ph-clip)"/>` + L(13, 14, 4.2) + L(13, 28, 4.2) + L(25.5, 21, 4.2) + F(54, 15) + F(54, 27, 1.4),
    plateau1: `<rect class="cam" x="4" y="7" width="62" height="15" rx="7" clip-path="url(#ph-clip)"/>` + L(14, 14.5, 4) + F(25, 14.5, 1.4),
  };
  const zones = { top: '<rect class="zone" x="9" y="5" width="52" height="30" rx="6"/>',
    bottom: '<rect class="zone" x="9" y="88" width="52" height="19" rx="5"/>',
    battery: '<rect class="zone" x="31" y="40" width="28" height="44" rx="3"/>',
    board: '<rect class="zone" x="11" y="40" width="17" height="44" rx="3"/>',
    screen: `<rect class="zone" x="7" y="5" width="56" height="104" rx="${k.rx - 2}"/>` };
  const inside = zone !== undefined ? `<rect class="part" x="11" y="40" width="17" height="44" rx="3"/><rect class="part" x="31" y="40" width="28" height="44" rx="3"/>` : "";
  return `<svg class="phone-art ${cls}" viewBox="0 0 70 114" aria-hidden="true"><defs><clipPath id="ph-clip"><rect x="4" y="2" width="62" height="110" rx="${k.rx}"/></clipPath></defs>
    <rect class="body" x="4" y="2" width="62" height="110" rx="${k.rx}"/>${inside}${cams[k.cam]}${zones[zone] || ""}</svg>`;
}
// Где искать: контур модели и зона
function where(b, model) {
  return `<div class="where">${phoneSvg(model, b.zone || "", "where-svg")}${esc(b.title)}</div>`;
}

function chart(c, cls = "") {
  // c.days: [день, всего, из них после ремонта]. Если ремонт отмечен — то, что было до него, серое (фон),
  // после — цветное: сразу видно, помог ли ремонт.
  const max = Math.max(1, ...c.days.map(d => d[1]));
  const peak = c.days.findIndex(d => d[1] === max);   // подписываем числом только самый высокий день
  const last = c.days.length - 1;
  const cols = c.days.map(([day, n, na], i) => {
    const nb = c.repair ? n - na : 0, h = n / max * 100;
    const tip = `${day} · ${T.chart_n.replace("{0}", n)}${!c.repair || !n ? "" :
      nb && na ? " · " + T.chart_mixed.replace("{0}", nb).replace("{1}", na) : " · " + (na ? T.chart_after : T.chart_before).toLowerCase()}`;
    return `<div class="col" data-tip="${esc(tip)}">${n ? `<div class="stk" style="height:${h}%">${
      na || !c.repair ? `<div class="b" style="flex:${c.repair ? na : n}"></div>` : ""}${nb ? `<div class="b ctx" style="flex:${nb}"></div>` : ""}</div>` : ""}${
      i === peak && n ? `<span class="peak" style="bottom:calc(${h}% + 2px)">${n}</span>` : ""}${
      day === c.repair ? `<i class="rep ${i > last - 6 ? "end" : ""}"><span>${esc(T.chart_repair)}</span></i>` : ""}</div>`;
  }).join("");
  const table = `<table class="sr-only"><caption>${esc(c.title)}</caption>${
    c.days.filter(d => d[1]).map(([day, n, na]) => `<tr><th>${esc(day)}</th><td>${n}</td>${c.repair ? `<td>${esc(T.chart_after)}: ${na}</td>` : ""}</tr>`).join("")}</table>`;
  return `<div class="chart ${cls} ${c.days.some(d => d[0] === c.repair) ? "has-rep" : ""}" role="group" aria-label="${esc(c.title)}">${cols}</div>${table}
    <div class="chart-axis" aria-hidden="true"><span>${esc(c.days[0][0])}</span><span>${esc(c.days[last][0])}</span></div>`;
}

// Плитки «до / после ремонта»: число паник и за какой срок. Квадратик слева — цвет столбиков на графике.
function splitTiles(s) {
  const tile = (cls, label, x) => `<div class="kpi" title="${esc(label)}: ${esc(T.chart_n.replace("{0}", x.n))} ${esc(x.sub)}"><div class="kpi-l"><i class="sw ${cls}"></i>${esc(label)}</div>
    <div class="kpi-v">${x.n}</div><div class="kpi-s">${esc(x.sub)}</div></div>`;
  return `<div class="kpis">${tile("ctx", T.chart_before, s.before)}${tile("", T.chart_after, s.after)}</div>`;
}

// Подсказка над столбиком: день и число паник. Одна на весь документ, позиция — над колонкой.
document.addEventListener("mouseover", e => {
  const col = e.target.closest && e.target.closest(".chart .col, .bchart [data-tip]");
  let tip = document.getElementById("chart-tip");
  if (!col) { if (tip) tip.remove(); return; }
  if (!tip) { tip = document.createElement("div"); tip.id = "chart-tip"; tip.className = "chart-tip"; document.body.appendChild(tip); }
  tip.textContent = col.dataset.tip || col.getAttribute("data-tip");
  const r = col.getBoundingClientRect(), w = tip.offsetWidth;
  tip.style.left = Math.min(Math.max(r.left + r.width / 2, w / 2 + 6), innerWidth - w / 2 - 6) + "px";
  tip.style.top = (r.top + scrollY - 6) + "px";
});

// Под списком деталей: график, прошлый визит, не связанное с железом, действия с телефоном
function notes(d) {
  let h = `<div class="notes">`;
  if (d.chart) h += `<div class="grp">${esc(d.chart.title)}</div>${d.chart.split ? splitTiles(d.chart.split) : ""}${chart(d.chart)}`;
  if (d.prev) h += `<div class="grp">${esc(T.prev)}</div><p><span class="dot ${d.prev.level}"></span><span>${esc(d.prev.date)} · ${esc(d.prev.text)}${d.prev.battery ? " · " + esc(d.prev.battery) : ""}</span></p>`;
  if (d.other.length) h += `<div class="grp">${esc(T.other)}</div>` + d.other.map(([l, t]) => `<p><span class="dot ${l}"></span><span>${esc(t)}</span></p>`).join("");
  h += `<div class="acts">
      <button class="btn small" data-view="logs">${esc(T.show_logs)}</button>
      <button class="btn small" data-a="save_txt">${esc(T.txt)}</button>
      ${d.dir ? `<button class="btn small" data-a="open_dir">${icon("folder")}${esc(T.folder)}</button>` : ""}
      ${INFO.has_device ? `<button class="btn small" data-a="again">${icon("plug")}${esc(T.other_phone)}</button>` : ""}
      <button class="btn small" data-a="open_files">${icon("file")}${esc(T.open_file)}</button>
      <button class="btn small" data-a="paste">${icon("clip")}${esc(T.paste)}</button>
      ${d.connected ? `<button class="btn small danger" data-a="erase">${icon("trash")}${esc(T.erase)}</button>` : ""}</div></div>`;
  return h;
}

// ---------- кнопки-действия ----------
function bindActions(el) {
  el.querySelectorAll("[data-a]").forEach(b => b.onclick = () => action(b.dataset.a, b));
  el.querySelectorAll("[data-view]").forEach(b => b.onclick = () => show(b.dataset.view));
  el.querySelectorAll("button[data-part], .link[data-part]").forEach(b => b.onclick = () => { STATE.part = b.dataset.part; STATE.logSel = null; show("logs"); });
  el.querySelectorAll("[data-log]").forEach(b => b.onclick = () => { STATE.part = null; STATE.logQ = ""; STATE.logSel = +b.dataset.log; STATE.logTab = "explain"; show("logs"); });
}

async function action(a) {
  if (a === "mark_repair") return repairDialog();
  if (a === "erase") return eraseDialog();
  if (a === "paste") return pasteDialog();
  await api[a]();
  LAST_V = -1;
}

// ---------- экран «Детали» ----------
async function renderParts() {
  const d = await api.parts();
  const st = { green: T.st_green, orange: T.st_orange, red: T.st_red };
  $("#view-parts").innerHTML = `<h1>${esc(d.title)}</h1>
    <div class="counts">${[["green", T.cnt_green], ["orange", T.cnt_orange], ["red", T.cnt_red]].map(([l, t]) =>
      `<div class="card lvl-${l}"><b class="t-${l}">${d.counts[l]}</b>${esc(t)}</div>`).join("")}</div>
    <div class="card lvl-blue" style="margin-bottom:14px"><b>${esc(d.original_t)}</b><div class="small">${esc(d.original)}</div></div>
    <table class="parts"><thead><tr><th>${esc(T.part)}</th><th>${esc(T.data)}</th><th>${esc(T.fails)}</th><th>${esc(T.status)}</th></tr></thead>
    <tbody>${d.rows.map(r => `<tr class="${r.level}"><td>${esc(r.name)}</td><td class="muted">${esc(r.data)}</td>
      <td class="${r.level !== "green" ? "t-" + r.level : ""}">${esc(r.fails)}</td>
      <td class="t-${r.level}"><span class="dot ${r.level}"></span> ${esc(st[r.level])}</td></tr>`).join("")}</tbody></table>`;
}

// ---------- экран «Все логи» ----------
async function renderLogs() {
  const el = $("#view-logs");
  el.classList.add("split");
  if (!$("#logs-q", el)) {
    el.innerHTML = `<div class="toolbar">
        <input type="search" id="logs-q" placeholder="${esc(T.search)}">
        <label class="chk"><input type="checkbox" id="logs-panic"> ${esc(T.only_panics)}</label>
        <span id="logs-chip"></span>
        <span style="flex:1"></span>
        <button class="btn small" data-a="open_folder">${icon("folder")}${esc(T.open_folder)}</button>
        <button class="btn small" data-a="open_files">${icon("file")}${esc(T.open_file)}</button>
      </div>
      <div class="split-body"><div class="card panel" style="padding:8px"><div class="list" id="logs-list"></div></div>
      <div class="card panel" id="logs-detail"></div></div>`;
    $("#logs-q").value = STATE.logQ;
    $("#logs-q").oninput = e => { STATE.logQ = e.target.value; renderLogs(); };
    $("#logs-panic").onchange = e => { STATE.onlyPanic = e.target.checked; renderLogs(); };
    bindActions(el);
  }
  const d = await api.logs_list(STATE.logQ, STATE.onlyPanic, STATE.part);
  $("#logs-chip").innerHTML = d.part_title ? `<button class="btn small primary" id="clear-part">✕ ${esc(d.part_title)}</button>` : "";
  if (d.part_title) $("#clear-part").onclick = () => { STATE.part = null; renderLogs(); };
  const list = $("#logs-list");
  if (!d.items.length) { list.innerHTML = `<div class="empty">${esc(T.no_logs)}</div>`; $("#logs-detail").innerHTML = ""; return; }
  if (STATE.logSel === null || !d.items.some(x => x.id === STATE.logSel)) STATE.logSel = d.items[0].id;
  list.innerHTML = d.items.map(x => `<div class="item ${x.id === STATE.logSel ? "sel" : ""}" data-id="${x.id}">
      <span class="dot ${x.level}"></span><span class="t" title="${esc(x.title)}">${esc(x.title)}</span><span class="s">${esc(x.date)}</span>
      <span class="sub">${esc(x.kind)}</span></div>`).join("");
  list.onclick = e => { const it = e.target.closest(".item"); if (it) { STATE.logSel = +it.dataset.id; renderLogs(); } };
  await showLog(STATE.logSel);                     // вкладка показывается уже с открытым логом
}
async function showLog(id) {
  const d = await api.log_detail(id);
  const box = $("#logs-detail");
  box.innerHTML = `<div class="tabs"><span class="seg"><button class="tab ${STATE.logTab === "explain" ? "on" : ""}" data-t="explain">${esc(T.fix)}</button><button class="tab ${STATE.logTab === "raw" ? "on" : ""}" data-t="raw">${esc(T.raw)}</button></span>
      <span style="flex:1"></span><button class="btn small" id="add-entry">${icon("pen")}${esc(T.add_entry)}</button>
      <button class="btn small" id="suggest" ${d.suggest ? "" : "disabled"}>${esc(T.suggest)}</button></div>
    <div id="log-body"></div>`;
  box.querySelectorAll(".tab").forEach(t => t.onclick = () => { STATE.logTab = t.dataset.t; showLog(id); });
  $("#suggest").onclick = () => suggestDialog(id, d.suggest);
  $("#add-entry").onclick = () => entryDialog("log:" + id);
  $("#log-body").innerHTML = STATE.logTab === "raw" ? `<pre class="raw">${highlight(d.raw, d.highlights)}</pre>` : rich(d.parts);
}
// «КАК ВЕДЁТ СЕБЯ» → «Как ведёт себя»: заголовки в обычном регистре, как в macOS.
// Сокращения с цифрами или смешанным регистром (iOS, I2C) не трогаем; в русском/украинском тексте латиницу тоже.
function sentence(t) {
  const up = (t.match(/\p{Lu}/gu) || []).length, lo = (t.match(/\p{Ll}/gu) || []).length;
  if (lo > up / 4) return t;                                   // уже обычный текст
  const cyr = /[А-ЯЁІЇЄҐ]/.test(t);
  const low = t.replace(/[\p{L}\p{N}]+/gu, w => /\d/.test(w) || /\p{Ll}/u.test(w) || (cyr && /^[A-Z]+$/.test(w)) ? w : w.toLowerCase());
  const i = low.search(/\p{L}/u);
  if (i < 0 || /\p{Lu}/u.test(low.slice(i + 1, low.slice(i).search(/[^\p{L}]|$/u) + i))) return low;   // «iOS …» не превращаем в «IOS»
  return low.slice(0, i) + low[i].toUpperCase() + low.slice(i + 1);
}
function rich(parts) {
  return `<div class="rich">${parts.map(([t, k]) => {
    const s = esc(t.replace(/\n$/, ""));
    if (!s.trim()) return "";
    if (k === "cap") return `<div class="cap">${esc(sentence(t.trim()))}</div>`;
    if (k === "h1") return `<div class="h1">${s}</div>`;
    if (k === "mono") return `<div class="mono">${s}</div>`;
    if (k === "small") return `<p class="small muted">${s}</p>`;
    if (k === "red") return `<p class="red">${s}</p>`;
    return `<p>${s}</p>`;
  }).join("")}</div>`;
}
// Подсветка исходного лога: ключи и значения JSON, найденные строки
function highlight(raw, marks) {
  let h = esc(raw);
  h = h.replace(/(&quot;[\w.\-]+&quot;\s*:\s*)(-?\d+(?:\.\d+)?)(?=\s*[,}\n])/g, '$1<span class="n">$2</span>')
       .replace(/(&quot;)([\w.\-]+)(&quot;)(\s*:)/g, '<span class="k">$1$2$3</span>$4');
  for (const m of marks || []) {
    const e = esc(m).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    if (e.length < 3) continue;
    try { h = h.replace(new RegExp("(" + e + ")(?![^<]*>)", "g"), "<mark>$1</mark>"); } catch (_) { /* пропускаем */ }
  }
  return h;
}

// ---------- экран «История» ----------
async function renderHistory() {
  const el = $("#view-history");
  el.classList.add("split");
  if (!$("#hist-q", el)) {
    el.innerHTML = `<div class="toolbar"><h1 style="margin:0 12px 0 0">${esc(T.phones_seen)}</h1>
        <input type="search" id="hist-q" placeholder="${esc(T.search)}">
        <span style="flex:1"></span>
        <span class="row" style="flex-wrap:nowrap"><label class="muted small" for="workshop">${esc(T.workshop)}</label>
          <input type="text" id="workshop" style="width:180px"><button class="btn small" id="ws-save">${esc(T.save)}</button></span></div>
      <div class="split-body"><div class="card panel" style="padding:8px"><div class="list" id="hist-list"></div></div>
      <div class="card panel" id="hist-detail"></div></div>`;
    $("#hist-q").oninput = e => { STATE.histQ = e.target.value; renderHistory(); };
    $("#workshop").value = INFO.workshop;
    $("#ws-save").onclick = async () => { await api.set_workshop($("#workshop").value); toast("ok", T.save + " ✓"); };
  }
  const rows = await api.history_list(STATE.histQ);
  const list = $("#hist-list");
  if (!rows.length) { list.innerHTML = `<div class="empty">—</div>`; $("#hist-detail").innerHTML = `<div class="empty">${esc(T.pick_phone)}</div>`; return; }
  if (!rows.some(r => r.key === STATE.histSel)) STATE.histSel = rows[0].key;
  list.innerHTML = rows.map(r => `<div class="item ${r.key === STATE.histSel ? "sel" : ""}" data-k="${esc(r.key)}">
      <span class="dot ${r.level}"></span><span class="t">${esc(r.model)} <span class="muted small">${esc(r.serial)}</span></span><span class="s">${esc(r.date)}</span>
      <span class="sub t-${r.level}">${esc(r.result)}</span></div>`).join("");
  list.onclick = e => { const it = e.target.closest(".item"); if (it) { STATE.histSel = it.dataset.k; renderHistory(); } };
  const p = await api.phone_history(STATE.histSel);
  if (!p) return;
  $("#hist-detail").innerHTML = `<h1>${esc(p.model)}</h1><div class="muted small">${esc(p.sub)}</div>
    <div class="cap">${esc(T.note)}</div><textarea id="note" rows="3">${esc(p.note)}</textarea>
    <div class="row" style="margin-top:6px"><button class="btn small" id="note-save">${esc(T.save_note)}</button></div>
    ${p.repairs.length ? `<div class="cap">${esc(T.repairs)}</div>${p.repairs.map(r => `<div>${esc(r.date)} — ${esc(r.note)}</div>`).join("")}` : ""}
    ${p.battery.length ? `<div class="cap">${esc(T.bat_title)}</div>${batteryChart(p.battery)}` : ""}
    <div class="cap">${esc(T.visits)} (${p.visits.length})</div>
    ${p.visits.map(v => `<div class="row" style="flex-wrap:nowrap;align-items:flex-start;margin:6px 0"><span class="dot ${v.level}" style="margin-top:7px"></span>
      <div><b>${esc(v.date)}</b><div class="muted small">${esc(v.text)}</div></div></div>`).join("")}
    <div class="row" style="margin-top:14px">
      ${p.has_logs ? `<button class="btn small" id="h-open">${esc(T.open_logs)}</button><button class="btn small" id="h-txt">${esc(T.txt)}</button>` : ""}
      <button class="btn small danger" id="h-del">${icon("trash")}${esc(T.delete_phone)}</button></div>`;
  $("#note-save").onclick = async () => { await api.set_note(p.key, $("#note").value); toast("ok", T.save_note + " ✓"); };
  if (p.has_logs) {
    $("#h-open").onclick = async () => { await api.open_history_logs(p.key); show("phone"); };
    $("#h-txt").onclick = () => api.history_report(p.key);
  }
  $("#h-del").onclick = () => confirmBox(T.delete_phone, p.model + " · " + p.sub, T.delete_phone, async () => { await api.delete_phone(p.key); renderHistory(); });
}

// Ёмкость аккумулятора по визитам: линия по времени, точки — визиты, пунктир — 80% (ниже Apple советует менять).
// Число подписано только у последней точки; дата и циклы — в подсказке при наведении.
function batteryChart(pts) {
  const W = 420, H = 130, L = 34, R = 40, Tp = 12, B = 22;
  const t0 = pts[0].t, t1 = pts[pts.length - 1].t || t0 + 1;
  const lo = Math.min(70, Math.floor((Math.min(...pts.map(p => p.v)) - 5) / 10) * 10), hi = 100;
  const x = t => L + (t1 === t0 ? (W - L - R) / 2 : (t - t0) / (t1 - t0) * (W - L - R));
  const y = v => Tp + (hi - v) / (hi - lo) * (H - Tp - B);
  const ticks = []; for (let v = lo; v <= hi; v += 10) ticks.push(v);
  const line = pts.map((p, i) => `${i ? "L" : "M"}${x(p.t).toFixed(1)},${y(p.v).toFixed(1)}`).join(" ");
  const last = pts[pts.length - 1];
  const tip = p => `${p.d} · ${p.v}%${p.c != null ? " · " + T.bat_cycles.replace("{0}", p.c) : ""}`;
  return `<div class="bchart" role="group" aria-label="${esc(T.bat_title)}"><svg class="bsvg" viewBox="0 0 ${W} ${H}" aria-hidden="true">
    ${ticks.map(v => `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text class="tick" x="${L - 6}" y="${y(v) + 3.5}" text-anchor="end">${v}%</text>`).join("")}
    ${lo < 80 ? `<line class="ref" x1="${L}" x2="${W - R}" y1="${y(80)}" y2="${y(80)}"/><text class="ref-t" x="${L + 6}" y="${y(80) + 13}">${esc(T.bat_limit)}</text>` : ""}
    <path class="ln" d="${line}"/>
    ${pts.map(p => `<circle class="pt" cx="${x(p.t)}" cy="${y(p.v)}" r="4"/>`).join("")}
    <text class="end" x="${x(last.t) + 8}" y="${y(last.v) + 4}">${last.v}%</text>
    <text class="tick" x="${L}" y="${H - 6}">${esc(pts[0].d)}</text><text class="tick" x="${W - R}" y="${H - 6}" text-anchor="end">${esc(last.d)}</text>
    ${pts.map(p => `<circle class="hit" cx="${x(p.t)}" cy="${y(p.v)}" r="12" data-tip="${esc(tip(p))}"/>`).join("")}
  </svg><table class="sr-only"><caption>${esc(T.bat_title)}</caption>${pts.map(p => `<tr><th>${esc(p.d)}</th><td>${p.v}%</td><td>${p.c ?? ""}</td></tr>`).join("")}</table></div>`;
}

// ---------- экран «Поиск ошибок» ----------
let KB_TIMER = null;
async function renderKb() {
  const el = $("#view-kb");
  el.classList.add("split");
  if (!$("#kb-q", el)) {
    el.innerHTML = `<div style="display:grid;gap:10px">
        <div class="toolbar"><input type="search" id="kb-q" placeholder="${esc(T.kb)}" style="max-width:none;font-size:16px;padding:11px 14px">
          <button class="btn" data-a="paste">${icon("clip")}${esc(T.paste)}</button></div>
        <div class="muted small">${esc(T.kb_hint)}</div>
        <div class="toolbar">
          ${[["base", T.scope_base], ["base_logs", T.scope_logs], ["all", T.scope_all]].map(([v, t]) =>
            `<label class="chk"><input type="radio" name="scope" value="${v}" ${v === STATE.kbScope ? "checked" : ""}> ${esc(t)}</label>`).join("")}
          <span style="flex:1"></span><label class="muted small">${esc(T.model)}</label>
          <select id="kb-model"><option value="">${esc(T.all_models)}</option>${INFO.models.map(([n]) => `<option>${esc(n)}</option>`).join("")}</select>
        </div>
        <div class="chipbar" id="kb-cats">${INFO.categories.map(([k, t]) => `<button class="tab ${k === STATE.kbCat ? "on" : ""}" data-c="${esc(k)}">${esc(t)}</button>`).join("")}</div>
      </div>
      <div class="split-body"><div class="card panel" style="padding:8px"><div class="list" id="kb-list"></div></div>
      <div class="card panel" id="kb-detail"></div></div>`;
    $("#kb-q").oninput = e => { STATE.kbQ = e.target.value; clearTimeout(KB_TIMER); KB_TIMER = setTimeout(renderKb, 250); };
    el.querySelectorAll("input[name=scope]").forEach(r => r.onchange = () => { STATE.kbScope = r.value; renderKb(); });
    $("#kb-model").onchange = e => { STATE.kbModel = e.target.value; STATE.kbSel = null; renderKb(); };
    $("#kb-cats").onclick = e => { const b = e.target.closest(".tab"); if (!b) return; STATE.kbCat = b.dataset.c;
      $("#kb-cats").querySelectorAll(".tab").forEach(x => x.classList.toggle("on", x === b)); renderKb(); };
    bindActions(el);
  }
  const groups = await api.kb(STATE.kbQ, STATE.kbCat, STATE.kbScope, STATE.kbModel);
  const ids = groups.flatMap(g => g.items.map(i => i.id));
  if (!ids.includes(STATE.kbSel)) STATE.kbSel = ids[0] || null;
  $("#kb-list").innerHTML = groups.map(g => `<div class="group-title">${esc(g.title)}</div>` + g.items.map(i =>
    `<div class="item ${i.id === STATE.kbSel ? "sel" : ""}" data-id="${esc(i.id)}">${i.level ? `<span class="dot ${i.level}"></span>` : "<span></span>"}
      <span class="t" title="${esc(i.title)}">${esc(i.title)}</span><span class="s">${esc(i.where)}</span></div>`).join("")).join("");
  $("#kb-list").onclick = e => { const it = e.target.closest(".item"); if (it) { STATE.kbSel = it.dataset.id; renderKb(); } };
  if (!STATE.kbSel) { $("#kb-detail").innerHTML = `<div class="empty">${esc(T.nothing)}</div>`; return; }
  const it = await api.kb_item(STATE.kbSel);
  $("#kb-detail").innerHTML = (it.editable ? `<div class="row" style="justify-content:flex-end;margin-bottom:6px">
      <button class="btn small" id="kb-edit">${icon("pen")}${esc(it.user ? T.edit_entry : T.add_entry)}</button>
      ${it.user ? `<button class="btn small danger" id="kb-del">${icon("trash")}${esc(T.delete)}</button>` : ""}</div>` : "") + rich(it.parts);
  if (it.editable) $("#kb-edit").onclick = () => entryDialog(STATE.kbSel);
  if (it.user) $("#kb-del").onclick = () => confirmBox(T.delete, it.entry_id, T.delete, async () => {
    await api.delete_entry(it.entry_id); STATE.kbSel = null; renderKb(); });
}

// ---------- окна ----------
function modal(html, wide = false) {
  const m = $("#modal"), box = $(".modal-box", m);
  box.className = "modal-box" + (wide ? " wide" : "");
  box.innerHTML = html;
  m.hidden = false;
  m.onclick = e => { if (e.target === m && !m.dataset.lock) closeModal(); };
  return box;
}
function closeModal() { const m = $("#modal"); if (!m.dataset.lock) m.hidden = true; }
function confirmBox(title, text, ok, fn) {
  const b = modal(`<h2>${esc(title)}</h2><div class="muted">${esc(text)}</div>
    <div class="modal-foot"><button class="btn" id="m-no">${esc(T.cancel)}</button><button class="btn primary" id="m-ok">${esc(ok)}</button></div>`);
  $("#m-no", b).onclick = closeModal;
  $("#m-ok", b).onclick = () => { closeModal(); fn(); };
}
function repairDialog() {
  const b = modal(`<h2>${esc(T.repair_title)}</h2><div class="muted">${esc(T.repair_desc)}</div>
    <div class="cap">${esc(T.repair_what)}</div><input type="text" id="r-note" style="width:100%">
    ${INFO.has_device ? `<label class="chk" style="margin-top:12px"><input type="checkbox" id="r-erase"> ${esc(T.repair_erase)}</label>` : ""}
    <div class="modal-foot"><button class="btn" id="m-no">${esc(T.cancel)}</button><button class="btn primary" id="m-ok">${esc(T.mark)}</button></div>`);
  $("#r-note", b).focus();
  $("#m-no", b).onclick = closeModal;
  $("#m-ok", b).onclick = async () => { await api.mark_repair($("#r-note", b).value, !!$("#r-erase", b)?.checked); closeModal(); LAST_V = -1; };
}
async function eraseDialog() {
  const n = await api.connected_count();
  const b = modal(`<h2>${esc(T.erase_title)}</h2><div class="muted">${esc(T.erase_desc)}</div>
    <div class="modal-foot"><button class="btn" id="m-no">${esc(T.cancel)}</button>
    ${n > 1 ? `<button class="btn" id="m-all">${esc(T.erase_all.replace("{0}", n))}</button>` : ""}
    <button class="btn primary" id="m-ok">${esc(T.erase_this)}</button></div>`);
  if (n > 1) $("#m-all", b).onclick = () => { api.erase_phone(true); closeModal(); };
  $("#m-no", b).onclick = closeModal;
  $("#m-ok", b).onclick = () => { api.erase_phone(false); closeModal(); };
}
function pasteDialog() {
  const b = modal(`<h2>${esc(T.paste_title)}</h2><div class="muted">${esc(T.paste_desc)}</div>
    <textarea id="p-text" rows="12" style="margin-top:12px;font-family:var(--mono);font-size:12.5px"></textarea>
    <div class="modal-foot"><button class="btn" id="m-no">${esc(T.cancel)}</button><button class="btn primary" id="m-ok">${esc(T.analyze)}</button></div>`, true);
  const ta = $("#p-text", b);
  ta.focus();
  if (navigator.clipboard && navigator.clipboard.readText) navigator.clipboard.readText().then(t => { if (t && !ta.value) ta.value = t; }).catch(() => {});
  $("#m-no", b).onclick = closeModal;
  $("#m-ok", b).onclick = async () => { if (await api.paste(ta.value)) { closeModal(); show("phone"); } };
}
function suggestDialog(id, body) {
  const b = modal(`<h2>${esc(T.suggest)}</h2><div class="muted small">${esc(T.suggest_desc)}</div>
    <textarea id="s-text" rows="14" style="margin-top:12px;font-family:var(--mono);font-size:12.5px"></textarea>
    <div class="modal-foot"><button class="btn" id="m-copy">${esc(T.copy)}</button><button class="btn primary" id="m-ok">${esc(T.open_github)}</button></div>`, true);
  const ta = $("#s-text", b);
  ta.value = body;
  $("#m-copy", b).onclick = () => copyText(ta.value);
  const ok = $("#m-ok", b), fence = /```\s*```\s*$/;
  const sync = () => { ok.disabled = !ta.value.trim() || fence.test(ta.value.trim()); };
  ta.oninput = sync; sync();
  ok.onclick = () => { api.suggest_send(id, ta.value); closeModal(); };
}
function about() {
  const b = modal(`<div class="row" style="flex-wrap:nowrap"><img src="icon.png" width="56" height="56" alt=""><div><h1>iOS Panic Reader</h1><div class="muted">v${esc(INFO.version)}</div></div></div>
    <p class="small">${esc(T.data_dir)}<br><button class="link" id="a-dir">${esc(INFO.data_dir)}</button></p>
    <label class="chk"><input type="checkbox" id="a-auto" ${INFO.auto_update ? "checked" : ""}> ${esc(T.auto_update)}</label>
    <div class="row" style="margin-top:12px"><button class="btn primary" id="a-check">${esc(T.check_updates)}</button>
      <button class="btn" id="a-all">${esc(T.all_versions)}</button><button class="btn" id="a-bug">${icon("bug")}${esc(T.bug)}</button></div>
    <hr><div class="cap" style="margin-top:0">${esc(T.other_projects)}</div><b>iActivator</b><div class="muted small">${esc(T.iact_desc)}</div>
    <div class="row" style="margin-top:8px"><button class="btn primary" id="a-iact">${esc(T.iact_dl)}</button><button class="btn" id="a-proj">${esc(T.project)}</button></div>
    <hr><div class="cap" style="margin-top:0">${esc(T.support)}</div>
    <div class="about-qr"><div><div class="muted small">${esc(T.support_desc)}</div><b>${esc(INFO.donate.network)}</b>
      <div class="addr" style="margin:6px 0">${esc(INFO.donate.address)}</div>
      <div class="row"><button class="btn small" id="a-copy">${esc(T.copy_addr)}</button><span id="a-copied" class="t-green small"></span></div>
      <div class="muted small" style="margin-top:6px">${esc(T.usdt_only)}</div></div>
      <img src="donate_qr.png" alt="QR"></div>
    <div class="modal-foot"><button class="btn" id="m-no">${esc(T.close)}</button></div>`);
  $("#m-no", b).onclick = closeModal;
  $("#a-dir", b).onclick = () => api.open_path(INFO.data_dir);
  $("#a-auto", b).onchange = e => { INFO.auto_update = e.target.checked; api.set_setting("auto_update", e.target.checked); };
  $("#a-check", b).onclick = () => { UPD_SHOWN = false; api.check_updates(true); closeModal(); };
  $("#a-bug", b).onclick = () => { closeModal(); bugDialog(); };
  $("#a-all", b).onclick = () => api.open_url("https://github.com/mr1garik/ios-panic-reader/releases");
  $("#a-iact", b).onclick = () => api.open_url("https://github.com/mr1garik/iActivator/releases/latest");
  $("#a-proj", b).onclick = () => api.open_url("https://github.com/mr1garik/iActivator");
  $("#a-copy", b).onclick = () => { copyText(INFO.donate.address); $("#a-copied", b).textContent = T.copied; };
}

// ---------- настройки и перенос на другой компьютер ----------
function settingsDialog() {
  const opt = (list, cur) => list.map(([k, v]) => `<option value="${esc(k)}" ${k === cur ? "selected" : ""}>${esc(v)}</option>`).join("");
  const b = modal(`<div class="row" style="flex-wrap:nowrap">${icon("gear", "hdr-ic")}<h2 style="margin:0">${esc(T.settings)}</h2></div>
    <div class="cap">${esc(T.s_look)}</div>
    <div class="row" style="gap:12px">
      <label class="small muted" style="flex:1 1 160px">${esc(T.theme)}<select id="st-theme" style="width:100%;margin-top:4px">${opt(Object.entries(INFO.themes), INFO.theme)}</select></label>
      <label class="small muted" style="flex:1 1 160px">${esc(T.lang)}<select id="st-lang" style="width:100%;margin-top:4px">${opt(Object.entries(INFO.langs), INFO.lang)}</select></label>
      <label class="small muted" style="flex:1 1 120px">${esc(T.zoom)}<select id="st-zoom" style="width:100%;margin-top:4px">${opt(ZOOMS.map(z => [String(z), Math.round(z * 100) + "%"]), String(INFO.zoom))}</select></label>
    </div>
    <div class="cap">${esc(T.workshop)}</div>
    <div class="row" style="flex-wrap:nowrap"><input type="text" id="st-ws" style="flex:1" value="${esc(INFO.workshop)}"><button class="btn small" id="st-ws-save">${esc(T.save)}</button></div>
    <div class="cap">${esc(T.s_updates)}</div>
    <label class="chk"><input type="checkbox" id="st-auto" ${INFO.auto_update ? "checked" : ""}> ${esc(T.auto_update)}</label>
    ${INFO.win.on ? `<div class="cap">${esc(T.s_driver)}</div>
    <div class="row" id="st-drv"><span class="muted">…</span></div>
    <div class="cap">${esc(T.s_windows)}</div>
    ${INFO.win.assoc_ok ? `<label class="chk"><input type="checkbox" id="st-assoc" ${INFO.win.assoc ? "checked" : ""}> ${esc(T.s_assoc)}</label><br>` : ""}
    ${INFO.win.autostart_ok ? `<label class="chk" style="margin-top:6px"><input type="checkbox" id="st-start" ${INFO.win.autostart ? "checked" : ""}> ${esc(T.s_autostart)}</label><br>` : ""}
    ${INFO.win.tray_ok ? `<label class="chk" style="margin-top:6px"><input type="checkbox" id="st-tray" ${INFO.win.tray_close ? "checked" : ""}> ${esc(T.s_tray_close)}</label>
    <div class="muted small" style="margin-top:4px">${esc(T.s_tray_hint)}</div>` : ""}` : ""}
    <hr><div class="cap" style="margin-top:0">${esc(T.s_transfer)}</div>
    <div class="muted small">${esc(T.s_transfer_desc)}</div>
    <label class="chk" style="margin-top:10px"><input type="checkbox" id="st-logs"> ${esc(T.s_with_logs)}</label>
    <div class="row" style="margin-top:10px">
      <button class="btn primary" id="st-export">${esc(T.s_export)}</button>
      <button class="btn" id="st-import">${esc(T.s_import)}</button>
      <button class="btn" id="st-dir">${icon("folder")}${esc(T.s_data)}</button></div>
    <div class="modal-foot"><button class="btn" id="m-no">${esc(T.close)}</button></div>`);
  $("#m-no", b).onclick = closeModal;
  $("#st-theme", b).onchange = e => setTheme(e.target.value);
  $("#st-lang", b).onchange = e => { closeModal(); setLang(e.target.value); };
  $("#st-zoom", b).onchange = e => setZoom(+e.target.value);
  $("#st-ws-save", b).onclick = async () => { await api.set_workshop($("#st-ws", b).value); INFO.workshop = $("#st-ws", b).value; toast("ok", T.save + " ✓"); };
  $("#st-auto", b).onchange = e => { INFO.auto_update = e.target.checked; api.set_setting("auto_update", e.target.checked); };
  if (INFO.win.on) {
    driverRow($("#st-drv", b));
    const st = $("#st-start", b), tr = $("#st-tray", b), asc = $("#st-assoc", b);
    if (asc) asc.onchange = async e => { INFO.win.assoc = e.target.checked; await api.set_setting("assoc", e.target.checked); };
    if (st) st.onchange = async e => {
      INFO.win.autostart = e.target.checked; await api.set_setting("autostart", e.target.checked);
      if (e.target.checked && tr) { tr.checked = true; INFO.win.tray_close = true; }
    };
    if (tr) tr.onchange = async e => {
      INFO.win.tray_close = e.target.checked; await api.set_setting("tray_close", e.target.checked);
      if (!e.target.checked && st) { st.checked = false; INFO.win.autostart = false; }
    };
  }
  $("#st-dir", b).onclick = () => api.open_path(INFO.data_dir);
  $("#st-export", b).onclick = () => api.export_data($("#st-logs", b).checked);
  $("#st-import", b).onclick = async () => {
    const r = await api.import_data();
    if (!r) return;
    INFO = await api.app_info(); T = INFO.t; applyTheme(); setZoom(INFO.zoom || 1, false);
    closeModal(); LAST_V = -1;
    if (r.lang_changed) confirmBox(T.lang, T.restart_q, T.restart, () => api.restart());
  };
}

// Драйвер Apple: состояние и установка в один клик (Microsoft Store); программа сама увидит драйвер после установки
async function driverRow(el) {
  if (!el) return;
  const d = await api.driver_status();
  el.innerHTML = d.ok
    ? `<span class="dot green"></span><span>${esc(T.drv_ok)}</span>`
    : `<span class="dot red"></span><span class="t-red">${esc(T.drv_missing)}</span>
       <span style="flex-basis:100%;height:0"></span>
       <button class="btn primary small" id="drv-inst">${esc(T.drv_install)}</button>
       <button class="btn small" id="drv-again">${esc(T.drv_check)}</button>
       <div class="muted small" style="flex-basis:100%">${esc(T.drv_hint)}</div>`;
  const i = $("#drv-inst", el), a = $("#drv-again", el);
  if (i) i.onclick = () => api.install_driver();
  if (a) a.onclick = () => driverRow(el);
}

// ---------- сообщить об ошибке программы ----------
async function bugDialog() {
  const details = await api.bug_report();
  const b = modal(`<h2>${esc(T.bug_title)}</h2><div class="muted small">${esc(T.bug_desc)}</div>
    <div class="cap">${esc(T.bug_what)}</div><textarea id="b-what" rows="4"></textarea>
    <div class="cap">${esc(T.bug_details)}</div>
    <textarea id="b-det" rows="9" style="font-family:var(--mono);font-size:12px"></textarea>
    <div class="modal-foot"><button class="btn" id="m-no">${esc(T.cancel)}</button><button class="btn" id="m-copy">${esc(T.copy)}</button>
      <button class="btn primary" id="m-ok">${esc(T.open_github)}</button></div>`, true);
  $("#b-det", b).value = details;
  $("#b-what", b).focus();
  $("#m-no", b).onclick = closeModal;
  $("#m-copy", b).onclick = () => { copyText($("#b-what", b).value + "\n\n" + $("#b-det", b).value); toast("ok", T.copy + " ✓"); };
  $("#m-ok", b).onclick = () => { api.bug_send($("#b-what", b).value, $("#b-det", b).value); closeModal(); };
}

// ---------- своё описание паники или ошибки ----------
async function entryDialog(source) {
  const f = await api.entry_form(source);
  const opt = (list, cur, empty) => (empty ? `<option value="">${esc(empty)}</option>` : "") +
    list.map(([k, v]) => `<option value="${esc(k)}" ${k === cur ? "selected" : ""}>${esc(v)}</option>`).join("");
  const field = (id, label, val, rows = 0, hint = "") => `<div class="cap">${esc(label)}</div>` +
    (rows ? `<textarea id="${id}" rows="${rows}">${esc(val)}</textarea>` : `<input type="text" id="${id}" value="${esc(val)}" style="width:100%">`) +
    (hint ? `<div class="muted small">${esc(hint)}</div>` : "");
  const b = modal(`<h2>${esc(f.user ? T.edit_entry : T.entry_title)}</h2><div class="muted small">${esc(T.entry_desc)}</div>
    ${field("e-title", T.f_title, f.title)}
    <div class="row" style="flex-wrap:wrap;gap:12px">
      <div style="flex:1 1 220px"><div class="cap">${esc(T.f_part)}</div><select id="e-part" style="width:100%">${opt(f.parts, f.part, T.no_part)}</select></div>
      <div style="flex:1 1 220px"><div class="cap">${esc(T.f_cat)}</div><select id="e-cat" style="width:100%">${opt(f.cats, f.cat)}</select></div></div>
    ${field("e-pattern", T.f_pattern, f.pattern, 0, T.f_pattern_hint)}
    ${field("e-models", T.f_models, f.models)}
    ${field("e-symptoms", T.f_symptoms, f.symptoms, 2)}
    ${field("e-cause", T.f_cause, f.cause, 2)}
    ${field("e-fix", T.f_fix, f.fix, 3)}
    <div class="modal-foot"><button class="btn" id="m-no">${esc(T.cancel)}</button>
      <button class="btn" id="m-send">${esc(T.send_base)}</button><button class="btn primary" id="m-ok">${esc(T.save_local)}</button></div>`, true);
  $("#e-fix", b).focus();
  const read = () => ({ id: f.id, title: $("#e-title", b).value, part: $("#e-part", b).value, cat: $("#e-cat", b).value,
    pattern: $("#e-pattern", b).value, models: $("#e-models", b).value, symptoms: $("#e-symptoms", b).value,
    cause: $("#e-cause", b).value, fix: $("#e-fix", b).value });
  const save = async send => {
    const form = read();
    const id = await api.save_entry(form);
    if (!id) return;
    if (send) api.send_entry(form);
    closeModal(); LAST_V = -1;
    if (VIEW === "kb") renderKb();
  };
  $("#m-no", b).onclick = closeModal;
  $("#m-ok", b).onclick = () => save(false);
  $("#m-send", b).onclick = () => save(true);
}

// ---------- обновление (как в 3uTools) ----------
let UPD_SHOWN = false;
function updateDialog(u) {
  const notes = (u.notes || "").split("\n").map(l => l.trim()).filter(Boolean).map(l =>
    l.startsWith("#") ? `<div class="cap">${esc(l.replace(/^#+\s*/, ""))}</div>` :
    `<p>${esc(l.replace(/\*\*|`/g, "").replace(/^[*-]\s+/, "• "))}</p>`).join("");
  const b = modal(`<div class="row" style="flex-wrap:nowrap"><img src="icon.png" width="56" height="56" alt="">
      <div><h1>${esc(T.update_t.replace("{0}", u.version))}</h1>
      <div class="muted small">${esc(T.installed.replace("{0}", INFO.version))}</div></div></div>
    <div class="cap">${esc(T.whats_new)}</div>
    <div class="rich" style="max-height:46vh;overflow:auto;margin-top:10px">${notes}</div>
    <label class="chk" style="margin-top:12px"><input type="checkbox" id="u-skip"> ${esc(T.skip)}</label>
    <div class="modal-foot"><button class="btn" id="u-later">${esc(T.later)}</button>
      <button class="btn primary" id="u-go">${esc(u.can_self ? T.update_now : T.download)}</button></div>`);
  $("#u-later", b).onclick = () => { api.dismiss_update($("#u-skip", b).checked); closeModal(); };
  $("#u-go", b).onclick = () => { if (u.can_self) api.start_update(); else { api.open_url("https://github.com/mr1garik/ios-panic-reader/releases/latest"); closeModal(); } };
}
function updateProgress(p) {
  const m = $("#modal");
  if (p.state === "failed") { m.dataset.lock = ""; closeModal(); toast("error", p.error); api.cancel_update(); return; }
  m.dataset.lock = "1";
  let box = $("#u-prog");
  if (!box) {
    const b = modal(`<div id="u-prog"><h2>${esc(T.downloading.replace("{0}", p.version || ""))}</h2>
      <div class="muted small" id="u-text">${esc(T.connecting)}</div><div class="progress"><i id="u-bar" style="width:0"></i></div>
      <div class="modal-foot"><button class="btn" id="u-cancel">${esc(T.cancel)}</button></div></div>`);
    $("#u-cancel", b).onclick = () => { api.cancel_update(); m.dataset.lock = ""; closeModal(); };
    box = $("#u-prog");
  }
  const mb = 1048576;
  if (p.state === "installing") { $("#u-text").textContent = T.installing; $("#u-bar").style.width = "100%"; $("#u-cancel")?.remove(); return; }
  if (p.total) { $("#u-bar").style.width = (p.done * 100 / p.total).toFixed(1) + "%";
    $("#u-text").textContent = `${(p.done / mb).toFixed(1)} / ${(p.total / mb).toFixed(1)} MB · ${Math.floor(p.done * 100 / p.total)}%`; }
}

// ---------- мелочи ----------
function toast(kind, text) {
  const t = document.createElement("div");
  t.className = "toast " + (kind || "");
  t.textContent = text;
  $("#toasts").appendChild(t);
  setTimeout(() => t.remove(), kind === "error" ? 9000 : 4500);
}
function menu(anchor, items) {
  const m = $("#menu");
  m.innerHTML = "";
  for (const [label, on, fn] of items) {
    const b = document.createElement("button");
    b.textContent = label; if (on) b.className = "on";
    b.onclick = () => { m.hidden = true; fn(); };
    m.appendChild(b);
  }
  m.hidden = false;
  const r = anchor.getBoundingClientRect(), z = INFO.zoom || 1;
  const mh = m.offsetHeight, mw = m.offsetWidth;
  let top = r.bottom / 1 + 6, left = r.left;
  if (top + mh > window.innerHeight / z) top = r.top - mh - 6;
  if (left + mw > window.innerWidth / z) left = window.innerWidth / z - mw - 8;
  m.style.top = Math.max(8, top) + "px"; m.style.left = Math.max(8, left) + "px";
}
function copyText(text) {
  const ta = document.createElement("textarea");
  ta.value = text; document.body.appendChild(ta); ta.select();
  try { document.execCommand("copy"); } catch (_) { /* нет доступа к буферу */ }
  ta.remove();
  if (navigator.clipboard) navigator.clipboard.writeText(text).catch(() => {});
}
async function drop(e) {
  e.preventDefault();
  const files = [...(e.dataTransfer?.files || [])].map(f => f.path || f.pywebviewFullPath).filter(Boolean);
  if (files.length && await api.load_paths(files)) show("phone");
}

// сбои страницы — в журнал программы (их увидит «Сообщить об ошибке»)
window.addEventListener("error", e => { try { api.log_error(`${e.message} @ ${e.filename}:${e.lineno}`); } catch (_) { /* */ } });
window.addEventListener("unhandledrejection", e => { try { api.log_error("promise: " + (e.reason && (e.reason.stack || e.reason.message) || e.reason)); } catch (_) { /* */ } });

if (window.pywebview) boot();
else window.addEventListener("pywebviewready", boot);
if (location.protocol.startsWith("http")) window.addEventListener("load", boot);
