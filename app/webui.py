# -*- coding: utf-8 -*-
"""Новый интерфейс: окно с веб-страницей (pywebview) и Python за ним.

Backend держит состояние программы (телефон, логи, история, обновление) и отдаёт странице
готовые к показу данные — уже переведённые. Страница (app/web) только рисует.
Связь: в программе — pywebview (window.pywebview.api), в тестах — HTTP (tools/webui_dev.py).
Если веб-окно недоступно (например, нет WebView2 на старой Windows), запускается прежнее окно (gui.py).
"""

import os
import queue
import subprocess
import sys
import threading
import urllib.parse
from collections import Counter
from datetime import datetime

import core
import i18n
import report_pdf
import themes
import winint
import updater
import views
from core import APP_TITLE, build_verdict, collect_files, parse_log, parse_pasted, parts_table
from device import DeviceWatcher, device_support
from history import History, phone_key
from i18n import _, plural
from knowledge_base import CATEGORIES, KB, PRODUCTS

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"
WEB_DIR = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "web")

IACTIVATOR_URL = "https://github.com/mr1garik/iActivator"
IACTIVATOR_DOWNLOAD = "https://github.com/mr1garik/iActivator/releases/latest"
DONATE_ADDRESS = "TQKtZpsdz7pm9cuXWPE3ZQEboPHva4Uuas"   # USDT, сеть TRC20 (Tron)
DONATE_NETWORK = "USDT · TRC20 (Tron)"
ISSUES_URL = "https://github.com/mr1garik/ios-panic-reader/issues/new?"

# Где искать на плате: сторона/зона (для схемы) и что проверить. Общие подсказки по узлам,
# без номеров микросхем конкретной модели — их смотрите по схеме своей платы.
BOARD = {
    "battery": ("battery", _("Аккумулятор и его разъём на плате"),
                _("Разъём аккумулятора, сам аккумулятор, контроллер аккумулятора (на шлейфе аккумулятора).")),
    "charge_flex": ("bottom", _("Низ телефона: шлейф зарядки и его разъём на плате"),
                    _("Шлейф зарядки (нижний микрофон, барометр), разъём шлейфа на плате, следы влаги у разъёма.")),
    "top_flex": ("top", _("Верх телефона: верхний шлейф (датчики, фронтальная камера, микрофон)"),
                 _("Верхний шлейф и его разъём на плате, датчик приближения, фронтальный микрофон.")),
    "display": ("screen", _("Дисплей и тач: разъёмы дисплея на плате"),
                _("Разъёмы дисплея и тача, сам дисплей (проверка заведомо рабочим).")),
    "camera": ("top", _("Верх платы: разъёмы камер"),
               _("Основная и фронтальная камеры, их разъёмы, цепи питания камер.")),
    "biometry": ("top", _("Face ID / Touch ID и их разъём"),
                 _("Модуль Face ID или кнопка Touch ID и шлейф, разъём на плате, Secure Enclave в процессоре.")),
    "baseband": ("board", _("Модемная часть платы"),
                 _("Модем и его питание, антенны, SIM-лоток и eSIM.")),
    "wifi": ("board", _("Модуль Wi-Fi / Bluetooth на плате"),
             _("Модуль Wi-Fi/Bluetooth, его антенны и питание.")),
    "audio": ("bottom", _("Аудиокодек и динамики"),
              _("Аудиокодек, полифонический динамик, разговорный динамик.")),
    "usb": ("bottom", _("Разъём зарядки, контроллер зарядки и USB"),
            _("Разъём зарядки, контроллер USB (Tristar/Hydra), контроллер зарядки.")),
    "board": ("board", _("Системная плата: питание, память, процессор"),
              _("Контроллер питания (PMU), память (NAND), процессор; у «бутербродных» плат — связь половин.")),
    "software": ("none", _("Программная часть"), _("Обновите или восстановите iOS; если не помогло — проверьте питание.")),
}


