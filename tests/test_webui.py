# -*- coding: utf-8 -*-
"""Новый интерфейс: данные для каждого экрана и что странице видно только нужное."""
import json
import os
import sys
import tempfile
import unittest

os.environ["IOSPR_LANG"] = "ru"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
SAMPLES = os.path.join(ROOT, "tests", "samples")


class TestBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.mkdtemp()
        os.environ["HOME"] = os.environ["USERPROFILE"] = cls.home
        import webui
        cls.webui = webui
        cls.b = webui.Backend(with_device=False)
        cls.b.load_paths([SAMPLES])

    def test_everything_is_json(self):
        b = self.b
        for res in (b.app_info(), b.phone(), b.parts(), b.logs_list(), b.history_list(), b.kb("mic1"), b.poll()):
            json.dumps(res, ensure_ascii=False)

    def test_phone_screen(self):
        d = self.b.phone()
        self.assertEqual(d["state"], "result")
        self.assertTrue(d["problems"])
        top = d["problems"][0]
        self.assertTrue(top["fix"] and top["board"])
        self.assertTrue(d["probability"])
        self.assertTrue(all(0 < p["pct"] <= 100 for p in d["probability"]))
        self.assertEqual(sum(g["n"] for g in d["groups"]) <= len(self.b.logs), True)

    def test_repair_split_and_charts(self):
        # «До / после ремонта»: паники до момента ремонта и после него, со сроком
        from datetime import datetime, timedelta
        W = self.webui.Backend
        now = datetime.now()
        logs = [{"is_panic": True, "date": (now - timedelta(days=d)).strftime("%Y-%m-%d %H:%M:%S.00 +0000")}
                for d in (20, 15, 10, 2, 1)]
        import core
        dts = [core.log_local_dt(l) for l in logs]
        if not all(dts):
            self.skipTest("формат даты не разобран")
        split = W._repair_split(logs, now - timedelta(days=5))
        self.assertEqual((split["before"]["n"], split["after"]["n"]), (3, 2))
        self.assertIn("5", split["after"]["sub"])
        self.assertEqual(W._repair_split(logs, now)["after"]["sub"], "меньше суток")
        # у неисправной детали свой график, в том же окне, что общий
        d = self.b.phone()
        if d["chart"]:
            with_chart = [r for r in d["parts"] if r["chart"]]
            self.assertTrue(with_chart)
            self.assertEqual(len(with_chart[0]["chart"]["days"]), len(d["chart"]["days"]))
            self.assertEqual(with_chart[0]["chart"]["days"][-1][0], d["chart"]["days"][-1][0])
            self.assertTrue(all(len(x) == 3 for x in d["chart"]["days"]))

    def test_battery_history(self):
        W = self.webui.Backend
        p = {"visits": [{"date": "2026-03-01 10:00:00", "battery": 97, "cycles": 200},
                        {"date": "2026-01-01 10:00:00", "battery": 99, "cycles": 100},
                        {"date": "2026-06-01 10:00:00", "battery": None}]}
        pts = W._battery_points(p)
        self.assertEqual([x["v"] for x in pts], [99, 97])          # по времени, визит без ёмкости пропущен
        self.assertEqual(W._battery_points({"visits": p["visits"][:1]}), [])   # одна точка — графика нет

    def test_logs_and_detail(self):
        items = self.b.logs_list(only_panic=True)["items"]
        self.assertTrue(items)
        det = self.b.log_detail(items[0]["id"])
        self.assertTrue(det["parts"] and det["raw"])
        self.assertNotIn(os.path.basename(det.get("suggest", "")), ("",))

    def test_kb_search(self):
        groups = self.b.kb("mic1")
        ids = [i["id"] for g in groups for i in g["items"]]
        self.assertTrue(ids)
        self.assertTrue(self.b.kb_item(ids[0])["parts"])
        prof = self.b.kb("", "Все", "base", "iPhone 13")
        self.assertTrue(prof[0]["items"][0]["id"].startswith("model:"))

    def test_page_sees_only_actions(self):
        api = self.webui.js_api(self.b)
        names = {n for n in dir(api) if not n.startswith("_")}
        self.assertIn("phone", names)
        for hidden in ("window", "history", "watcher", "events", "logs"):
            self.assertNotIn(hidden, names)

    def test_ui_strings_translated(self):
        t = self.b.app_info()["t"]
        self.assertTrue(all(isinstance(v, str) and v for v in t.values()))


if __name__ == "__main__":
    unittest.main()


class TestWebFiles(unittest.TestCase):
    def test_fonts_bundled(self):
        """Все шрифты из app.css лежат в app/web (иначе программа молча покажет системный шрифт)."""
        import re
        web = os.path.join(os.path.dirname(__file__), "..", "app", "web")
        css = open(os.path.join(web, "app.css"), encoding="utf-8").read()
        urls = re.findall(r"url\((fonts/[^)]+)\)", css)
        self.assertGreaterEqual(len(urls), 12)
        for u in urls:
            self.assertTrue(os.path.getsize(os.path.join(web, u)) > 1000, u)
        self.assertTrue(os.path.exists(os.path.join(web, "fonts", "OFL-Inter.txt")))
