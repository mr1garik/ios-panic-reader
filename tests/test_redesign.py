# -*- coding: utf-8 -*-
"""Экраны по прототипу: группировка повторов, фильтр по серьёзности, файл, который не удалось прочитать,
стили только на токенах дизайн-системы, без эмодзи."""
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

os.environ["IOSPR_LANG"] = "ru"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
WEB = os.path.join(ROOT, "app", "web")

PANIC = ("panic(cpu 4 caller 0xfffffff01b2c8a10): userspace watchdog timeout: no successful checkins from "
         "com.apple.thermalmonitord in 180 seconds\\nservice returned not alive with context : "
         "is_alive_func returned unhealthy : current menu: Missing sensor(s): mic1 prs0 \\n")


def write_logs(folder, panics=14, crashes=2, jetsam=3):
    now = datetime(2026, 12, 20, 12, 0, 0)

    def ips(name, header, body):
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(json.dumps(header) + "\n" + body)
    for k in range(panics):                       # одна и та же паника каждые 3 минуты
        t = now - timedelta(minutes=3 * k)
        stamp = t.strftime("%Y-%m-%d %H:%M:%S.00 +0300")
        ips(f"panic-full-{t:%Y-%m-%d-%H%M%S}.000.ips",
            {"bug_type": "210", "timestamp": stamp, "os_version": "iPhone OS 18.6 (22G86)"},
            '{"build":"iPhone OS 18.6 (22G86)","product":"iPhone14,5","panicString":"%s","date":"%s"}' % (PANIC, stamp))
    for k in range(crashes):
        t = now - timedelta(days=1, hours=k)
        ips(f"Telegram-{t:%Y-%m-%d-%H%M%S}.ips",
            {"app_name": "Telegram", "bug_type": "309", "timestamp": t.strftime("%Y-%m-%d %H:%M:%S.00 +0300"),
             "os_version": "iPhone OS 18.6 (22G86)", "name": "Telegram"},
            json.dumps({"procName": "Telegram", "modelCode": "iPhone14,5",
                        "exception": {"type": "EXC_BAD_ACCESS", "signal": "SIGSEGV", "codes": "0x1"}}))
    for k in range(jetsam):
        t = now - timedelta(days=2, hours=k)
        ips(f"JetsamEvent-{t:%Y-%m-%d-%H%M%S}.ips",
            {"bug_type": "298", "timestamp": t.strftime("%Y-%m-%d %H:%M:%S.00 +0300"),
             "os_version": "iPhone OS 18.6 (22G86)"}, '{"product":"iPhone14,5"}')


class TestGroupsAndFilter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.mkdtemp()
        os.environ["HOME"] = os.environ["USERPROFILE"] = cls.home
        cls.logs = tempfile.mkdtemp()
        write_logs(cls.logs)
        import webui
        cls.webui = webui
        cls.b = webui.Backend(with_device=False)
        cls.b.load_paths([cls.logs])

    def test_14_identical_panics_are_one_group(self):
        d = self.b.logs_list()
        panics = [g for g in d["groups"] if g["sev"] == "panic"]
        self.assertEqual(len(panics), 1)
        g = panics[0]
        self.assertEqual(g["n"], 14)
        self.assertEqual(len(g["ids"]), 14)
        self.assertEqual(g["level"], "red")
        self.assertIn("mic1", g["title"])
        self.assertIn("3 мин", g["freq"])            # «повторяется каждые ~3 мин · 14 раз за 39 мин»
        self.assertIn("14", g["freq"])
        self.assertEqual(len(g["dates"]), 14)

    def test_severity_filter_changes_list_and_counters(self):
        b = self.b
        all_ = b.logs_list()
        self.assertEqual(all_["counts"], {"all": 19, "panic": 14, "crash": 2, "jetsam": 3})
        self.assertEqual({g["sev"] for g in all_["groups"]}, {"panic", "crash", "jetsam"})
        for sev in ("panic", "crash", "jetsam"):
            d = b.logs_list(sev=sev)
            self.assertTrue(d["groups"])
            self.assertEqual({g["sev"] for g in d["groups"]}, {sev})
            self.assertEqual(sum(g["n"] for g in d["groups"]), all_["counts"][sev])
        # поиск пересчитывает счётчики чипов
        q = b.logs_list(q="telegram")
        self.assertEqual(q["counts"]["crash"], 2)
        self.assertEqual(q["counts"]["panic"], 0)
        self.assertEqual(b.logs_list(q="zzzz-nothing")["groups"], [])

    def test_group_detail_has_sections_raw_and_kb(self):
        g = self.b.logs_list(sev="panic")["groups"][0]
        d = self.b.log_detail(g["id"])
        self.assertEqual([s["key"] for s in d["sections"]], ["how", "why", "fix"])
        self.assertTrue(d["raw"])
        self.assertTrue(d["kb"])
        self.assertTrue(self.b.kb_item(d["kb"]["id"])["parts"])

    def test_phone_diagnosis(self):
        p = self.b.phone()
        self.assertEqual(p["state"], "result")
        g = p["diag"]
        self.assertEqual(g["counts"], {"panic": 14, "crash": 2, "jetsam": 3})
        self.assertEqual(g["problem"]["confidence"]["level"], "high")
        self.assertIn("14 из 14", g["problem"]["confidence"]["text"])
        self.assertTrue(g["problem"]["fix"])
        self.assertEqual(g["problem"]["group_n"], 14)
        self.assertEqual([c["level"] for c in g["chips"]][:3], ["red", "orange", "gray"])


