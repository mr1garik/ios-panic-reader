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