def _ui_strings():
    """Подписи интерфейса на текущем языке (страница не знает переводов)."""
    return {
        "phone": _("Телефон"), "parts": _("Детали"), "logs": _("Все логи"), "history": _("История"), "kb": _("Справочник ошибок"),
        "sections": _("Разделы"), "wait_s2": _("Разблокируйте телефон и нажмите «Доверять». Программа сама снимет логи и покажет, что с телефоном."),
        "connect": _("Подключить iPhone"), "open_log": _("Открыть файл лога…"), "keep_cable": _("Не отключайте кабель"),
        "connected_t": _("{0} подключён"), "reading_n": _("Снимаю логи… {0} из {1}"), "foot_wait": _("Ожидание iPhone…"),
        "foot_reading": _("{0} подключён · снимаю логи"), "readfail_t": _("Не удалось прочитать файл"),
        "found": _("Найдена проблема"), "confidence": _("Уверенность"), "what_to_do": _("Что делать"),
        "kb_more": _("Подробнее в справочнике: {0}"), "save_report": _("Сохранить отчёт"), "open_logs_dir": _("Открыть папку с логами"),
        "other_phone2": _("Подключить другой телефон"), "sev_all": _("Все"), "sev_panic": _("Паники"), "sev_crash": _("Вылеты"),
        "severity": _("Серьёзность"), "logs_ph": _("mic1, NAND, Telegram…"), "no_match": _("Ничего не найдено"),
        "no_match_s": _("Попробуйте другое слово или сбросьте фильтр."), "reset": _("Сбросить фильтр"),
        "raw_show": _("Показать исходный текст лога"), "kb_article": _("Статья в справочнике"), "log_of_group": _("Лог из группы"),
        "times": _("раз"), "kb_ph": _("например: перезагружается, 4013, нет сети"), "categories": _("Разделы справочника"),
        "scope": _("Где искать"), "foot_kb": _("Справочник: паники, датчики, коды iTunes, симптомы"),
        "foot_parts": _("Детали: состояние и сбои по каждой детали"), "foot_hist": _("Телефонов в истории: {0}"),
        "clear_filter": _("Убрать фильтр: {0}"), "saved": _("Сохранено"), "copied": _("Скопировано"), "file_kind": _("Тип"),
        "about": _("О программе"), "theme": _("Цветовая тема"), "lang": _("Язык"),
        "wait_t": _("Подключите iPhone кабелем"), "wait_s": _("Логи снимутся сами, и программа скажет, что не так."),
        "trust_t": _("Нажмите «Доверять» на iPhone"), "trust_s": _("Разблокируйте телефон и подтвердите подключение."),
        "unlock_t": _("Разблокируйте iPhone"), "unlock_s": _("Введите код-пароль на телефоне."),
        "reading_t": _("Снимаю логи…"), "reading_s": _("Не отключайте телефон."),
        "denied_t": _("Доступ запрещён"), "denied_s": _("Переподключите кабель и нажмите «Доверять»."),
        "error_t": _("Не удалось прочитать iPhone"), "nodriver_t": _("Не найден драйвер Apple"),
        "nodriver_s": _("Установите «Apple Devices» из Microsoft Store (или iTunes) и переподключите телефон."),
        "open_file": _("Открыть файл лога…"), "open_folder": _("Открыть папку…"), "paste": _("Из буфера"),
        "again": _("Попробовать снова"), "other_phone": _("Подключить другой телефон"),
        "mark_repair": _("Отметить ремонт"), "pdf": _("PDF для клиента"), "txt": _("Отчёт .txt"),
        "show_logs": _("Посмотреть логи"), "folder": _("Папка с логами"), "erase": _("Очистить логи на телефоне…"),
        "erase_note": _("Копия уже сохранена на компьютере"),
        "found_none": _("Проблем не найдено"), "phone_ok": _("Телефон в порядке"),
        "how": _("Как ведёт себя"), "why": _("Почему"), "fix": _("Что делать"), "where": _("Где искать на плате"),
        "important": _("Важно"), "not_urgent": _("Не срочно"), "part_logs": _("Показать логи этой детали →"),
        "probability": _("Вероятность по деталям"), "probability_hint": _("Доля паник, которые указывают на деталь. Нажмите, чтобы увидеть почему."),
        "groups": _("Группы ошибок"), "chart": _("Паники по дням"), "chart_n": _("паник: {0}"), "bat_title": _("Ёмкость аккумулятора по визитам"), "bat_cycles": _("{0} циклов"), "bat_limit": _("80% — пора менять"), "chart_repair": _("ремонт"), "chart_before": _("До ремонта"), "chart_after": _("После ремонта"), "chart_mixed": _("{0} до ремонта, {1} после"), "other": _("Что ещё нашлось в логах"),
        "prev": _("Этот телефон уже был"), "battery": _("Аккумулятор"), "cycles": _("Циклы"), "panics": _("Паник"),
        "network": _("Сеть / IMEI"), "search": _("Поиск"), "only_panics": _("Только паники"), "raw": _("Исходный текст лога"),
        "suggest": _("Предложить для базы"), "no_logs": _("Логов нет. Подключите телефон или откройте файл лога."),
        "phones_seen": _("Телефоны, которые подключали"), "workshop": _("Мастерская (для PDF)"), "save": _("Сохранить"),
        "note": _("Заметка"), "save_note": _("Сохранить заметку"), "visits": _("Визиты"), "repairs": _("Ремонты"),
        "open_logs": _("Открыть логи"), "delete_phone": _("Удалить из истории"), "pick_phone": _("Выберите телефон слева"),
        "kb_hint": _("Код ошибки, слово, датчик, процесс или строка из паники. Например: 4013, mic1, перезагружается, SEP, i2c3, SpringBoard"),
        "scope_base": _("Только база"), "scope_logs": _("База + открытые логи"), "scope_all": _("База + все логи в архиве"),
        "model": _("Модель"), "all_models": _("Все модели"), "nothing": _("Ничего не найдено. Попробуйте другое слово или код."),
        "parts_title": _("Детали — состояние и сбои"), "part": _("Деталь"), "data": _("Данные с телефона"),
        "fails": _("Сбои в логах"), "status": _("Статус"), "st_green": _("в порядке"), "st_orange": _("подозрение"), "st_red": _("проблема"),
        "cnt_green": _("без сбоев"), "cnt_orange": _("есть подозрения"), "cnt_red": _("есть проблемы"),
        "cancel": _("Отмена"), "ok": _("OK"), "close": _("Закрыть"), "later": _("Позже"), "update_now": _("Обновить сейчас"),
        "download": _("Скачать"), "skip": _("Не напоминать об этой версии"), "whats_new": _("Что нового"),
        "check_updates": _("Проверить обновления"), "all_versions": _("Все версии"), "auto_update": _("Проверять обновления при запуске"),
        "data_dir": _("Ваши данные (история, логи, заметки) хранятся отдельно от программы и при обновлении не удаляются:"),
        "other_projects": _("Другие проекты"), "iact_desc": _("Активация и настройка iPhone в один клик: активация, язык, регион, Wi-Fi и пропуск экранов настройки. Windows и macOS, бесплатно."),
        "iact_dl": _("Скачать iActivator"), "project": _("О проекте"), "support": _("Поддержать проект"),
        "support_desc": _("Программа бесплатная. Если она помогает в работе, можно поддержать автора:"),
        "copy_addr": _("Скопировать адрес"), "copied": _("Адрес скопирован"),
        "usdt_only": _("Отправляйте только USDT и только в сети TRC20 — перевод в другой сети пропадёт."),
        "repair_title": _("Отметить ремонт"), "repair_desc": _("С этого момента программа будет показывать только новые сбои — так видно, помог ли ремонт. Подключите телефон после ремонта ещё раз."),
        "repair_what": _("Что сделано"), "repair_erase": _("Стереть старые логи на телефоне (копия останется на компьютере)"),
        "mark": _("Отметить"), "erase_title": _("Очистить логи на телефоне?"),
        "erase_desc": _("На телефоне будут удалены все логи сбоев (паники, вылеты программ). Копия уже сохранена на компьютере, в папке с логами. После ремонта на телефоне появятся только новые логи — так проще проверить, что всё исправлено."),
        "erase_this": _("Очистить на этом телефоне"), "paste_title": _("Разобрать текст паники"),
        "paste_desc": _("Вставьте текст паники (из Настройки → Конфиденциальность → Аналитика или из сообщения клиента)."),
        "analyze": _("Разобрать"), "suggest_desc": _("Так база пополняется реальными случаями. Из лога убраны серийный номер, IMEI, UDID, почта и пути к файлам. Ниже — ровно то, что будет отправлено; можно поправить или дописать, какая деталь оказалась неисправной. Откроется страница GitHub — отправляете вы сами."),
        "open_github": _("Открыть на GitHub"), "copy": _("Скопировать"), "downloading": _("Загрузка версии {0}"),
        "connecting": _("Подключение…"), "installing": _("Файл проверен. Устанавливаю — программа перезапустится…"),
        "restart_q": _("Изменение вступит после перезапуска программы. Перезапустить сейчас?"), "restart": _("Перезапустить"),
        "found_in": _("В базе ошибок"), "in_logs": _("В логах"), "model_profile": _("Профиль модели"),
        "show_all": _("Показать все логи"), "only_after": _("Только после ремонта"), "zoom": _("Масштаб"),
        "board_hint": _("Схема — ориентир: точное место смотрите по схеме своей платы."),
        "bug": _("Сообщить об ошибке"), "bug_title": _("Сообщить об ошибке программы"),
        "bug_desc": _("Опишите, что случилось. Программа добавит версию, систему и журналы ошибок — без серийных номеров, IMEI и путей. Откроется страница GitHub — отправляете вы сами."),
        "bug_what": _("Что случилось и что вы делали перед этим"),
        "bug_details": _("Что будет отправлено вместе с описанием"),
        "add_entry": _("Добавить своё описание"), "edit_entry": _("Изменить своё описание"),
        "entry_title": _("Своё описание ошибки"),
        "entry_desc": _("Запись сохранится у вас, и программа сразу начнёт узнавать такую ошибку в логах. По желанию её можно отправить в общую базу."),
        "f_title": _("Название"), "f_part": _("Деталь"), "f_cat": _("Раздел"),
        "f_pattern": _("Текст из лога, по которому узнавать"),
        "f_pattern_hint": _("Адреса и числа программа заменит на «любые» — подойдёт для логов с другими цифрами."),
        "f_symptoms": _("Как ведёт себя телефон"), "f_cause": _("Почему (если известно)"),
        "f_fix": _("Что помогло / как исправить"), "f_models": _("Модели"),
        "save_local": _("Сохранить у себя"), "send_base": _("Сохранить и отправить в общую базу"),
        "delete": _("Удалить"), "no_part": _("— не указано —"),
        "dev_ios": _("Система"), "dev_source": _("Из файлов логов"), "dev_serial": _("Серийный номер"),
        "dev_connected": _("Подключён"), "dev_disconnected": _("Отключён"), "no_device": _("Нет устройства"), "version_n": _("версия {0}"),
        "likely_fault": _("Вероятная неисправность"), "possible_fault": _("Возможная проблема"),
        "n_of_total": _("{0} из {1} паник"), "share": _("Доля"), "ok_parts": _("В норме: {0}"), "s_windows": _("Windows"), "s_autostart": _("Запускать вместе с Windows (в трее)"),
        "s_tray_close": _("При закрытии окна сворачивать в трей"),
        "s_tray_hint": _("Программа ждёт телефон в фоне: подключили iPhone — окно откроется само. Выйти — правой кнопкой по значку в трее."),
        "s_driver": _("Драйвер Apple"), "drv_ok": _("Установлен и работает"),
        "drv_missing": _("Не установлен — без него Windows не видит iPhone"), "drv_install": _("Установить Apple Devices"),
        "drv_hint": _("Откроется Microsoft Store. После установки программа сама увидит телефон — перезапуск не нужен."),
        "drv_check": _("Проверить ещё раз"),
        "s_assoc": _("Открывать логи .ips двойным кликом и через меню правой кнопки"), "ok_grp": _("В норме"), "faults_grp": _("Неисправности"),
        "first_last": _("{0} паник · первая {1} · последняя {2}"), "no_faults": _("Сбоев в логах нет"),
        "evidence": _("Подтверждающие логи"), "all_part_logs": _("Все логи этой детали ({0})"),
        "settings": _("Настройки"), "s_look": _("Вид"), "s_updates": _("Обновления"),
        "s_transfer": _("Перенос на другой компьютер"),
        "s_transfer_desc": _("Один файл с настройками, историей телефонов (визиты, ремонты, заметки) и своими описаниями ошибок. На другом компьютере данные из файла добавятся к имеющимся — ничего не затрётся."),
        "s_with_logs": _("Вместе с логами телефонов (файл будет больше)"),
        "s_export": _("Сохранить в файл…"), "s_import": _("Загрузить из файла…"),
        "s_data": _("Папка с данными"),
        "erase_all": _("На всех подключённых ({0})"), "update_t": _("Доступна новая версия {0}"),
        "installed": _("Установлена версия {0}. Ваши данные при обновлении не изменятся."),
    }


def _when(s, fmt="%d.%m.%Y %H:%M"):
    try:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S").strftime(fmt)
    except (TypeError, ValueError):
        return str(s or "")[:16]


def _highlights(l):
    """Что подсветить в исходном тексте лога: найденные строки, датчики, процесс."""
    out = set(l["missing_sensors"])
    for e, hit in l["findings"]:
        if isinstance(hit, str) and 2 < len(hit) < 120:
            out.add(hit)
    for k in ("process", "exception"):
        if l.get(k) and len(l[k]) < 80:
            out.add(l[k])
    return sorted(out, key=len, reverse=True)[:30]


SEV_LEVEL = {"panic": "red", "crash": "orange", "jetsam": "gray", "other": "gray"}


def _sev_label(sev):
    return {"panic": _("Паника"), "crash": _("Вылет приложения"), "jetsam": "Jetsam", "other": _("Прочее")}[sev]


def _group_title(g):
    """Название вида ошибки: деталь и отсутствующие датчики — «Шлейф зарядки (нет mic1, prs0)»."""
    l = g["items"][0]
    if g["sev"] != "panic":
        return views.log_title(l)
    part = core.panic_part(l)
    sensors = sorted(set(l["missing_sensors"]))
    if part:
        name = core.PART_NAMES[part]
        return (name.split(" (")[0] + _(" (нет {0})", ", ".join(sensors))) if sensors else name
    return core.main_cause(l)


def _span(seconds):
    m = max(1, round(seconds / 60))
    if m < 60:
        return _("{0} мин", m)
    h = round(m / 60)
    if h < 48:
        return _("{0} ч", h)
    d = round(h / 24)
    return _("{0} {1}", d, plural(d, "день", "дня", "дней"))


def _frequency(dts):
    """«повторяется каждые ~3 мин · 12 раз за 36 мин» — для серии повторов; иначе пусто."""
    every = core.repeat_interval(dts)
    if every is None:
        return ""
    n = len(dts)
    total = (dts[-1] - dts[0]).total_seconds()
    times = _("{0} {1}", n, plural(n, "раз", "раза", "раз|много"))
    when = _("за {0}", _span(total)) if total <= 6 * 3600 else _("с {0} по {1}", f"{dts[0]:%d.%m}", f"{dts[-1]:%d.%m}")
    return _("повторяется каждые ~{0}", _span(every)) + f" · {times} {when}"


def _sections(l):
    """Разделы разбора лога: как ведёт себя, почему, что делать. Пусто — если лог не опознан."""
    e = next((e for e, _hit in l["findings"] if e["id"] not in ("wd_generic", "missing_sensor")), None)
    e = e or (l["findings"][0][0] if l["findings"] else None)
    why = []
    for sname in dict.fromkeys(l["missing_sensors"]):
        d = core.sensor_info(sname)
        why.append(f"{sname} — {d['name']}. {core.sensor_where(d['where'], l.get('product') or '')}".strip())
    if not e and not why:
        return []
    out = []
    if e and e.get("symptoms"):
        out.append({"key": "how", "title": _("Как ведёт себя"), "text": e["symptoms"]})
    text = " ".join(why) if why else (e or {}).get("cause", "")
    if text:
        out.append({"key": "why", "title": _("Почему"), "text": (_("Система не видит: ") + text) if why else text})
    if e and e.get("fix"):
        out.append({"key": "fix", "title": _("Что делать"), "text": e["fix"]})
    return out


# Карточки справочника: цвет метки серьёзности по разделу и короткое название раздела
CAT_LEVEL = {"Паника ядра": "red", "Ошибка iTunes / восстановления": "red", "Симптомы телефона": "red",
             "Датчики (Missing sensor)": "orange", "Шины I2C": "orange"}
