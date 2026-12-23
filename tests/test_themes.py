# -*- coding: utf-8 -*-
"""Читаемость во всех темах: контраст текста к фону по WCAG (4.5 для текста, 3 для значков)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))

import themes  # noqa: E402


def lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


class TestContrast(unittest.TestCase):
    def test_text_on_backgrounds(self):
        for name, p in themes.THEMES.items():
            for fg in ("text", "head", "muted", "blue", "red_text", "orange_text", "green_text"):
                for bg in ("bg", "card", "bar", "gray_bg", "stripe"):
                    with self.subTest(theme=name, fg=fg, bg=bg):
                        self.assertGreaterEqual(contrast(p[fg], p[bg]), 4.5)

    def test_level_cards_and_buttons(self):
        for name, p in themes.THEMES.items():
            for lvl in ("red", "orange", "green"):
                with self.subTest(theme=name, level=lvl):
                    self.assertGreaterEqual(contrast(p[lvl + "_text"], p[lvl + "_bg"]), 4.5)
            with self.subTest(theme=name, what="кнопка"):
                self.assertGreaterEqual(contrast(p["on_accent"], p["btn"]), 4.5)
                self.assertGreaterEqual(contrast(p["tip_fg"], p["tip_bg"]), 4.5)

    def test_icons(self):
        for name, p in themes.THEMES.items():
            for fg in ("gray", "red", "orange", "green"):
                with self.subTest(theme=name, fg=fg):
                    self.assertGreaterEqual(contrast(p[fg], p["card"]), 3.0)

    def test_chart_bars(self):
        # Столбики графика: заметны на карточке (≥ 3:1), не слишком светлые и не серые —
        # светлота OKLCH 0.43–0.78 на светлой теме и 0.48–0.70 на тёмной, насыщенность ≥ 0.1.
        for name, p in themes.THEMES.items():
            with self.subTest(theme=name):
                L, C = oklch(p["chart"])
                lo, hi = (0.48, 0.70) if name in themes.DARK_THEMES else (0.43, 0.78)
                self.assertGreaterEqual(contrast(p["chart"], p["card"]), 3.0)
                self.assertTrue(lo <= L <= hi, f"светлота {L:.3f}")
                self.assertGreaterEqual(C, 0.1)


def oklch(h):
    """Светлота и насыщенность цвета в OKLCH."""
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(int(h[i:i + 2], 16)) for i in (1, 3, 5))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, (a * a + bb * bb) ** 0.5


if __name__ == "__main__":
    unittest.main()
