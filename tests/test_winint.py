# -*- coding: utf-8 -*-
"""Связь с системой: одна копия программы, файлы от второй копии, драйвер, автозапуск и .ips (на Windows)."""
import os
import shutil
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))

import winint  # noqa: E402


class TestInstance(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="iospr-inst-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_second_copy_hands_files_to_first(self):
        first = winint.Instance(self.dir)
        self.assertFalse(first.send({"paths": []}), "никто не запущен — передавать некому")
        got, done = [], threading.Event()
        self.assertTrue(first.serve(lambda m: (got.append(m), done.set())))
        second = winint.Instance(self.dir)
        self.assertTrue(second.send({"paths": ["C:/логи/panic-full.ips"], "show": True}))
        self.assertTrue(done.wait(5))
        self.assertEqual(got[0]["paths"], ["C:/логи/panic-full.ips"])
        first.close()
        self.assertFalse(os.path.exists(first.file))
        self.assertFalse(winint.Instance(self.dir).send({"show": True}), "после выхода копии сообщения не принимаются")

    def test_stale_or_foreign_file_is_ignored(self):
        """Программа упала и оставила файл; или ключ чужой — новая копия запускается сама, а не зависает."""
        import json
        import socket
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)                                   # «чужая» программа на порту: молчит
        with open(os.path.join(self.dir, "instance.json"), "w", encoding="utf-8") as f:
            json.dump({"port": srv.getsockname()[1], "key": "00" * 32, "pid": 1}, f)
        try:
            self.assertFalse(winint.Instance(self.dir).send({"show": True}))
        finally:
            srv.close()
        with open(os.path.join(self.dir, "instance.json"), "w", encoding="utf-8") as f:
            f.write("мусор")
        self.assertFalse(winint.Instance(self.dir).send({"show": True}))


class TestBackendOpenFromOtherCopy(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="iospr-open-")
        self._env = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}
        os.environ["HOME"] = os.environ["USERPROFILE"] = self.home

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.home, ignore_errors=True)

    def test_open_event_shows_result_and_phone_screen(self):
        import webui
        b = webui.Backend(with_device=False)
        heard = []
        b.events.listener = heard.append
        sample = os.path.join(ROOT, "tests", "samples", "panic-full-old-sep.ips")
        b.events.put(("open", [sample]))
        self.assertEqual(heard[0][0], "open", "событие сразу слышно (показать окно из трея)")
        p = b.poll()
        self.assertEqual(p["goto"], "phone")
        self.assertEqual(p["state"], "result")
        self.assertIsNone(b.poll()["goto"])
        info = b.app_info()["win"]
        self.assertEqual(info["on"], sys.platform == "win32")
        self.assertTrue(b.driver_status()["ok"] or sys.platform == "win32")


@unittest.skipUnless(sys.platform == "win32", "реестр — только на Windows")
class TestWindowsRegistry(unittest.TestCase):
    """Автозапуск и .ips: пишется в реестр текущего пользователя и полностью убирается."""

    def setUp(self):
        self._frozen, self._exe = getattr(sys, "frozen", None), sys.executable
        sys.frozen = True
        sys.executable = r"C:\Тест iOSPR\iOSPanicReader.exe"

    def tearDown(self):
        winint.set_autostart(False)
        winint.set_assoc(False)
        if self._frozen is None:
            del sys.frozen
        else:
            sys.frozen = self._frozen
        sys.executable = self._exe

    def test_autostart(self):
        self.assertTrue(winint.set_autostart(True))
        self.assertTrue(winint.autostart_enabled())
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, winint.RUN_KEY) as k:
            self.assertEqual(winreg.QueryValueEx(k, winint.RUN_NAME)[0], f'"{sys.executable}" --tray')
        winint.set_autostart(False)
        self.assertFalse(winint.autostart_enabled())

    def test_ips_double_click_and_menu(self):
        import winreg
        self.assertTrue(winint.set_assoc(True, "Открыть в iOS Panic Reader", "Лог iOS"))
        self.assertTrue(winint.assoc_enabled())
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\.ips") as k:
            self.assertEqual(winreg.QueryValueEx(k, "")[0], winint.PROGID)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\SystemFileAssociations\.ips\shell\iOSPanicReader\command") as k:
            self.assertEqual(winreg.QueryValueEx(k, "")[0], f'"{sys.executable}" "%1"')
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\Directory\shell\iOSPanicReader") as k:
            self.assertEqual(winreg.QueryValueEx(k, "")[0], "Открыть в iOS Panic Reader")
        winint.set_assoc(False)
        self.assertFalse(winint.assoc_enabled())
        for sub in (r"Software\Classes\Directory\shell\iOSPanicReader", r"Software\Classes\iOSPanicReader.log"):
            with self.assertRaises(OSError):
                winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub)


if __name__ == "__main__":
    unittest.main()