class TestReadFail(unittest.TestCase):
    def test_unreadable_file(self):
        os.environ["HOME"] = os.environ["USERPROFILE"] = tempfile.mkdtemp()
        import webui
        b = webui.Backend(with_device=False)
        bad = os.path.join(tempfile.mkdtemp(), "garbage.ips")
        with open(bad, "w") as f:
            f.write("this is not a log")
        b.load_paths([bad])
        p = b.phone()
        self.assertEqual(p["state"], "readfail")
        self.assertIn("garbage.ips", p["error"])
        self.assertEqual(b.logs_list()["groups"], [])
        # потом открыли нормальный лог — показывается результат
        folder = tempfile.mkdtemp()
        write_logs(folder, panics=3, crashes=0, jetsam=0)
        b.load_paths([folder])
        self.assertEqual(b.phone()["state"], "result")


# эмодзи и пиктограммы-символы вместо линейных иконок
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")


class TestTokensOnly(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(WEB, "app.css"), encoding="utf-8") as f:
            self.css = f.read()

    def test_no_literal_colors_outside_token_block(self):
        css = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)
        root = re.search(r":root\s*\{(.*?)\}", css, re.S)
        self.assertIsNotNone(root)
        # в блоке :root — только значения токенов до загрузки темы (themes.ds_tokens)
        rest = css.replace(root.group(0), "")
        rest = re.sub(r"@font-face\s*\{.*?\}", "", rest, flags=re.S)
        found = re.findall(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(", rest)
        self.assertEqual(found, [], "цвета только через токены: var(--…)")
        for name in ("white", "black", "red", "green", "orange", "gray", "grey", "blue"):
            self.assertNotRegex(rest, rf":\s*[^;{{}}]*\b{name}\b\s*[;}}]", name)

    def test_radii_from_tokens(self):
        # радиусы карточек и кнопок — токены; числа допустимы только для мелочей (≤ 7px) и плиток прототипа
        css = re.sub(r":root\s*\{.*?\}", "", self.css, flags=re.S)
        for v in re.findall(r"border-radius:\s*([^;}]+)", css):
            for part in v.split():
                if part.endswith("px"):
                    self.assertIn(int(float(part[:-2])), (2, 3, 4, 6, 7, 12, 20, 24), v)

    def test_tokens_match_design_system(self):
        import themes
        t = themes.ds_tokens("light")
        self.assertEqual(t["accent"], "#e06231")
        self.assertEqual(t["surface"], "#f6f4f1")
        dark = themes.ds_tokens("dark")
        self.assertEqual(dark["accent"], "#f4784a")
        for key in [k for k in themes.THEMES] if hasattr(themes, "THEMES") else []:
            tk = themes.ds_tokens(key)
            for name in ("surface", "card", "ink", "muted", "accent", "accent-ink", "on-accent", "danger", "warn", "good"):
                self.assertIn(name, tk)

    def test_inter_first(self):
        self.assertRegex(self.css, r'--font:\s*"Inter"')

    def test_no_emoji_in_ui(self):
        for name in ("app.css", "app.js", "index.html"):
            with open(os.path.join(WEB, name), encoding="utf-8") as f:
                self.assertEqual(EMOJI.findall(f.read()), [], name)


class TestA11yMarkup(unittest.TestCase):
    def test_tabs_and_lists_have_roles(self):
        with open(os.path.join(WEB, "app.js"), encoding="utf-8") as f:
            js = f.read()
        with open(os.path.join(WEB, "index.html"), encoding="utf-8") as f:
            html = f.read()
        self.assertIn('role="tablist"', html)
        self.assertEqual(html.count('role="tabpanel"'), 5)
        for s in ('role="tab"', 'aria-selected', 'role="listbox"', 'role="option"', "aria-pressed", "ArrowRight", "ArrowDown"):
            self.assertIn(s, js)
        with open(os.path.join(WEB, "app.css"), encoding="utf-8") as f:
            self.assertIn(":focus-visible", f.read())


if __name__ == "__main__":
    unittest.main()
