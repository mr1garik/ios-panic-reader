# -*- coding: utf-8 -*-
"""Сторож для всех тестов: если что-то зависло, через 10 минут печатается, где стоит каждый поток,
и тесты завершаются с ошибкой, а не висят до конца времени сборки."""
import faulthandler
import sys
import unittest

faulthandler.dump_traceback_later(600, exit=True, file=sys.stderr)


class TestWatchdog(unittest.TestCase):
    def test_armed(self):
        """Сторож включён при загрузке этого файла (он идёт первым по имени)."""
