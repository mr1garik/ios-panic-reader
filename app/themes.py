# -*- coding: utf-8 -*-
"""Цветовые темы окна. Тема выбирается до создания окна (смена — после перезапуска).

Ключи палитры:
  bg, card, bar, line, border  — фон окна, карточек, строки состояния, разделители, рамки
  text, head, muted            — текст обычный, заголовки, второстепенный
  blue, accent_hover, blue_bg  — акцент (ссылки, значки, выбранное), заливка при наведении, светлый фон акцента
  btn                          — заливка главной кнопки и выбранной строки (если нет — как blue)
  on_accent, link_hover        — текст на акценте, ссылка при наведении
  red/orange/green(_text/_bg)  — уровни: проблема, подозрение, в порядке
  gray, gray_bg, stripe        — нейтральный, фон наведения, полоска через строку в списках
  tip_bg, tip_fg               — подсказка
"""

import subprocess
import sys

# Светлая и тёмная — палитра macOS (как в «Системных настройках» и Finder), подобрана под контраст WCAG
_LIGHT = dict(
    bg="#f5f5f7", card="#ffffff", bar="#f0f0f3", line="#e5e5ea", border="#d2d2d7",
    text="#1d1d1f", head="#1d1d1f", muted="#636366",
    blue="#0066cc", btn="#0068d6", accent_hover="#0058b8", blue_bg="#e8f1fc", on_accent="#ffffff", link_hover="#004f9e",
    red="#e8342b", red_text="#c4000f", red_bg="#fdeeee",
    orange="#d97000", orange_text="#a34700", orange_bg="#fff3e6",
    green="#2a9d4b", green_text="#1a7032", green_bg="#e9f7ee",
    gray="#8e8e93", gray_bg="#ebebef", stripe="#fafafc", tip_bg="#1d1d1f", tip_fg="#ffffff",
)

_DARK = dict(
    bg="#1e1e1e", card="#2c2c2e", bar="#262628", line="#3a3a3c", border="#48484a",
    text="#f5f5f7", head="#ffffff", muted="#a8a8ad",
    blue="#4da3ff", btn="#0a68c8", accent_hover="#0a5bb0", blue_bg="#1c2d44", on_accent="#ffffff", link_hover="#9ccaff",
    red="#ff453a", red_text="#ff7b73", red_bg="#3a1f1e",
    orange="#ff9f0a", orange_text="#ffb340", orange_bg="#3a2c14",
    green="#30d158", green_text="#30d158", green_bg="#173a22",
    gray="#8e8e93", gray_bg="#363638", stripe="#313133", tip_bg="#f5f5f7", tip_fg="#1d1d1f",
)

_NEON = dict(
    bg="#0a0f24", card="#121a38", bar="#0d1430", line="#232d5c", border="#34407e",
    text="#e6e9ff", head="#ffffff", muted="#a3acd6",
    blue="#5b8cff", accent_hover="#7aa2ff", blue_bg="#17224d", on_accent="#0a0f24", link_hover="#a9c1ff",
    red="#ff5d7a", red_text="#ff8fa3", red_bg="#2a1330",
    orange="#ffa94d", orange_text="#ffc078", orange_bg="#2a2015",
    green="#3ddc97", green_text="#6ee7b7", green_bg="#0f2a24",
    gray="#7c86b8", gray_bg="#1a2247", stripe="#141c3e", tip_bg="#e6e9ff", tip_fg="#0a0f24",
    accent2="#b56bff",
)

THEMES = {
    "neon": dict(_NEON),
    "light": dict(_LIGHT),
    "dark": dict(_DARK),
    "night": dict(_DARK, bg="#0b1220", card="#111a2e", bar="#0d1526", line="#1e2a44", border="#2b3a5c",
                  muted="#94a3b8", blue="#60a5fa", btn="#60a5fa", accent_hover="#3b82f6", blue_bg="#14244a",
                  on_accent="#0b1220", link_hover="#bfdbfe", gray_bg="#18233b", stripe="#14203a"),
    "mint": dict(_LIGHT, bg="#eef5f3", bar="#f5faf8", line="#dce9e5", border="#c4d8d2",
                 blue="#0f766e", btn="#0f766e", accent_hover="#115e59", blue_bg="#ecfdf9", link_hover="#134e4a",
                 gray_bg="#eef4f2", stripe="#f6fbf9"),
    "graphite": dict(_DARK, bg="#141414", card="#1e1e1e", bar="#181818", line="#2c2c2c", border="#3d3d3d",
                     muted="#a3a3a3", blue="#f59e0b", btn="#f59e0b", accent_hover="#d97706", blue_bg="#2a2112",
                     on_accent="#111111", link_hover="#fcd34d", gray_bg="#262626", stripe="#222222"),
}

# Цвет заливки кнопок: если в теме не задан отдельно — как акцент
for _p in THEMES.values():
    _p.setdefault("btn", _p["blue"])

# Названия по-русски — переводятся через i18n при показе
NAMES = {"system": "Как в системе", "neon": "Неон", "light": "Светлая", "dark": "Тёмная", "night": "Синяя ночь",
         "mint": "Мятная", "graphite": "Графит"}
DARK_THEMES = {"neon", "dark", "night", "graphite"}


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