CAT_SHORT = {"Паника ядра": "Паники", "Датчики (Missing sensor)": "Датчики", "Вылет приложения": "Приложения",
             "Ошибка iTunes / восстановления": "Ошибки iTunes", "Логи и версии iOS": "Логи и iOS",
             "Симптомы телефона": "Симптомы"}


def _kb_text(typ, key):
    """Одна-две фразы для карточки справочника."""
    if typ == "entry":
        e = KB[key]
        t = (e.get("cause") or e.get("symptoms") or "").strip()
    elif typ == "sensor":
        d = core.sensor_info(key)
        t = core.sensor_where(d["where"], "")
    elif typ == "i2c":
        b = core.I2C_BUSES[key]
        t = ", ".join(b.get("devices", [])[:4]) if isinstance(b.get("devices"), list) else ""
    else:
        t = ""
    if len(t) > 150:
        cut = t[:150]
        t = (cut[:cut.rfind(". ") + 1] if ". " in cut[40:] else cut.rsplit(" ", 1)[0] + "…")
    return t


def _readable(l):
    """Программа поняла файл: это паника, отчёт о сбое или лог iOS с моделью/версией, а не случайный текст."""
    return bool(l.get("is_panic") or l.get("exception") or l.get("process") or l.get("bug_type")
                or l.get("product") or l.get("os"))


class _Events(queue.Queue):
    """Очередь событий телефона; listener(ev) узнаёт о событии сразу, даже когда окно скрыто в трее."""
    listener = None

    def put(self, item, block=True, timeout=None):
        super().put(item, block, timeout)
        if self.listener:
            try:
                self.listener(item)
            except Exception:
                pass


