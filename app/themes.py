# -*- coding: utf-8 -*-
"""Цветовые темы окна. Тема выбирается до создания окна (смена — после перезапуска).

Ключи палитры:
  bg, card, bar, line, border  — фон окна, карточек, строки состояния, разделители, рамки
  text, head, muted            — текст обычный, заголовки, второстепенный
  accent                       — фирменный цвет: переключатели, значки, рамка фокуса
  blue, accent_hover, blue_bg  — цвет акцента для текста (ссылки, выбранное), заливка при наведении, светлый фон акцента
  btn                          — заливка главной кнопки и выбранной строки (если нет — как blue)
  on_accent, link_hover        — текст на акценте, ссылка при наведении
  red/orange/green(_text/_bg)  — уровни: проблема, подозрение, в порядке
  gray, gray_bg, stripe        — нейтральный, фон наведения, полоска через строку в списках
  tip_bg, tip_fg               — подсказка
"""

import subprocess
import sys

# Светлая и тёмная — тёплая палитра как в iActivator (бежевое окно, белые карточки, оранжевый акцент),
# подобрана под контраст WCAG: текст и кнопки читаются не хуже 4.5:1.
_LIGHT = dict(
    bg="#f6f4f1", card="#ffffff", bar="#efeae3", line="#ece6de", border="#e0d8ce",
    text="#211c18", head="#211c18", muted="#72675e",
    accent="#e06231", blue="#ad4a20", btn="#c4501e", accent_hover="#ad451a", blue_bg="#fcefe8", on_accent="#ffffff",
    link_hover="#8a3815",
    red="#d9382c", red_text="#c4000f", red_bg="#fdeeec",
    orange="#d97000", orange_text="#a34700", orange_bg="#fdf1e4",
    green="#1a8f4c", green_text="#1a7032", green_bg="#eaf6ee",
    gray="#8c8178", gray_bg="#f3efe9", stripe="#faf8f5", tip_bg="#211c18", tip_fg="#ffffff",
    chart="#e06231",
)

_DARK = dict(
    bg="#1a1613", card="#26211d", bar="#221d19", line="#352e28", border="#4a4038",
    text="#f3eee9", head="#ffffff", muted="#a69b90",
    accent="#f4784a", blue="#f98a5e", btn="#c4501e", accent_hover="#d65d28", blue_bg="#3a2519", on_accent="#ffffff",
    link_hover="#ffb08f",
    red="#ff6b5e", red_text="#ff7b73", red_bg="#3d201b",
    orange="#ff9f0a", orange_text="#ffb340", orange_bg="#3a2b16",
    green="#30d158", green_text="#30d158", green_bg="#1d3422",
    gray="#9a8f85", gray_bg="#2e2823", stripe="#2a241f", tip_bg="#f3eee9", tip_fg="#1a1613",
    chart="#ea6f41",
)

THEMES = {
    "light": dict(_LIGHT),
    "dark": dict(_DARK),
    "night": dict(_DARK, text="#e5e7eb", gray="#8e8e93", red_bg="#3a1f1e", orange_bg="#3a2c14", green_bg="#173a22", bg="#0b1220", card="#111a2e", bar="#0d1526", line="#1e2a44", border="#2b3a5c",
                  muted="#94a3b8", accent="#60a5fa", blue="#60a5fa", btn="#60a5fa", accent_hover="#3b82f6", blue_bg="#14244a",
                  on_accent="#0b1220", link_hover="#bfdbfe", gray_bg="#18233b", stripe="#14203a", chart="#569aee"),
    "mint": dict(_LIGHT, bg="#eef5f3", bar="#e2eeea", line="#d6e5e0", border="#c4d8d2", text="#1f2937", head="#1f2937",
                 muted="#5b6b67", gray="#7c8b87", red_bg="#fdeeee", orange_bg="#fff3e6", green_bg="#e6f5ee",
                 accent="#0f766e", blue="#0f766e", btn="#0f766e", accent_hover="#115e59", blue_bg="#ecfdf9", link_hover="#134e4a",
                 gray_bg="#eef4f2", stripe="#f6fbf9", chart="#00907a"),
    "graphite": dict(_DARK, red_bg="#3a1f1e", orange_bg="#3a2c14", green_bg="#173a22", bg="#141414", card="#1e1e1e", bar="#181818", line="#2c2c2c", border="#3d3d3d",
                     text="#f5f5f5", muted="#a3a3a3", gray="#8e8e93", accent="#f59e0b", blue="#f59e0b", btn="#f59e0b", accent_hover="#d97706", blue_bg="#2a2112",
                     on_accent="#111111", link_hover="#fcd34d", gray_bg="#262626", stripe="#222222", chart="#da8500"),
}

