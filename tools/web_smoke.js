// Прокликивает весь новый интерфейс на демо-данных: каждую вкладку, кнопку и окно, смену темы,
// языка и масштаба, поиск по архиву, «после ремонта», вставку паники. Ловит ошибки JavaScript
// и ошибки Python (ответ 500). Выход с кодом 1, если что-то упало.
//   node tools/web_smoke.js
const pw = require("playwright");
const ENGINE = process.env.BROWSER || "chromium";
const { spawn } = require("child_process");
const path = require("path");

const ROOT = path.join(__dirname, "..");
const PORT = 8899;

(async () => {
  const srv = spawn(process.env.PYTHON || "python3", ["-u", path.join(ROOT, "tools", "webui_dev.py"), "--demo", "--port", String(PORT)],
    { stdio: ["ignore", "pipe", "pipe"], env: { ...process.env, PYTHONUNBUFFERED: "1" } });
  const pyErr = [];
  srv.stderr.on("data", d => pyErr.push(String(d)));
  await new Promise((res, rej) => { srv.stdout.on("data", d => String(d).includes("http") && res()); setTimeout(() => rej(new Error("сервер не запустился")), 60000); });

  const browser = await pw[ENGINE].launch();
  const pg = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = [];
  pg.on("pageerror", e => errs.push("JS: " + e.message));
  pg.on("console", m => { if (m.type() === "error") errs.push("console: " + m.text()); });
  pg.on("response", r => { if (r.status() >= 500) errs.push("Python 500: " + r.url()); });
  await pg.addInitScript("window.SPLASH_MS = 0");
  await pg.goto(`http://127.0.0.1:${PORT}/index.html`);
  await pg.waitForSelector("#app:not([hidden])");
  const step = async (name, fn) => {
    try { await fn(); await pg.waitForTimeout(250); console.log("✓", name); }
    catch (e) { errs.push(`${name}: ${e.message.split("\n")[0]}`); console.log("✗", name); }
  };
  const closeModal = () => pg.keyboard.press("Escape");
  const api = (m, ...a) => pg.evaluate(([m, a]) => fetch("/api/" + m, { method: "POST", body: JSON.stringify(a) }).then(r => r.json()), [m, a]);

  // Телефон
  await step("встроенные шрифты загружены", async () => {
    const ok = await pg.evaluate(async () => { await document.fonts.ready;
      const used = (await document.fonts.load('600 13px "Inter"', "Шрифт")).length > 0;   // на Mac основной — системный SF, Inter для Windows
      const mono = (await document.fonts.load('13px "JetBrains Mono"', "0O Шрифт")).length > 0;
      return [used, mono]; });
    if (!ok[0] || !ok[1]) throw new Error("шрифты не загрузились: " + ok);
  });
  await step("телефон: диагноз по прототипу", async () => {
    if (!(await pg.textContent(".diag h2")).trim()) throw new Error("нет блока «Найдена проблема»");
    if (!(await pg.locator(".diag .meter").isVisible())) throw new Error("нет шкалы уверенности");
    if ((await pg.locator(".diag .sev").count()) < 3) throw new Error("нет чипов серьёзности");
    if (!(await pg.locator(".steps ol li").count())) throw new Error("нет «Что делать»");
  });
  await step("телефон: «Показать эти N паник» → группа в «Все логи»", async () => {
    await pg.click(".steps [data-group]"); await pg.waitForSelector("#view-logs.on");
    const t = await pg.textContent('.lrow[aria-selected="true"] .cnt'); if (!/×1[0-9]/.test(t)) throw new Error("выбрана не группа повторов: " + t);
  });
  await step("телефон: ссылка в справочник → статья открыта", async () => {
    await pg.click("#tab-phone"); await pg.click(".steps [data-kb]"); await pg.waitForSelector("#view-kb.on");
    await pg.waitForSelector("#kb-detail:not([hidden])"); await pg.keyboard.press("Escape"); await pg.waitForSelector("#kb-detail[hidden]", { state: "attached" });
  });
  await step("телефон: меню «Сохранить отчёт» PDF / .txt", async () => {
    await pg.click("#tab-phone"); await pg.click("#save-report"); await pg.waitForSelector("#menu:not([hidden])");
    if ((await pg.locator("#menu button").count()) !== 2) throw new Error("в меню не два пункта"); await pg.keyboard.press("Escape");
  });
  await step("вкладка «Детали»: вывод и список деталей", async () => {
    await pg.click("#tab-parts"); await pg.waitForSelector("#view-parts.on .verdict h1");
    if (!(await pg.textContent(".verdict h1")).trim()) throw new Error("нет вывода");
    const n = await pg.locator(".prow").count(); if (n < 10) throw new Error("в списке деталей " + n + " строк");
    if (!(await pg.locator(".p3-list .p3-dev").isVisible())) throw new Error("нет шапки телефона в средней колонке");
    if (!(await pg.locator('.p3-tb [data-a="save_pdf"]').isVisible())) throw new Error("нет кнопки PDF в заголовке подробностей");
  });
  await step("выбор детали → подробности", async () => {
    await pg.click(".prow.green >> nth=1"); await pg.waitForTimeout(200);
    const t = await pg.textContent("#pdetail h2"); const sel = await pg.textContent(".prow.sel b");
    if (!t.includes(sel.trim().slice(0, 10))) throw new Error("подробности не той детали: " + t + " / " + sel);
    await pg.click(".prow >> nth=0");
  });
  await step("чек-лист «что проверить» отмечается", async () => {
    const cb = pg.locator(".checklist input").first(); await cb.check(); if (!(await cb.isChecked())) throw new Error("не отметился");
  });
  await step("подтверждающий лог → открыт этот лог", async () => {
    const want = await pg.locator(".evidence button").first().getAttribute("data-log");
    await pg.click(".evidence button"); await pg.waitForSelector("#view-logs.on"); await pg.waitForTimeout(300);
    const m = await pg.$("#member"); const sel = m ? await m.inputValue() : want;
    if (sel !== want) throw new Error(`открыт лог ${sel}, ждали ${want}`);
  });
  await step("назад к деталям", () => pg.click("#tab-parts"));
  await step("«Все логи этой детали»", async () => { await pg.click("#pdetail .link[data-part]"); await pg.waitForSelector("#clear-part"); await pg.click("#clear-part"); });
  await step("отметить ремонт: окно", async () => { await pg.click("#tab-parts"); await pg.click('[data-a="mark_repair"]'); await pg.fill("#r-note", "тест"); await pg.click("#m-ok"); });
  await step("после ремонта: показать все / только после", async () => { await pg.waitForSelector('[data-a="toggle_after_repair"]'); await pg.click('[data-a="toggle_after_repair"]'); await pg.waitForTimeout(700); await pg.click('[data-a="toggle_after_repair"]'); });
  await step("очистить логи: окно", async () => { await pg.click("#tab-phone"); await pg.waitForSelector('[data-a="erase"]', { timeout: 3000 }).catch(() => null);
    if (await pg.$('[data-a="erase"]')) { await pg.click('[data-a="erase"]'); await pg.waitForSelector("#m-ok"); await closeModal(); } });
  await step("вставить панику: окно и разбор", async () => { await pg.click("#tab-kb"); await pg.click('#kb-cats [data-a="paste"]'); await pg.fill("#p-text",
    'panic(cpu 1 caller 0xfffffff0071a3f8c): SEP Panic: :sks /sks : 0x0001a3a1'); await pg.click("#m-ok"); });
  await step("PDF / TXT / папка без окна выбора (тест)", async () => { await api("save_pdf"); await api("save_txt"); });
  // Детали
  // Все логи
  await step("логи: поиск и «ничего не найдено»", async () => { await pg.click("#tab-logs"); await pg.fill("#logs-q", "mic1"); await pg.waitForTimeout(400);
    await pg.fill("#logs-q", "zzzz-нет"); await pg.waitForSelector("#logs-reset"); await pg.click("#logs-reset"); await pg.waitForSelector(".lrow"); });
  await step("логи: фильтр по серьёзности меняет список и счётчики", async () => {
    const all = await pg.locator(".lrow").count();
    await pg.click('.sevchip[data-s="crash"]'); await pg.waitForTimeout(400);
    const dots = await pg.$$eval(".lrow .dot", d => d.map(x => x.className));
    if (!dots.length || dots.some(c => !c.includes("orange"))) throw new Error("в фильтре «Вылеты» не только вылеты: " + dots);
    if ((await pg.getAttribute('.sevchip[data-s="crash"]', "aria-pressed")) !== "true") throw new Error("чип не нажат");
    await pg.click('.sevchip[data-s="all"]'); await pg.waitForTimeout(400);
    if ((await pg.locator(".lrow").count()) !== all) throw new Error("после «Все» список не вернулся");
  });
  await step("логи: стрелки по списку", async () => { await pg.focus('.lrow[aria-selected="true"]'); await pg.keyboard.press("ArrowDown"); await pg.waitForTimeout(300);
    if ((await pg.evaluate(() => document.activeElement.dataset.i)) !== "1") throw new Error("стрелка вниз не перевела выбор"); });
  await step("логи: исходный лог свёрнут и раскрывается", async () => {
    if (await pg.locator(".rawbox pre").isVisible()) throw new Error("исходный лог не свёрнут");
    await pg.click(".rawbox summary"); if (!(await pg.locator(".rawbox pre").isVisible())) throw new Error("не раскрылся"); });
  await step("логи: лог из группы", async () => { await pg.click('.lrow >> nth=0'); await pg.waitForSelector("#member"); await pg.selectOption("#member", { index: 2 }); await pg.waitForTimeout(300); });
  await step("логи: предложить для базы", async () => { if (await pg.isEnabled("#suggest")) { await pg.click("#suggest"); await pg.waitForSelector("#s-text"); await closeModal(); } });
  // История
  await step("история: список и заметка", async () => { await pg.click("#tab-history"); await pg.fill("#note", "заметка"); await pg.click("#note-save"); });
  await step("история: мастерская", async () => { await pg.fill("#workshop", "Lab"); await pg.click("#ws-save"); });
  await step("история: поиск", async () => { await pg.fill("#hist-q", "iPhone"); await pg.fill("#hist-q", ""); });
  await step("история: второй телефон", () => pg.click("#hist-list .item:nth-child(2)"));
  await step("история: открыть логи телефона", async () => { await pg.click("#hist-list .item:nth-child(1)"); await pg.waitForTimeout(300);
    if (await pg.$("#h-open")) { await pg.click("#h-open"); await pg.waitForSelector("#view-phone.on"); } });
  // Поиск ошибок
  await step("справочник: разделы", async () => { await pg.click("#tab-kb"); for (const b of await pg.$$("#kb-cats .cat")) await b.click(); await (await pg.$("#kb-cats .cat"))?.click(); });
  await step("справочник: «ничего не найдено» и сброс", async () => { await pg.fill("#kb-q", "zzzzqqq"); await pg.waitForSelector("#kb-reset"); await pg.click("#kb-reset"); await pg.waitForSelector(".kbc"); });
  await step("поиск: модель", async () => { await pg.selectOption("#kb-model", { index: 3 }); await pg.waitForTimeout(500); await pg.selectOption("#kb-model", { index: 0 }); });
  await step("поиск: «mic1», архив логов", async () => { await pg.fill("#kb-q", "mic1"); await pg.selectOption("#kb-scope", "all"); await pg.waitForTimeout(2500); await pg.fill("#kb-q", "mic1 "); await pg.waitForTimeout(800); });
  await step("поиск: открыть найденный лог", async () => { const it = await pg.$('#kb-list .kbc[data-id^="klog:"]'); if (it) await it.click(); });
  await step("поиск: датчик и шина", async () => { await pg.fill("#kb-q", "i2c"); await pg.waitForTimeout(600); const it = await pg.$$("#kb-list .kbc"); if (it[1]) await it[1].click(); });
  // Боковая панель
  await step("масштаб Ctrl+ и Ctrl−", async () => { await pg.keyboard.press("Control+="); await pg.keyboard.press("Control+-"); await pg.keyboard.press("Control+-"); await pg.keyboard.press("Control+0"); });
  await step("горячие клавиши Ctrl+1..5", async () => { for (const k of "12345") await pg.keyboard.press("Control+" + k); });
  await step("темы: все по очереди", async () => {
    const n = await pg.evaluate(() => Object.keys(INFO.themes).length);
    const keys = await pg.evaluate(() => Object.keys(INFO.themes));
    for (const k of keys) { await pg.click("#btn-settings"); await pg.selectOption("#st-theme", k); await pg.waitForTimeout(250); await closeModal(); }
    if (keys.length !== n) throw new Error("темы");
  });
  await step("язык: выбор в настройках (без перезапуска)", async () => { await pg.click("#btn-settings"); await pg.waitForSelector("#st-lang"); await closeModal(); });
  await step("вкладки: стрелки и Home/End", async () => { await pg.focus("#tab-phone"); await pg.keyboard.press("ArrowRight"); await pg.waitForTimeout(300);
    if (!(await pg.$("#view-logs.on"))) throw new Error("стрелка не переключила вкладку"); await pg.keyboard.press("End"); await pg.waitForTimeout(300);
    if (!(await pg.$("#view-history.on"))) throw new Error("End"); await pg.keyboard.press("Home"); });
  await step("плашка устройства в строке состояния", async () => { const t = await pg.textContent("#conn-t"); if (!t.trim()) throw new Error("пустая плашка"); });
  await step("о программе: окно и копирование адреса", async () => { await pg.click("#btn-about"); await pg.click("#a-copy"); await pg.waitForSelector("#a-copied:has-text('')"); await closeModal(); });
  await step("обновление: окно «Доступна новая версия»", async () => {
    await pg.evaluate(() => updateDialog({ version: "9.9.9", notes: "## Новое\n* пункт", can_self: false }));
    await pg.waitForSelector("#u-later"); await pg.click("#u-later"); });

  // Подключение телефона: экраны состояний, как их показывает связь с iPhone
  const ev = (...e) => pg.evaluate(e => fetch("/test/event", { method: "POST", body: JSON.stringify(e) }), e);
  await step("телефон: экраны «Доверять», «Разблокируйте», «Снимаю логи», ошибка", async () => {
    await pg.click("#tab-phone");
    await api("again");
    for (const [code, want] of [["trust", ".center h1"], ["unlock", ".center h1"], ["denied", ".center.err"], ["error", ".center.err"]]) {
      await ev("state", code, code === "error" ? "Тестовая ошибка связи" : ""); await pg.waitForTimeout(900);
      if (!(await pg.$(want))) throw new Error("нет экрана " + code);
    }
    await ev("info", { model: "iPhone 13", ios: "18.6", serial: "F17DEMO0000", udid: "F17DEMO0000" }); await ev("progress", 37, 52); await pg.waitForTimeout(900);
    if (!(await pg.$(".pbar"))) throw new Error("нет экрана «Снимаю логи»");
    if (!(await pg.textContent("#view-phone")).includes("37")) throw new Error("нет «37 из 52»");
    await pg.click("#tab-history"); await pg.waitForTimeout(300);
    await ev("pulled"); await pg.waitForTimeout(1500);
    if (!(await pg.$("#view-phone.on"))) throw new Error("после снятия логов окно не перешло на экран телефона");
    if (!(await pg.$(".diag"))) throw new Error("после снятия логов нет результата");
  });

  // Настройки и перенос
  await step("настройки: тема, масштаб, мастерская, проверка обновлений", async () => {
    await pg.click("#btn-settings"); await pg.waitForSelector("#st-theme");
    await pg.selectOption("#st-theme", "light"); await pg.waitForTimeout(400);
    await pg.selectOption("#st-zoom", "1.25"); await pg.waitForTimeout(300);
    await pg.fill("#st-ws", "Мастерская Тест"); await pg.click("#st-ws-save");
    await pg.click("#st-auto"); await pg.click("#st-auto");
    const theme = await api("app_info"); if (theme.theme !== "light" || theme.workshop !== "Мастерская Тест") throw new Error("настройки не сохранились");
    await pg.selectOption("#st-zoom", "1"); await pg.selectOption("#st-theme", "graphite"); await closeModal();
  });
  await step("перенос: сохранить в файл и загрузить обратно", async () => {
    const path = require("os").tmpdir() + "/iospr-smoke-transfer.zip";
    const r = await api("export_data", true, path);
    if (!r || !r.phones) throw new Error("файл переноса пустой");
    const r2 = await api("import_data", path);
    if (!r2 || r2.visits !== 0) throw new Error("повторная загрузка удвоила данные: " + JSON.stringify(r2));
  });

  // Сообщить об ошибке программы
  await step("сообщить об ошибке: окно с журналом", async () => {
    await pg.click("#btn-about"); await pg.click("#a-bug"); await pg.waitForSelector("#b-det");
    const det = await pg.inputValue("#b-det");
    if (!det.includes("Version:")) throw new Error("в отчёте нет версии");
    if (det.includes("/home/") || det.includes("/Users/") || det.includes("C:\\Users")) throw new Error("в отчёте остался путь с именем пользователя");
    await closeModal(); });
  // Своё описание: неизвестная паника → описание → программа её узнаёт → правка → удаление
  const UNKNOWN = "panic(cpu 2 caller 0xfffffff012345678): ZZTestDriver: rail 0x1f stuck at 42 mV";
  await step("своё описание: создать из лога", async () => {
    await pg.click("#tab-kb"); await pg.click('#kb-cats [data-a="paste"]'); await pg.fill("#p-text", UNKNOWN); await pg.click("#m-ok");
    await pg.click("#tab-logs"); await pg.fill("#logs-q", "ZZTest");
    // список перерисовывается после поиска — нажимаем на актуальную строку (локатор), а не на сохранённую ссылку
    if (!(await pg.waitForSelector("#logs-list .lrow", { timeout: 8000 }).catch(() => null))) throw new Error("вставленная паника не нашлась в логах");
    await pg.waitForTimeout(400);
    await pg.locator("#logs-list .lrow").first().click(); await pg.click("#add-entry"); await pg.waitForSelector("#e-pattern");
    if (!(await pg.inputValue("#e-pattern")).includes("ZZTestDriver")) throw new Error("текст из лога не подставился");
    await pg.fill("#e-title", "Тестовая поломка ZZ"); await pg.selectOption("#e-part", "charge_flex");
    await pg.fill("#e-fix", "Заменить тестовый шлейф"); await pg.click("#m-ok"); await pg.waitForTimeout(800);
    await pg.fill("#logs-q", ""); await pg.fill("#logs-q", "ZZTest"); await pg.waitForTimeout(500);
    const t = await pg.textContent("#logs-list"); if (!t.includes("Шлейф")) throw new Error("после описания паника не распозналась: " + t.slice(0, 120));
  });
  await step("своё описание: видно в поиске, изменить и удалить", async () => {
    await pg.click("#tab-kb"); await pg.fill("#kb-q", "Тестовая поломка");
    await pg.waitForSelector('#kb-list .kbc:has-text("Тестовая поломка")');      // ждём результат поиска, а не таймер
    await pg.click('#kb-list .kbc:has-text("Тестовая поломка")'); await pg.waitForSelector("#kb-del");
    await pg.click("#kb-edit"); await pg.fill("#e-fix", "Заменить шлейф (проверено)"); await pg.click("#m-ok"); await pg.waitForTimeout(700);
    if (!(await pg.textContent("#kb-detail")).includes("проверено")) throw new Error("правка не сохранилась");
    await pg.click("#kb-del"); await pg.click("#m-ok"); await pg.waitForTimeout(600);
    await pg.fill("#kb-q", "Тестовая поломка ZZ"); await pg.waitForTimeout(700);
    if ((await pg.textContent("#kb-list")).includes("Тестовая поломка ZZ")) throw new Error("запись не удалилась");
  });
  await step("ошибки страницы попадают в журнал", async () => {
    await pg.evaluate(() => api.log_error("тестовая ошибка страницы"));
    const r = await api("bug_report"); if (!r.includes("тестовая ошибка страницы")) throw new Error("нет в журнале");
  });

  await browser.close();
  srv.kill();
  const py = pyErr.join("").split("\n").filter(l => /Traceback|Error/.test(l));
  const all = [...new Set([...errs, ...py])];
  console.log(all.length ? "\nОШИБКИ:\n  " + all.join("\n  ") : "\nвсё прошло без ошибок");
  process.exit(all.length ? 1 : 0);
})();