class Backend:
    """Состояние программы и все действия. Методы без «_» вызывает страница."""

    def __init__(self, with_device=True):
        self.history = History()
        self.logs, self.known = [], set()
        self._failed = []                  # файлы, которые не удалось разобрать при последнем открытии
        self.dev = None
        self.prev_visit = None
        self.after_repair = True
        self.phone_state = "nodriver" if not device_support() else "start"
        self.error_text = ""
        self.connected, self.udid_names = set(), {}
        self.events = _Events()
        self.goto = None                   # открыть раздел на странице (файл открыли из другой копии программы)
        self.notices = []                  # сообщения для страницы (тосты, окна)
        self.version_seen = 0              # растёт при каждом изменении — страница перерисовывается
        self.update_info = None
        self.update_progress = None        # {"done", "total", "state": downloading|installing|failed, "error"}
        self.read_progress = None          # (снято, всего или None) пока снимаются логи
        self._cancel = None
        self.archive, self.archive_busy = None, False
        self._kb_logs = []                 # логи, найденные последним поиском
        self.window = None                 # окно pywebview (для диалогов)
        self.watcher = None
        if with_device and device_support():
            self.watcher = DeviceWatcher(self.events)
            self.watcher.start()

    # ------------------------------------------------------------------ служебное
    def _changed(self):
        self.version_seen += 1

    def _notice(self, kind, text, title=""):
        self.notices.append({"kind": kind, "text": text, "title": title})
        self._changed()

    def _data_dir(self):
        return os.path.dirname(core.logs_root())

    def _repair(self):
        return self.history.last_repair(phone_key(self.dev)) if self.dev else None

    def _view_logs(self):
        r = self._repair()
        if r and self.after_repair:
            return core.logs_since(self.logs, r[0])
        return self.logs

    def _load(self, paths):
        new = []
        self._failed = []
        for f in collect_files(paths):
            if f in self.known:
                continue
            self.known.add(f)
            try:
                new.append(parse_log(f))
            except Exception:
                self._failed.append(os.path.basename(f))
        self.logs.extend(new)
        self.logs.sort(key=lambda l: str(l["date"]), reverse=True)
        self._changed()
        return new

    def _device_lines(self):
        d = self.dev
        if not d:
            ls = [l for l in self.logs if l["product"]]
            if ls:
                return [(_("Устройство"), core.device_label(ls[0])), ("iOS", ls[0]["os"] or "—"),
                        (_("Источник"), _("файлы логов"))]
            return []
        out = [(_("Модель"), f"{d['model']} ({d['product']})"), ("iOS", f"{d['ios']} ({d['build']})"),
               (_("Серийный номер"), d.get("serial") or "—"), ("IMEI", d.get("imei") or _("не прочитан"))]
        if d.get("battery_health") is not None:
            out.append((_("Аккумулятор"), _("{0}% ({1}), {2} циклов", d['battery_health'],
                                            d.get('battery_mah', ''), d.get('battery_cycles', '?'))))
        return out

    def _dialog(self, kind, **kw):
        """Окно выбора файла/папки pywebview; в тестах — None."""
        if not self.window:
            return None
        import webview
        mode = {"open": webview.OPEN_DIALOG, "folder": webview.FOLDER_DIALOG, "save": webview.SAVE_DIALOG}[kind]
        return self.window.create_file_dialog(mode, **kw)

    # ------------------------------------------------------------------ события
    def poll(self):
        """Страница спрашивает раз в полсекунды: что изменилось."""
        while True:
            try:
                ev = self.events.get_nowait()
            except queue.Empty:
                break
            self._event(ev)
        notices, self.notices = self.notices, []
        goto, self.goto = self.goto, None
        return {"v": self.version_seen, "state": self.phone_state, "notices": notices, "goto": goto, "conn": self._conn_label(),
                "update": self.update_progress, "update_info": self.update_info and {
                    "version": self.update_info["version"],
                    "notes": self.update_info["notes"],
                    "can_self": bool(updater.can_self_update() and self.update_info["asset"])}}

    def _conn_label(self):
        """Подпись внизу меню: какой iPhone сейчас подключён кабелем ("" — нет устройства)."""
        if not (self.watcher and self.connected):
            return ""
        u = self.dev.get("udid") if self.dev and self.dev.get("udid") in self.connected else sorted(self.connected)[0]
        names = [self.udid_names.get(x) or "iPhone" for x in [u] + sorted(self.connected - {u})]
        return names[0] + (f" +{len(names) - 1}" if len(names) > 1 else "")

    def _event(self, ev):
        kind = ev[0]
        if kind == "state":
            if not (ev[1] == "wait" and self.phone_state == "result"):
                self.phone_state, self.error_text = ev[1], ev[2]
            if ev[1] in ("error", "nodriver") and ev[2]:
                _log_error("device", f"{ev[1]}: {ev[2]}"[:2000])
        elif kind == "open":             # двойной клик по .ips / «Открыть в iOS Panic Reader» при запущенной программе
            if self._open(list(ev[1])):
                self.goto = "phone"
        elif kind == "info":
            self.dev = ev[1]
            self.phone_state = "reading"
            self.read_progress = None
        elif kind == "progress":           # «Снимаю логи… 37 из 52»
            self.read_progress = (ev[1], ev[2])
        elif kind == "pulled":
            self.dev = ev[1]
            self.logs.clear()
            self.known.clear()
            self.after_repair = True
            self.archive = None
            self._load([self.dev["dir"]])
            self.prev_visit = self.history.add_visit(self.dev, build_verdict(self._view_logs(), self.dev),
                                                     self._view_logs())
            self._write_phone_report()
            self.connected.add(self.dev.get("udid"))
            self.udid_names[self.dev.get("udid")] = self.dev.get("model") or "iPhone"
            self.phone_state = "result"
        elif kind == "disconnected":
            self.connected.discard(ev[1])
            if self.phone_state != "result":
                self.phone_state = "wait"
        elif kind == "erased":
            ok, failed = ev[1], ev[2]
            if ok and not failed:
                self._notice("ok", _("Старые логи на телефоне стёрты ({0}). Копия осталась в папке с логами на компьютере.", len(ok)))
            elif failed:
                self._notice("error", _("Стёрто на {0} из {1}. Не удалось:\n", len(ok), len(ok) + len(failed)) +
                             "\n".join(f"• {self.udid_names.get(u, u[:8])}: {why}" for u, why in failed))
        elif kind == "archive_ready":
            self.archive, self.archive_busy = ev[1], False
        elif kind == "log":                 # ошибка связи с iPhone — в журнал для «Сообщить об ошибке»
            _log_error("device", str(ev[1])[:2000])
        self._changed()

    def _write_phone_report(self):
        if not self.dev or not self.dev.get("dir"):
            return
        try:
            with open(os.path.join(self.dev["dir"], core.REPORT_FILE), "w", encoding="utf-8") as fh:
                fh.write(core.build_text_report(self._view_logs(), self.dev, self._device_lines()))
        except OSError:
            pass

    # ------------------------------------------------------------------ общие сведения
    def app_info(self):
        theme = self.history.setting("theme", "system")
        key, pal = themes.resolve(theme)
        return {
            "version": updater.current_version(), "lang": i18n.LANG, "langs": i18n.LANGS,
            "theme": theme, "theme_key": key, "themes": {k: _(v) for k, v in themes.NAMES.items()},
            "palette": pal, "tokens": themes.ds_tokens(key, pal), "dark": key in themes.DARK_THEMES, "zoom": self.history.setting("zoom", 1.0), "t": _ui_strings(),
            "mod": "⌘" if IS_MAC else "Ctrl", "data_dir": self._data_dir(),
            "auto_update": self.history.setting("auto_update", True), "has_device": bool(self.watcher),
            "win": {"on": IS_WIN, "autostart_ok": winint.autostart_supported(), "autostart": winint.autostart_enabled(),
                    "tray_ok": winint.tray_available(), "tray_close": bool(self.history.setting("tray_close", False)),
                    "assoc_ok": winint.assoc_supported(), "assoc": winint.assoc_enabled()},
            "donate": {"address": DONATE_ADDRESS, "network": DONATE_NETWORK},
            "workshop": self.history.setting("workshop", "") or "",
            # чипы справочника в порядке прототипа: Все / Симптомы / Паники / Датчики / Ошибки iTunes / Приложения, потом редкие
            "categories": [["Все", _("Все")]] + [[c, _(CAT_SHORT[c])] for c in (
                "Симптомы телефона", "Паника ядра", "Датчики (Missing sensor)", "Ошибка iTunes / восстановления",
                "Вылет приложения", "Логи и версии iOS") if c in CATEGORIES] + [[_("Шины I2C"), _("Шины I2C")]],
            "models": [[n, c] for n, c in core.model_choices()],
        }

    # ------------------------------------------------------------------ экран «Телефон»
    def phone(self):
        st = self.phone_state
        # подключение нового телефона (Доверять / разблокировать / снимаю логи / ошибка) показывается
        # поверх прошлого результата — как в прежнем окне
        if st != "result":
            rp = self.read_progress if st == "reading" else None
            return {"state": st, "error": self.error_text, "dev": self._dev_view(), "has_dev": bool(self.dev),
                    "progress": {"done": min(rp[0], rp[1] or rp[0]), "total": rp[1]} if rp else None}
        logs = self._view_logs()
        d = self.dev
        panics = core.phone_panics(logs)
        problems = build_verdict(logs, d)
        repair = self._repair()
        self._chart_end = self._chart_window()
        out = {"state": "result", "dev": self._dev_view(), "has_dev": bool(d), "chips": self._chips(), "stats": self._stats(panics),
               "connected": bool(self.watcher and d and d.get("udid") in self.connected),
               "dir": (d or {}).get("dir"), "prev": None, "repair": None,
               "problems": [], "probability": [], "groups": [], "chart": None, "other": []}
        if self.prev_visit:
            v = self.prev_visit
            out["prev"] = {"date": _when(v["date"]), "text": ", ".join(v["problems"]) or _("проблем не было"),
                           "level": v.get("level", "green"),
                           "battery": _("Аккумулятор тогда: {0}%", v["battery"]) if v.get("battery") is not None else ""}
        if repair:
            when, rnote = repair
            if self.after_repair:
                text = (_("После ремонта снова {0} {1} — проблема не устранена или есть другая.", len(panics),
                          plural(len(panics), 'паника', 'паники', 'паник')), "red") if panics else \
                    (_("После ремонта паник нет. Показаны только новые сбои."), "green")
            else:
                text = (_("Показаны все логи, включая те, что были до ремонта."), "muted")
            out["repair"] = {"title": _("Ремонт отмечен {0}", f"{when:%d.%m.%Y %H:%M}") + (f": {rnote}" if rnote else ""),
                             "text": text[0], "level": text[1], "after": self.after_repair}
        for p in problems:
            board = BOARD.get(p["part"])
            out["problems"].append({
                "level": p["level"], "part": p["part"], "title": p["title"], "how": p["how"], "why": p["why"],
                "fix": [f.rstrip(".") for f in p["fix"]], "note": p["note"], "count": p.get("count", 0),
                "board": board and {"zone": board[0], "title": board[1], "text": board[2]}})
        if not problems:
            msg = (_("После ремонта не было ни одной паники ядра.") if not panics else
                   _("После ремонта паники единичные и не указывают на конкретную деталь.")) if repair and self.after_repair \
                else (_("В логах нет ни одной паники ядра.") if not panics else
                      _("Паники единичные и не указывают на конкретную деталь."))
            if d and d.get("battery_health") is not None:
                msg += _(" Аккумулятор: {0}%.", d['battery_health'])
            out["ok_text"] = msg
        out["parts"] = self._parts_view(logs, d, panics, out["problems"])
        # вероятность по деталям: доля паник, указывающих на деталь
        if panics:
            parts = Counter(core.panic_part(p) for p in panics)
            for part, n in parts.most_common():
                if part is None:
                    continue
                causes = Counter(core.main_cause(p) for p in panics if core.panic_part(p) == part)
                out["probability"].append({
                    "part": part, "title": core.PART_NAMES[part], "pct": round(n * 100 / len(panics)),
                    "n": n, "total": len(panics),
                    "why": _("{0} из {1} {2} указывают на эту деталь. Причины в логах: {3}.", n, len(panics),
                             plural(len(panics), 'паники', 'паник', 'паник'),
                             "; ".join(f"{c} ({k})" for c, k in causes.most_common(3)))})
        # группы ошибок
        groups = Counter()
        for l in logs:
            groups[(views.log_level(l), views.log_title(l))] += 1
        out["groups"] = [{"level": lvl, "title": t, "n": n, "total": len(logs)}
                         for (lvl, t), n in sorted(groups.items(), key=lambda kv: (kv[0][0] != "red", -kv[1]))[:8]]
        if self._chart_end:
            data = core.panics_by_day(self.logs, 30, datetime.combine(self._chart_end, datetime.max.time()))
            if data:
                out["chart"] = self._chart(self.logs, repair)
                out["chart"]["title"] = _("Паники по дням · {0} – {1} · всего {2}", f"{data[0][0]:%d.%m}",
                                          f"{data[-1][0]:%d.%m}", sum(n for _d, n in data))
                if repair:
                    out["chart"]["split"] = self._repair_split(self.logs, repair[0])
        out["diag"] = self._diagnosis(logs, panics, out["problems"])
        n = len(self.logs)
        out["foot"] = _("Готово · {0} {1}", n, plural(n, "лог", "лога", "логов")) + (
            " · " + _("сохранены в {0}", d["dir"]) if d and d.get("dir") else "")
        crashes = [l for l in logs if not l["is_panic"] and l["exception"]]
        jetsam = [l for l in logs if "Jetsam" in l["kind"] or l["bug_type"] == "298"]
        if crashes:
            apps = Counter(l["process"] or "?" for l in crashes)
            top = ", ".join(f"{a} ({n})" for a, n in apps.most_common(4))
            out["other"].append(("orange", _("{0} {1} {2}: {3} — ошибки приложений, с железом не связано", len(crashes),
                                             plural(len(crashes), 'вылет', 'вылета', 'вылетов'),
                                             _('приложения') if len(crashes) == 1 else _('приложений'), top)))
        if jetsam:
            out["other"].append(("gray", _("{0} раз не хватило памяти (Jetsam) — это нормально", len(jetsam))))
        return out

    def _diagnosis(self, logs, panics, problems):
        """Главный вывод для экрана «Телефон»: что сломано, насколько уверены, сколько и каких сбоев,
        что делать и куда перейти (справочник, эти логи)."""
        sev = Counter(core.severity(l) for l in logs)
        last = max((d for d in (core.log_local_dt(l) for l in panics) if d), default=None)
        out = {"counts": {"panic": len(panics), "crash": sev["crash"], "jetsam": sev["jetsam"]},
               "last": f"{last:%d.%m %H:%M}" if last else "", "problem": None, "chips": []}
        for key, level, forms in (("panic", "red", ("паника", "паники", "паник")),
                                  ("crash", "orange", ("вылет", "вылета", "вылетов")), ("jetsam", "gray", None)):
            n = out["counts"][key]
            if n:
                out["chips"].append({"level": level, "text": f"{n} " + (plural(n, *forms) if forms else "jetsam")})
        if last:
            out["chips"].append({"level": "red", "text": _("последняя {0}", out["last"])})
        if not problems:
            return out
        p = problems[0]
        groups = [g for g in core.group_logs(panics) if core.panic_part(g["items"][0]) == p["part"]]
        top = groups[0] if groups else None
        same = len(top["items"]) if top else p["count"]
        share = same / len(panics) if panics else 0
        level = "high" if share >= .8 and same >= 3 else "mid" if share >= .5 else "low"
        how = p["how"].split(". ")[0].rstrip(".") + "."
        out["problem"] = {
            "title": p["title"].split(" (")[0], "level": p["level"],
            "text": f"{how} {p['why']}", "fix": p["fix"],
            "confidence": {"level": level, "label": {"high": _("высокая"), "mid": _("средняя"), "low": _("низкая")}[level],
                           "pct": round(share * 100),
                           "text": _("{0} из {1} {2} одинаковые", same, len(panics), plural(len(panics), "паники", "паник", "паник"))},
            "group": top["key"] if top else None, "group_n": same,
            "group_label": _("Показать эти {0} {1}", same, plural(same, "паника", "паники", "паник")) if same > 1 else _("Показать этот лог"),
            "kb": self._kb_link(top["items"][0] if top else None)}
        return out

    @staticmethod
    def _kb_link(l):
        """Статья справочника для лога: запись базы по найденной причине, иначе первый отсутствующий датчик."""
        if not l:
            return None
        ids = {e["id"]: i for i, e in enumerate(KB)}
        for e, _hit in l["findings"]:
            if e["id"] in ids and e["id"] not in ("wd_generic", "missing_sensor"):
                return {"id": f"entry:{ids[e['id']]}", "title": e["title"]}
        for s in l["missing_sensors"]:
            return {"id": f"sensor:{s}", "title": _("Датчик {0} — {1}", s, core.sensor_info(s)["name"])}
        return None

    def _chart_window(self):
        """Последний день окна графика: сегодня, а если за месяц паник не было — день последней паники."""
        if not any(l["is_panic"] for l in self.logs):
            return None
        if any(n for _d, n in core.panics_by_day(self.logs, 30)):
            return datetime.now().date()
        last = max((core.log_local_dt(l) for l in self.logs if l["is_panic"] and core.log_local_dt(l)), default=None)
        return last.date() if last else None

    def _chart(self, logs, repair):
        """Паники по дням за 30 дней (окно общее для телефона и для каждой детали).
        Каждый день — [дата, всего, из них после ремонта]: до ремонта столбик серый, после — цветной."""
        end = getattr(self, "_chart_end", None)
        end_dt = datetime.combine(end, datetime.max.time()) if end else None
        data = core.panics_by_day(logs, 30, end_dt)
        after = dict(core.panics_by_day(core.logs_since(logs, repair[0]), 30, end_dt)) if repair else {}
        return {"days": [[f"{day:%d.%m}", n, after.get(day, 0) if repair else n] for day, n in data],
                "repair": f"{repair[0]:%d.%m}" if repair else None}

    def _part_chart(self, pid):
        """График паник одной детали — по всем логам телефона, в том же окне, что общий график."""
        if not getattr(self, "_chart_end", None):
            return None
        mine = [l for l in self.logs if l["is_panic"] and core.panic_part(l) == pid]
        c = self._chart(mine, self._repair())
        total = sum(d[1] for d in c["days"])
        if not total:
            return None
        c["title"] = _("Паники этой детали по дням · {0} – {1} · всего {2}", c["days"][0][0], c["days"][-1][0], total)
        return c

    @staticmethod
    def _repair_split(logs, when):
        """Плитки «до / после ремонта»: сколько паник и за сколько дней."""
        dts = [core.log_local_dt(l) for l in logs if l["is_panic"]]
        dts = [d for d in dts if d]
        before = [d for d in dts if d < when]
        after = [d for d in dts if d >= when]

        def span(days):
            if days < 1:
                return _("меньше суток")
            return _("за {0} {1}", days, plural(days, "день", "дня", "дней"))
        b_days = (when.date() - min(before).date()).days + 1 if before else 0
        a_days = (datetime.now() - when).days
        return {"before": {"n": len(before), "sub": span(b_days) if before else ""},
                "after": {"n": len(after), "sub": span(a_days)}}

    def _parts_view(self, logs, dev, panics, problems):
        """Все детали для главного экрана: статус, сколько паник, когда, доказательства и что делать."""
        index = {id(l): i for i, l in enumerate(self.logs)}
        prob = {p["part"]: p for p in problems}
        by_part = {}
        for p in panics:
            by_part.setdefault(core.panic_part(p), []).append(p)
        rows = []
        for (pid, _name), (name, data, fails, level) in zip(core.PARTS, parts_table(logs, dev)):
            items = sorted(by_part.get(pid, []), key=lambda l: str(l["date"]), reverse=True)
            dates = [core.log_local_dt(l) for l in items if core.log_local_dt(l)]
            rows.append({
                "part": pid, "name": name, "data": "" if data == "—" else data, "level": level, "n": len(items),
                "pct": round(len(items) * 100 / len(panics)) if panics else 0,
                "first": f"{min(dates):%d.%m.%Y}" if dates else "", "last": f"{max(dates):%d.%m.%Y %H:%M}" if dates else "",
                "cause": core.main_cause(items[0]) if items else "",
                "evidence": [{"id": index.get(id(l)), "date": str(l["date"])[:16],
                              "text": (", ".join(l["missing_sensors"]) and "Missing sensor(s): " + " ".join(l["missing_sensors"]))
                              or core.main_cause(l)} for l in items[:3]],
                "problem": prob.get(pid),
                "chart": self._part_chart(pid)})      # и после ремонта: серые «до» и пусто «после»
        # сначала неисправные, потом под подозрением, потом в норме; внутри — по числу паник
        order = {"red": 0, "orange": 1, "green": 2}
        rows.sort(key=lambda r: (order.get(r["level"], 3), -r["n"]))
        return rows

    def _dev_view(self):
        d = self.dev
        if d:
            return {"model": d.get("model"), "sub": f"iOS {d.get('ios', '')} · {d.get('serial', '')}",
                    "imei": d.get("imei") or ""}
        first = next((l for l in self.logs if l["product"]), None)
        return {"model": first["model"] if first else _("Логи из файлов"),
                "sub": (first["os"] if first else "") or _("телефон не подключён"), "imei": ""}

    def _chips(self):
        d = self.dev or {}
        product = d.get("product") or next((l["product"] for l in self.logs if l["product"]), "")
        chips = []
        if product:
            chips.append(("model", f"{PRODUCTS.get(product, product)} · {product}"))
        os_ = d.get("ios") or next((l["os"] for l in self.logs if l["os"]), "")
        if os_:
            chips.append(("ios", os_ if str(os_).startswith("iOS") or "OS" in str(os_) else f"iOS {os_}"))
        f = core.model_family(product) if product else None
        if f:
            chips.append(("port", "USB-C" if f >= 15 else "Lightning"))
            chips.append(("bio", "Face ID" if f >= 10 else "Touch ID"))
        if d.get("battery_health") is not None:
            chips.append(("battery", f"{d['battery_health']}% · {d.get('battery_cycles', '?')} " + _("циклов")))
        return [{"kind": k, "text": t} for k, t in chips]

    def _stats(self, panics):
        d = self.dev or {}
        out = []
        if d.get("battery_health") is not None:
            h = d["battery_health"]
            out.append(("battery", f"{h}%", "green" if h >= 90 else "orange" if h >= 80 else "red"))
        if d.get("battery_cycles") is not None:
            out.append(("cycles", str(d["battery_cycles"]), None))
        out.append(("panics", str(len(panics)), "green" if not panics else ("orange" if len(panics) < 3 else "red")))
        if d.get("is_iphone"):
            out.append(("network", "OK" if d.get("imei") else _("нет"), "green" if d.get("imei") else "red"))
        return [{"key": k, "value": v, "level": lvl} for k, v, lvl in out]

    # ------------------------------------------------------------------ экран «Детали»
    def parts(self):
        rows = parts_table(self._view_logs(), self.dev)
        title = (self.dev or {}).get("model") or next((l["model"] for l in self.logs if l["model"]), _("телефона"))
        return {"title": _("Детали {0} — состояние и сбои", title),
                "rows": [{"name": n, "data": d, "fails": f, "level": lvl, "part": None} for n, d, f, lvl in rows],
                "counts": {k: sum(r[3] == k for r in rows) for k in ("green", "orange", "red")},
                "original": _("Посмотреть, какие детали заменены, можно на самом iPhone: Настройки → Основные → Об этом устройстве → «История деталей и обслуживания» (iOS 15.2+, iPhone XS и новее). Там будет «Оригинальная деталь Apple» или «Неизвестная деталь». Автоматическая проверка в программе появится после тестов на реальных телефонах."),
                "original_t": _("Оригинальность деталей")}

    # ------------------------------------------------------------------ экран «Все логи»
    def logs_list(self, q="", sev="all", part=None, only_panic=False):
        """Логи, сгруппированные по сигнатуре: одна строка на вид ошибки с числом повторов.
        Счётчики по серьёзности считаются по найденному (с учётом поиска), фильтр по серьёзности — сверху."""
        if only_panic:
            sev = "panic"
        q = (q or "").strip().lower()
        index = {id(l): i for i, l in enumerate(self.logs)}
        found = []
        for l in self.logs:
            if part and core.panic_part(l) != part:
                continue
            if q and q not in (views.log_title(l) + l["panic"] + l["process"] + " ".join(l["missing_sensors"]) +
                               core.main_cause(l) + os.path.basename(l["file"])).lower():
                continue
            found.append(l)
        counts = Counter(core.severity(l) for l in found)
        shown = found if sev in ("all", None, "") else [l for l in found if core.severity(l) == sev]
        groups = []
        for g in core.group_logs(shown):
            first = g["items"][0]
            n = len(g["items"])
            when = f"{g['last']:%d.%m %H:%M}" if g["last"] else str(first["date"])[:16]
            kind = _sev_label(g["sev"]) if g["sev"] != "other" else core.tkind(first["kind"])
            groups.append({
                "key": g["key"], "id": index[id(first)], "ids": [index[id(l)] for l in g["items"]],
                "title": _group_title(g), "sev": g["sev"], "level": SEV_LEVEL[g["sev"]], "n": n, "kind": kind,
                "date": when, "sub": " · ".join([when, _("последняя из серии")] if n > 1 else [when]) + " · " + kind,
                "meta": " · ".join([when, kind] + ([_("группа из {0} {1}", n, plural(n, "одинакового", "одинаковых", "одинаковых"))]
                                                   if n > 1 else [])),
                "freq": _frequency(g["dts"]),
                "dates": [str(l["date"])[:16] for l in g["items"]]})
        groups_n = len(groups)
        panics = sum(1 for l in shown if core.severity(l) == "panic")
        return {"groups": groups, "items": groups,
                "counts": {"all": len(found), "panic": counts["panic"], "crash": counts["crash"], "jetsam": counts["jetsam"]},
                "total": len(self.logs),
                "summary": _("{0} {1} · {2} {3} · сгруппировано в {4} {5}", len(shown),
                             plural(len(shown), "лог", "лога", "логов"), panics, plural(panics, "паника", "паники", "паник"),
                             groups_n, plural(groups_n, "вид", "вида", "видов")),
                "part_title": core.PART_NAMES.get(part) if part else None}

    def log_detail(self, i):
        l = self.logs[int(i)]
        raw = l.get("raw") or ""
        if not raw:
            try:
                raw = core._read_text(l["file"]) if os.path.isfile(l["file"]) else l.get("panic", "")
            except Exception:
                raw = l.get("panic", "")
        return {"parts": views.log_parts(l), "raw": raw[:200000], "highlights": _highlights(l),
                "suggest": core.report_for_database(l) if core.has_content(l) else "",
                "sections": _sections(l), "kb": self._kb_link(l), "date": str(l["date"])[:16]}

    # ------------------------------------------------------------------ экран «История»
    def history_list(self, q=""):
        q = (q or "").strip().lower()
        rows = []
        items = sorted(self.history.phones.items(),
                       key=lambda kv: (kv[1]["visits"][-1]["date"] if kv[1]["visits"] else ""), reverse=True)
        for key, p in items:
            v = p["visits"][-1] if p["visits"] else {}
            result = ", ".join(v.get("problems", [])) or _("в порядке")
            hay = " ".join([p.get("model", ""), p.get("serial", key), p.get("imei", ""), p.get("note", ""), result]).lower()
            if q and q not in hay:
                continue
            rows.append({"key": key, "model": p.get("model", "?"), "serial": p.get("serial", key),
                         "date": _when(v.get("date", "")), "result": result, "level": v.get("level", "green")})
        return rows

    def phone_history(self, key):
        p = self.history.get(key)
        if not p:
            return None
        return {"key": key, "model": p.get("model", "?"),
                "sub": _("Серийный {0}", p.get('serial', key)) + (f" · IMEI {p['imei']}" if p.get("imei") else ""),
                "note": p.get("note", ""),
                "repairs": [{"date": _when(r["date"]), "note": r.get("note") or _("без описания")}
                            for r in reversed(p.get("repairs", []))],
                "visits": [{"date": _when(v["date"]) + f" · iOS {v.get('ios', '?')}", "level": v.get("level", "green"),
                            "text": (", ".join(v.get("problems", [])) or _("проблем не найдено")) + " · " +
                            ", ".join(([_("аккумулятор {0}%", v['battery'])] if v.get("battery") is not None else []) +
                                      [_("паник {0}", v.get('panics', 0))])}
                           for v in reversed(p.get("visits", []))],
                "battery": self._battery_points(p),
                "has_logs": bool(views.phone_folder(p.get("serial", key)))}

    @staticmethod
    def _battery_points(p):
        """Ёмкость аккумулятора по визитам (по времени): для графика нужны хотя бы две точки."""
        pts = []
        for v in p.get("visits", []):
            if v.get("battery") is None:
                continue
            try:
                when = datetime.strptime(v["date"], "%Y-%m-%d %H:%M:%S")
            except (KeyError, ValueError):
                continue
            pts.append({"t": when.timestamp(), "d": f"{when:%d.%m.%y}", "v": v["battery"], "c": v.get("cycles")})
        pts.sort(key=lambda x: x["t"])
        return pts if len(pts) >= 2 else []

    def set_note(self, key, note):
        self.history.set_note(key, note)
        return True

    def delete_phone(self, key):
        self.history.delete(key)
        self._changed()
        return True

    def set_workshop(self, name):
        self.history.set_setting("workshop", name or "")
        return True

    def open_history_logs(self, key):
        p = self.history.get(key) or {}
        folder = views.phone_folder(p.get("serial", key))
        if not folder:
            return False
        self.dev, self.prev_visit = None, None
        self.logs.clear()
        self.known.clear()
        self._load([folder])
        self.phone_state = "result"
        return True

    def history_report(self, key):
        p = self.history.get(key) or {}
        folder = views.phone_folder(p.get("serial", key))
        if not folder:
            return None
        logs = []
        for f in collect_files([folder]):
            try:
                logs.append(parse_log(f))
            except Exception:
                pass
        logs.sort(key=lambda l: str(l["date"]), reverse=True)
        last = (p.get("visits") or [{}])[-1]
        lines = [(_("Модель"), p.get("model", "?")), ("iOS", last.get("ios") or "—"),
                 (_("Серийный номер"), p.get("serial") or "—"), ("IMEI", p.get("imei") or "—")]
        if last.get("battery") is not None:
            lines.append((_("Аккумулятор"), f"{last['battery']}%"))
        if p.get("note"):
            lines.append((_("Заметка"), p["note"]))
        return self._save_text(core.build_text_report(logs, None, lines),
                               _("Отчёт {0} {1}.txt", p.get("model", _("телефон")), f"{datetime.now():%Y-%m-%d}"))

    # ------------------------------------------------------------------ экран «Поиск ошибок»
    def kb(self, q="", cat="Все", scope="base_logs", model=""):
        product = dict(core.model_choices()).get(model) if model else None
        rows = views.kb_rows((q or "").strip(), cat, product)
        groups = []
        if product:
            groups.append({"title": _("Профиль модели: {0}", model), "items": [
                {"id": f"model:{product}", "title": _("Профиль модели: {0}", model), "where": "", "level": "blue"}]})
        groups.append({"title": _("В базе ошибок ({0})", len(rows)),
                       "items": [{"id": f"{typ}:{key}", "title": title,
                                  "where": _("Своя запись") if typ == "entry" and KB[key].get("user") else _(c),
                                  "level": "green" if typ == "entry" and KB[key].get("user") else "",
                                  "sev": CAT_LEVEL.get(c, "gray"), "cat": _(CAT_SHORT.get(c, c)), "text": _kb_text(typ, key)}
                                 for typ, key, title, c in rows[:800]]})
        q = (q or "").strip()
        if q and scope != "base":
            pool = self.logs
            if scope == "all":
                arch = self._archive()
                if arch is None:
                    groups.append({"title": _("В логах: читаю архив…"), "items": [], "busy": True})
                    return groups
                known = {l["file"] for l in pool}
                pool = pool + [l for l in arch if l["file"] not in known]
            found = sorted(core.search_logs(pool, q), key=lambda l: str(l["date"]), reverse=True)[:500]
            self._kb_logs = found
            groups.append({"title": _("В логах ({0})", len(found)), "items": [
                {"id": f"klog:{n}", "title": f"{str(l['date'])[:16]}  {views.log_title(l)}",
                 "where": os.path.basename(os.path.dirname(l["file"])) if scope == "all" else (l["model"] or ""),
                 "level": views.log_level(l)} for n, l in enumerate(found)]})
        return groups

    def _archive(self):
        if self.archive is not None:
            return self.archive
        if not self.archive_busy:
            self.archive_busy = True

            def work():
                logs = []
                for f in collect_files([core.logs_root()]):
                    try:
                        logs.append(parse_log(f))
                    except Exception:
                        pass
                self.events.put(("archive_ready", logs))
            threading.Thread(target=work, daemon=True).start()
        return None

    def kb_item(self, item_id):
        typ, key = item_id.split(":", 1)
        if typ == "sensor":
            return {"parts": views.sensor_parts(key)}
        if typ == "i2c":
            return {"parts": views.i2c_parts(int(key))}
        if typ == "model":
            return {"parts": views.model_parts(key)}
        if typ == "klog":
            if int(key) >= len(self._kb_logs):
                return {"parts": [(_("Ничего не найдено. Попробуйте другое слово или код.\n"), "body")]}
            l = self._kb_logs[int(key)]
            return {"parts": views.log_parts(l), "editable": True}
        e = KB[int(key)]
        return {"parts": views.entry_parts(e, self.logs), "editable": True, "user": bool(e.get("user")),
                "entry_id": e["id"]}

    # ------------------------------------------------------------------ действия
    def open_files(self):
        fs = self._dialog("open", allow_multiple=True,
                          file_types=(_("Логи iOS") + " (*.ips;*.panic;*.log;*.txt;*.synced;*.crash)",
                                      _("Все файлы") + " (*.*)"))
        if not fs:
            return False
        return self._open(list(fs))

    def open_folder(self):
        d = self._dialog("folder", directory=core.logs_root())
        if not d:
            return False
        return self._open([d[0] if isinstance(d, (list, tuple)) else d])

    def load_paths(self, paths):
        """Открыть файлы/папки по путям (перетаскивание, тесты)."""
        return self._open(paths)

    def _inside_dev_dir(self, paths):
        """Все открываемые файлы лежат в папке подключённого телефона (значит, это его логи)."""
        folder = (self.dev or {}).get("dir")
        if not folder:
            return False
        root = os.path.normcase(os.path.abspath(folder))
        return all(os.path.normcase(os.path.abspath(p)) == root or
                   os.path.normcase(os.path.abspath(p)).startswith(root + os.sep) for p in paths)

    def _open(self, paths):
        # Логи из другой папки — другой телефон: показываем их отдельно, не смешивая с подключённым
        # (иначе вывод и PDF для клиента собрались бы из логов двух телефонов под одним серийным номером).
        if self.dev and not self._inside_dev_dir(paths) and any(collect_files(paths)):
            self.dev, self.prev_visit, self.archive = None, None, None
            self.logs.clear()
            self.known.clear()
            self.after_repair = True
        new = self._load(paths)
        unread = self._failed + [os.path.basename(l["file"]) for l in new if not _readable(l)]
        if unread and not any(_readable(l) for l in self.logs):
            # «Не удалось прочитать файл»: ни одного лога, в котором программа нашла бы панику или ошибку
            self.logs = [l for l in self.logs if _readable(l)]
            self.phone_state = "readfail"
            names = ", ".join(unread[:3]) + (f" +{len(unread) - 3}" if len(unread) > 3 else "")
            self.error_text = _("{0} — в файле нет паники или ошибки, которые программа понимает. "
                                "Проверьте, что это лог iPhone (.ips, .panic), или вставьте текст лога.", names)
            self._changed()
            return True
        if not new:
            self._notice("info", _("Новых логов не найдено."))
            return False
        self.phone_state = "result"
        return True

    def paste(self, text):
        if not (text or "").strip():
            return False
        info = parse_pasted(text)
        self.logs.insert(0, info)
        self.phone_state = "result"
        self._changed()
        return True

    def again(self):
        if self.watcher:
            self.watcher.manual.put("*")
        self.phone_state, self.dev, self.prev_visit = "wait", None, None
        self._changed()
        return True

    def toggle_after_repair(self):
        self.after_repair = not self.after_repair
        self._changed()
        return self.after_repair

    def mark_repair(self, note, erase=False):
        if not self.dev:
            return False
        self.history.add_repair(self.dev, (note or "").strip())
        if erase and self.watcher:
            self.watcher.erase.put(self.dev["udid"])
        self.after_repair = True
        self._changed()
        return True

    def erase_phone(self, all_connected=False):
        if not self.watcher or not self.dev:
            return False
        for u in (sorted(self.connected) if all_connected else [self.dev["udid"]]):
            self.watcher.erase.put(u)
        self._notice("info", _("Очищаю логи на телефоне…"))
        return True

    def connected_count(self):
        return len(self.connected)

    def open_path(self, path):
        try:
            if IS_WIN:
                os.startfile(path)
            elif IS_MAC:
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception:
            return False
        return True

    def open_url(self, url):
        import webbrowser
        webbrowser.open(url)
        return True

    def open_dir(self):
        return self.open_path((self.dev or {}).get("dir") or core.logs_root())

    def suggest_send(self, i, text):
        l = self.logs[int(i)]
        title = f"[log] {l['model'] or l['product'] or 'iPhone'}: " + (core.panic_part(l) or l["kind"])
        return self.open_url(ISSUES_URL + urllib.parse.urlencode({"title": title, "body": (text or "")[:6000]}))

    def _save_text(self, text, name):
        f = self._dialog("save", save_filename=name, file_types=(_("Текст") + " (*.txt)",))
        if not f:
            return None
        f = f[0] if isinstance(f, (list, tuple)) else f
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text)
        self._notice("ok", _("Отчёт сохранён: ") + f)
        return f

    def save_txt(self):
        name = (self.dev or {}).get("model", _("телефон"))
        return self._save_text(core.build_text_report(self._view_logs(), self.dev, self._device_lines()),
                               _("Отчёт {0} {1}.txt", name, f"{datetime.now():%Y-%m-%d}"))

    def save_pdf(self):
        if not report_pdf.available():
            self._notice("info", _("PDF недоступен (нет модуля reportlab или шрифта). Сохраню текстовый отчёт."))
            return self.save_txt()
        name = (self.dev or {}).get("model", _("телефон"))
        f = self._dialog("save", save_filename=_("Диагностика {0} {1}.pdf", name, f"{datetime.now():%Y-%m-%d}"),
                         file_types=("PDF (*.pdf)",))
        if not f:
            return None
        f = f[0] if isinstance(f, (list, tuple)) else f
        note = (self.history.get(phone_key(self.dev)) or {}).get("note", "") if self.dev else ""
        rep = self._repair() if self.after_repair else None
        try:
            report_pdf.build_pdf(f, self._view_logs(), self.dev, self._device_lines(),
                                 self.history.setting("workshop", "") or "", rep, note)
        except Exception as e:
            self._notice("error", _("Не удалось сохранить PDF:\n{0}", e))
            return None
        self._notice("ok", _("PDF сохранён: ") + f)
        self.open_path(f)
        return f

    # ------------------------------------------------------------------ настройки
    def driver_status(self):
        """Драйвер Apple: установлен и работает? (на Mac встроен в систему)"""
        return {"win": IS_WIN, "ok": winint.driver_ok()}

    def install_driver(self):
        """Открыть «Apple Devices» в Microsoft Store. Программа сама увидит драйвер, когда он установится."""
        return winint.open_driver_store()

    def set_setting(self, key, value):
        if key == "assoc":
            return winint.set_assoc(bool(value), _("Открыть в iOS Panic Reader"), _("Лог iOS"))
        if key == "autostart":
            ok = winint.set_autostart(bool(value))
            if ok and value and not self.history.setting("tray_close", False):
                self.history.set_setting("tray_close", True)     # запуск в трей без «свернуть в трей» не имеет смысла
                if getattr(self, "ensure_tray", None):
                    self.ensure_tray()
            return ok
        if key == "tray_close":
            self.history.set_setting("tray_close", bool(value))
            if value and getattr(self, "ensure_tray", None):
                self.ensure_tray()
            if not value and winint.autostart_enabled():
                winint.set_autostart(False)
            return True
        if key in ("theme", "lang", "zoom", "auto_update", "skip_version"):
            self.history.set_setting(key, value)
            if key == "lang":
                i18n.set_lang(value)
            return True
        return False

    def restart(self):
        if getattr(self, "instance", None):
            self.instance.close()          # новая копия должна стать главной, а не передать сообщение этой
        cmd = [sys.executable] if getattr(sys, "frozen", False) else \
            [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ios_panic_reader.py")]
        try:
            if IS_MAC and getattr(sys, "frozen", False):
                subprocess.Popen(["/bin/sh", "-c", f'sleep 1; open "{updater.install_target()}"'], start_new_session=True)
            elif IS_WIN:
                subprocess.Popen(cmd, creationflags=0x00000200)
            else:
                subprocess.Popen(cmd, start_new_session=True)
        except Exception:
            return False
        self._close()
        return True

    def _close(self):
        """Закрыть программу совсем (обновление, перезапуск) — не прятать в трей."""
        self.history.save()
        quit_app = getattr(self, "quit_app", None)
        if quit_app:
            threading.Timer(0.3, quit_app).start()
        elif self.window:
            threading.Timer(0.3, self.window.destroy).start()

    # ------------------------------------------------------------------ обновление (как в 3uTools)
    def check_updates(self, manual=True):
        def work():
            try:
                info = updater.check_latest()
                skip = self.history.setting("skip_version", "")
                self.history.set_setting("update_checked", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                if updater.is_newer(info["version"], updater.current_version()) and (manual or info["version"] != skip):
                    self.update_info = info
                    if os.environ.get("IOSPR_TEST_AUTOUPDATE") == "1":    # сквозной тест: «нажать» «Обновить»
                        self.start_update()
                elif manual:
                    self._notice("info", _("У вас последняя версия ({0}).", updater.current_version()))
            except Exception as e:
                if manual:
                    self._notice("error", _("Не удалось проверить обновления.\nПроверьте интернет.\n\n") +
                                 f"{e.__class__.__name__}: {e}")
            self._changed()
        threading.Thread(target=work, daemon=True).start()
        return True

    def dismiss_update(self, skip=False):
        if skip and self.update_info:
            self.history.set_setting("skip_version", self.update_info["version"])
        self.update_info = None
        self._changed()
        return True

    def start_update(self):
        if self.phone_state == "reading":
            self._notice("info", _("Сейчас снимаются логи с телефона. Обновите после того, как программа закончит."))
            return False
        reason = updater.check_writable()
        if reason:
            self._notice("error", reason)
            return False
        info = self.update_info
        path = updater.downloaded_path(self._data_dir(), info["version"])
        self._cancel = threading.Event()
        self.update_progress = {"done": 0, "total": info["asset"].get("size") or 0, "state": "downloading",
                                "version": info["version"]}

        def progress(done, total):
            self.update_progress.update(done=done, total=total)

        def work():
            try:
                updater.download(info["asset"], path, progress, cancel=self._cancel)
                if self._cancel.is_set():
                    return
                self.update_progress["state"] = "installing"
                new = updater.prepare(path, self._data_dir())
                self.history.save()
                updater.launch_installer(new, self._data_dir(), updater.current_version(), relaunch=True)
                threading.Timer(0.8, self._close).start()
            except updater.Cancelled:
                self.update_progress = None
            except Exception as e:
                if not self._cancel.is_set():
                    self.update_progress = {"state": "failed", "error": f"{e.__class__.__name__}: {e}"}
            self._changed()
        threading.Thread(target=work, daemon=True).start()
        return True

    def cancel_update(self):
        if self._cancel:
            self._cancel.set()
        self.update_progress = None
        self._changed()
        return True

    # ------------------------------------------------------------------ перенос настроек и данных
    def export_data(self, include_logs=False, path=None):
        """Сохранить настройки, историю и свои описания (и по желанию логи) в один файл .zip."""
        import backup
        if not path:
            f = self._dialog("save", save_filename=_("iOSPanicReader — перенос {0}.zip", f"{datetime.now():%Y-%m-%d}"),
                             file_types=("ZIP (*.zip)",))
            if not f:
                return None
            path = f[0] if isinstance(f, (list, tuple)) else f
        if not path.lower().endswith(".zip"):
            path += ".zip"
        self.history.save()
        try:
            s = backup.export_backup(path, bool(include_logs), updater.current_version())
        except OSError as e:
            _log_error("export", f"{e.__class__.__name__}: {e}")
            self._notice("error", _("Не удалось сохранить файл: {0}", e))
            return None
        self._notice("ok", _("Сохранено в файл: {0}", path) + "\n" +
                     _("Телефонов: {0}, своих описаний: {1}, логов: {2}.", s["phones"], s["entries"], s["logs"]))
        return {"path": path, **s}

    def import_data(self, path=None):
        """Загрузить файл переноса: данные добавляются к имеющимся, ничего не затирается."""
        import backup
        if not path:
            f = self._dialog("open", file_types=("ZIP (*.zip)",))
            if not f:
                return None
            path = f[0] if isinstance(f, (list, tuple)) else f
        old_lang, old_theme = self.history.setting("lang", ""), self.history.setting("theme", "system")
        try:
            s = backup.import_backup(path)
        except ValueError:
            self._notice("error", _("Это не файл переноса iOS Panic Reader."))
            return None
        except OSError as e:
            _log_error("import", f"{e.__class__.__name__}: {e}")
            self._notice("error", _("Не удалось загрузить файл: {0}", e))
            return None
        self.history = History()                # перечитать с диска
        self._reanalyze()
        self._notice("ok", _("Загружено: новых телефонов {0}, дополнено {1} (визитов +{2}, ремонтов +{3}), своих описаний +{4}, логов +{5}.",
                             s["phones_new"], s["phones_merged"], s["visits"], s["repairs"], s["entries"], s["logs"]))
        return {**s, "lang_changed": self.history.setting("lang", "") != old_lang,
                "theme_changed": self.history.setting("theme", "system") != old_theme}

    # ------------------------------------------------------------------ сообщить об ошибке программы
    def log_error(self, text):
        """Ошибка на странице (JavaScript) — в журнал errors.log."""
        _log_error("page", str(text)[:4000])
        return True

    def bug_report(self):
        """Текст отчёта об ошибке программы: версия, система, журналы — без личных данных."""
        import platform
        data = self._data_dir()
        lines = [f"Version: {updater.current_version()}", f"System: {platform.platform()}",
                 f"Python: {platform.python_version()}", f"Language: {i18n.LANG}",
                 f"Interface: {'web' if self.window else 'test'}", f"Phone connected: {bool(self.connected)}"]
        for name in ("errors.log", "ui-error.log", "ui.log", "update.log"):
            path = os.path.join(data, "updates", name)
            if os.path.isfile(path):
                try:
                    with open(path, encoding="utf-8", errors="replace") as f:
                        tail = f.read().splitlines()[-40:]
                    lines += ["", f"--- {name} (last {len(tail)} lines)"] + tail
                except OSError:
                    pass
        text = "\n".join(lines)
        return core.anonymize(text.replace(os.path.expanduser("~"), "~"))

    def bug_send(self, description, details):
        body = (_("Что случилось и что вы делали перед этим:") + "\n" + (description or "").strip() + "\n\n```\n" +
                (details or "")[:5000] + "\n```")
        title = "[bug] " + ((description or "").strip().splitlines() or ["ошибка в программе"])[0][:80]
        return self.open_url(ISSUES_URL + urllib.parse.urlencode({"title": title, "body": body, "labels": "bug"}))

    # ------------------------------------------------------------------ своё описание ошибки
    def entry_form(self, source=""):
        """Заготовка формы «Своё описание»: из лога (log:N, klog:N) или записи базы (entry:N)."""
        form = {"id": "", "title": "", "part": "", "cat": "Паника ядра", "symptoms": "", "cause": "", "fix": "",
                "pattern": "", "models": "", "user": False}
        typ, _sep, key = (source or "").partition(":")
        l = None
        if typ == "log" and key.isdigit() and int(key) < len(self.logs):
            l = self.logs[int(key)]
        elif typ == "klog" and key.isdigit() and int(key) < len(self._kb_logs):
            l = self._kb_logs[int(key)]
        if l:
            part = core.panic_part(l)
            form.update(title=views.log_title(l), part=part or "", pattern=core.pattern_hint(l),
                        models=l.get("model") or "", cat="Паника ядра" if l["is_panic"] else "Вылет приложения")
            if l["findings"]:
                e = l["findings"][0][0]
                form.update(symptoms=e.get("symptoms", ""), cause=e.get("cause", ""))
        elif typ == "entry" and key.isdigit() and int(key) < len(KB):
            e = KB[int(key)]
            form.update(title=e["title"], cat=e.get("cat", "Паника ядра"), symptoms=e.get("symptoms", ""),
                        cause=e.get("cause", ""), fix=e.get("fix", ""), models=e.get("models", ""),
                        part=e.get("part") or core.KB_PART.get(e["id"], ""))
            if e.get("user"):        # своя запись — редактируем её
                form.update(id=e["id"], user=True, pattern=e.get("pattern_text") or "")
        form["parts"] = [[k, v] for k, v in core.PARTS]
        form["cats"] = [[c, _(c)] for c in CATEGORIES]
        return form

    def save_entry(self, form):
        title = (form.get("title") or "").strip()
        pattern = (form.get("pattern") or "").strip()
        if not title or not pattern:
            self._notice("error", _("Заполните название и текст из лога, по которому узнавать ошибку."))
            return None
        entry = {"id": form.get("id") or "", "title": title, "cat": form.get("cat") or "Паника ядра",
                 "part": form.get("part") or "", "symptoms": form.get("symptoms", "").strip(),
                 "cause": form.get("cause", "").strip(), "fix": form.get("fix", "").strip(),
                 "models": form.get("models", "").strip(), "node": core.PART_NAMES.get(form.get("part"), _("Своя запись")),
                 "patterns": [core.text_to_pattern(pattern)], "pattern_text": pattern}
        entry_id = core.save_user_entry(entry)
        self._reanalyze()
        self._notice("ok", _("Описание сохранено. Программа будет узнавать эту ошибку в логах."))
        return entry_id

    def delete_entry(self, entry_id):
        core.delete_user_entry(entry_id)
        self._reanalyze()
        self._notice("ok", _("Своя запись удалена."))
        return True

    def send_entry(self, form):
        body = "\n".join([f"**{_('Название')}:** {form.get('title', '')}",
                          f"**{_('Деталь')}:** {core.PART_NAMES.get(form.get('part'), form.get('part', ''))}",
                          f"**{_('Модели')}:** {form.get('models', '')}",
                          f"**{_('Текст из лога')}:** `{form.get('pattern', '')}`", "",
                          f"**{_('Как ведёт себя телефон')}:** {form.get('symptoms', '')}",
                          f"**{_('Почему')}:** {form.get('cause', '')}",
                          f"**{_('Что помогло')}:** {form.get('fix', '')}"])
        return self.open_url(ISSUES_URL + urllib.parse.urlencode(
            {"title": "[база] " + (form.get("title") or "")[:90], "body": core.anonymize(body)[:6000]}))

    def _reanalyze(self):
        """После изменения своих записей — заново распознать открытые логи."""
        for l in self.logs:
            l["findings"] = []
            l["missing_sensors"] = []
            core.analyze(l)
        self._changed()

    # ------------------------------------------------------------------ для страницы: проверка шрифтов и окон
    def ping(self):
        return "pong"


def webview_available():
    """Есть ли движок для веб-окна. На Windows нужен WebView2 (Edge); на Mac — встроенный WebKit."""
    if os.environ.get("IOSPR_UI") == "classic":
        return False
    try:
        import webview  # noqa: F401
    except Exception:
        return False
    if IS_WIN:
        try:
            import winreg
            guid = r"{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
            for root, path in ((winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{guid}"),
                               (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{guid}"),
                               (winreg.HKEY_CURRENT_USER, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{guid}")):
                try:
                    with winreg.OpenKey(root, path) as k:
                        v = winreg.QueryValueEx(k, "pv")[0]
                        if v and v != "0.0.0.0":
                            return True
                except OSError:
                    continue
        except Exception:
            pass
        return False
    return IS_MAC


def _window_rect():
    """Размер и место окна: как в прошлый раз, если помещается, иначе по рабочей области экрана."""
    import screen
    h = History()
    saved = h.setting("window_web", {}) or {}
    area = None
    try:
        if IS_WIN:
            area = screen._win_area((saved.get("x", 0) + 50, saved.get("y", 0) + 10)) if saved else None
            area = area or screen._win_area()
        elif IS_MAC:
            area = screen._mac_area()
    except Exception:
        area = None
    area = area or (0, 0, 1440, 900)
    deco = (16, 40) if IS_WIN else (0, 28)
    rect = (saved["w"], saved["h"], saved["x"], saved["y"]) if {"w", "h", "x", "y"} <= set(saved) else None
    return screen.fit_main(area, 1280, 840, deco, rect, min(900, area[2]), min(600, area[3]))


def _test_hooks(ui, close):
    """Только для автотестов: какой интерфейс запустился, и закрыть окно через N секунд."""
    report = os.environ.get("IOSPR_UI_REPORT")
    if report:
        try:
            with open(report, "w", encoding="utf-8") as f:
                f.write(ui)
        except OSError:
            pass
    secs = os.environ.get("IOSPR_TEST_EXIT_AFTER")
    if secs:
        threading.Timer(float(secs), close).start()


def _ui_log():
    """Журнал запуска окна (Документы/iOSPanicReader/updates/ui.log): ошибки веб-движка — для разбора."""
    import logging
    path = os.path.join(os.path.dirname(core.logs_root()), "updates", "ui.log")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h = logging.FileHandler(path, mode="w", encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s"))
    for name in ("pywebview", "webview"):
        lg = logging.getLogger(name)
        lg.addHandler(h)
        lg.setLevel(logging.DEBUG if os.environ.get("IOSPR_UI_REPORT") else logging.INFO)
    return path


def _log_error(where, text):
    """Сбои программы — в Документы/iOSPanicReader/updates/errors.log (для «Сообщить об ошибке»)."""
    try:
        path = os.path.join(os.path.dirname(core.logs_root()), "updates", "errors.log")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.isfile(path) and os.path.getsize(path) > 200_000:      # не разрастаться
            os.replace(path, path + ".old")
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} v{updater.current_version()} [{where}] {text}\n")
    except OSError:
        pass


def js_api(backend):
    """Для страницы — только действия Backend (методы без «_»). Сам Backend со всем содержимым
    (окно, история, поток устройств) странице не отдаётся: pywebview обходит отданный объект целиком,
    и обход окна из чужого потока ломает WebView2 на Windows."""
    def make(name):
        def call(self, *args):
            try:
                return getattr(backend, name)(*args)
            except Exception:
                import traceback
                _log_error(name, traceback.format_exc())
                raise
        call.__name__ = name
        return call
    names = [n for n in dir(Backend) if not n.startswith("_") and callable(getattr(Backend, n))]
    return type("Api", (), {n: make(n) for n in names})()


def _window_bg(backend):
    """Цвет окна до загрузки страницы — как фон выбранной темы (без тёмной вспышки в светлой теме)."""
    try:
        return themes.resolve(backend.history.setting("theme", "system"))[1]["bg"]
    except Exception:
        return "#f5f5f7"


def run(args=()):
    args = list(args)
    tray_start = winint.TRAY_ARG in args                      # автозапуск с Windows: сразу в трей, без окна
    paths = [os.path.abspath(a) for a in args if a != winint.TRAY_ARG]
    # уже запущена? Передать ей файлы и показать её окно, а самой закрыться (две копии не делят телефон)
    inst = winint.Instance(os.path.dirname(core.logs_root()))
    if inst.send({"paths": paths, "show": not tray_start}):
        return
    _ui_log()
    secs = os.environ.get("IOSPR_TEST_EXIT_AFTER")
    if secs:          # автотест: если окно так и не закрылось — выйти в любом случае
        threading.Timer(float(secs) + 90, lambda: os._exit(3)).start()
    import webview
    backend = Backend()
    backend.instance = inst
    if paths:
        backend.load_paths(paths)
    winint.autostart_fix_path()
    winint.assoc_fix_path(_("Открыть в iOS Panic Reader"), _("Лог iOS"))
    w, h, x, y = _window_rect()
    win = webview.create_window(APP_TITLE, url=os.path.join(WEB_DIR, "index.html"), js_api=js_api(backend),
                                width=w, height=h, x=x, y=y, min_size=(min(900, w), min(600, h)),
                                background_color=_window_bg(backend), text_select=True, hidden=tray_start)
    backend.window = win
    ui = {"hidden": tray_start, "quit": False, "tray": None}

    def show_window():
        try:
            win.show()
            win.restore()
            ui["hidden"] = False
        except Exception:
            pass

    def quit_app():
        ui["quit"] = True
        try:
            win.destroy()
        except Exception:
            pass

    def ensure_tray():
        if ui["tray"] is None and winint.tray_available():
            ui["tray"] = winint.start_tray(os.path.join(WEB_DIR, "icon.png"), APP_TITLE, show_window, quit_app,
                                           {"open": _("Открыть iOS Panic Reader"), "quit": _("Выход")})
        return ui["tray"] is not None
    backend.ensure_tray = ensure_tray
    backend.quit_app = quit_app
    if tray_start or backend.history.setting("tray_close", False):
        ensure_tray()

    # подключили iPhone, пока окно в трее, — показать окно
    def on_device(ev):
        if ui["hidden"] and (ev[0] == "info" or (ev[0] == "state" and ev[1] in ("trust", "unlock"))):
            show_window()
    backend.events.listener = on_device
    # сообщение от второй копии: открыть файлы и показать окно
    def on_message(msg):
        paths = [p for p in msg.get("paths") or [] if isinstance(p, str)]
        if paths:
            backend.events.put(("open", paths))
        if msg.get("show", True):
            show_window()
        report = os.environ.get("IOSPR_UI_REPORT")     # автотест: первая копия получила файлы от второй
        if report:
            try:
                with open(report, "a", encoding="utf-8") as f:
                    f.write(f"\nopen:{len(paths)}")
            except OSError:
                pass
    inst.serve(on_message)

    def remember():
        try:
            backend.history.set_setting("window_web", {"w": win.width, "h": win.height, "x": win.x, "y": win.y})
        except Exception:
            pass

    def on_closing():
        remember()
        # «Сворачивать в трей при закрытии»: крестик прячет окно, программа продолжает ждать телефон
        if not ui["quit"] and backend.history.setting("tray_close", False) and ensure_tray():
            win.hide()
            ui["hidden"] = True
            return False
        return True
    win.events.closing += on_closing
    # для автотестов: отметка «открылся новый интерфейс» — когда страница действительно загрузилась
    fired = []

    def on_loaded():
        if not fired:
            fired.append(1)
            _test_hooks("web", quit_app)
    win.events.loaded += on_loaded
    if backend.history.setting("auto_update", True):
        threading.Timer(3.0, lambda: backend.check_updates(manual=False)).start()
    try:
        webview.start(gui="edgechromium" if IS_WIN else None, debug=bool(os.environ.get("IOSPR_WEBDEBUG")))
    finally:
        inst.close()
        if ui["tray"] is not None:
            try:
                ui["tray"].stop()
            except Exception:
                pass