# chart — цвет столбиков графика: тот же оттенок, что акцент, но подобран под правила графиков
# (светлота OKLCH 0.43–0.78 на светлом фоне и 0.48–0.70 на тёмном, насыщенность не ниже 0.1, контраст с карточкой ≥ 3:1).
# Цвет заливки кнопок: если в теме не задан отдельно — как акцент
for _p in THEMES.values():
    _p.setdefault("btn", _p["blue"])
    _p.setdefault("accent", _p["blue"])      # переключатели, значки, рамка фокуса

# ---------------------------------------------------------------- токены дизайн-системы
# Окно (HTML) берёт цвета только из этих токенов: имена и значения светлой и тёмной темы — как в дизайн-системе
# iActivator (tokens.json). Остальные темы раскладываются по тем же именам из своих палитр.
# Отступления от дизайн-системы (оба — ради контраста WCAG AA):
#   on-accent в тёмной теме — тёмный (#1a1613): белый на #f4784a даёт 2.8:1;
#   залитые кнопки берут accent-ink, а не accent: белый на #e06231 даёт 3.5:1, на #b84f22 — 5.0:1.
# Дополнение к дизайн-системе: chart — цвет столбиков графиков (подобран по правилам графиков, см. выше).
DS_LIGHT = {
    "surface": "#f6f4f1", "sidebar": "#efeae3", "card": "#ffffff", "field": "#f3efe9", "line": "#ece6de",
    "ink": "#211c18", "muted": "#6e645b", "accent": "#e06231", "accent-ink": "#b84f22", "accent-soft": "#e0623114",
    "on-accent": "#ffffff", "good": "#1a8f4c", "warn": "#b26a00", "danger": "#c9372e",
    "shadow-card": "0 0.5px 1px #00000010, 0 8px 22px -8px #3a271a1f", "shadow-pop": "0 14px 44px -10px #2a1c1238",
}
DS_DARK = {
    "surface": "#1a1613", "sidebar": "#221d19", "card": "#26211d", "field": "#2e2823", "line": "#352e28",
    "ink": "#f3eee9", "muted": "#a69b90", "accent": "#f4784a", "accent-ink": "#f98a5e", "accent-soft": "#f4784a26",
    "on-accent": "#1a1613", "good": "#30d158", "warn": "#ff9f0a", "danger": "#ff6b5e",
    "shadow-card": "none", "shadow-pop": "0 16px 50px -10px #00000070",
}


def ds_tokens(key, pal=None):
    """Токены дизайн-системы для темы: {имя: значение}. В CSS они становятся --имя."""
    pal = pal or THEMES[key]
    dark = key in DARK_THEMES
    if key == "light":
        out = dict(DS_LIGHT)
    elif key == "dark":
        out = dict(DS_DARK)
    else:
        base = DS_DARK if dark else DS_LIGHT
        out = dict(base, surface=pal["bg"], sidebar=pal["bar"], card=pal["card"], field=pal["gray_bg"], line=pal["line"],
                   ink=pal["text"], muted=pal["muted"], accent=pal["accent"], **{
                       "accent-ink": pal["blue"], "accent-soft": pal["accent"] + ("26" if dark else "14"),
                       "on-accent": pal["on_accent"]},
                   good=pal["green_text"], warn=pal["orange_text"], danger=pal["red_text"])
    out["chart"] = pal["chart"]
    return out


# Названия по-русски — переводятся через i18n при показе
NAMES = {"system": "Как в системе", "light": "Светлая", "dark": "Тёмная", "night": "Синяя ночь",
         "mint": "Мятная", "graphite": "Графит"}
DARK_THEMES = {"dark", "night", "graphite"}


def system_is_dark():
    try:
        if sys.platform == "darwin":
            out = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True,
                                 text=True, timeout=3).stdout
            return "dark" in out.lower()
        if sys.platform == "win32":
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                 r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
            return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
    except Exception:
        pass
    return False


def resolve(name):
    """Ключ темы → (ключ, палитра). «system» превращается в светлую или тёмную."""
    if name == "system" or name not in THEMES:
        name = "dark" if system_is_dark() else "light"
    return name, THEMES[name]
