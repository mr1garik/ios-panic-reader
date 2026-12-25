# -*- coding: utf-8 -*-
"""Связь с iPhone по USB через pymobiledevice3: сведения об устройстве и снятие логов.
Поддерживает и старые (синхронные), и новые (асинхронные) версии pymobiledevice3.

Поток DeviceWatcher кладёт события в очередь:
  ("state", код, текст)  — код: nodriver | wait | trust | unlock | denied | error
  ("info", dev)          — телефон прочитан, начинается снятие логов
  ("pulled", dev)        — логи сняты, dev["dir"] — папка с логами
  ("disconnected", serial)
  ("erased", [serial…], [(serial, причина)…]) — итог очистки логов на телефонах
  ("log", текст)
"""

import asyncio
import inspect
import os
import queue
import re
import threading
import time

from core import logs_root
from i18n import _
from knowledge_base import PRODUCTS


async def _ma(x):
    return await x if inspect.isawaitable(x) else x


def device_support():
    try:
        import pymobiledevice3  # noqa: F401
        return True
    except ImportError:
        return False


async def _list_usb_serials():
    from pymobiledevice3 import usbmux
    devs = await _ma(usbmux.list_devices())
    return [d.serial for d in devs if getattr(d, "connection_type", "USB") == "USB"]


async def _read_battery(lockdown, dev):
    try:
        from pymobiledevice3.services.diagnostics import DiagnosticsService
        bat = await _ma(DiagnosticsService(lockdown).get_battery()) or {}
    except Exception:
        return
    design = bat.get("DesignCapacity")
    full = bat.get("AppleRawMaxCapacity") or bat.get("NominalChargeCapacity")
    if design and full:
        dev["battery_health"] = round(full * 100 / design)
        dev["battery_mah"] = f"{full}/{design} mAh"
    dev["battery_cycles"] = bat.get("CycleCount")
    if bat.get("Temperature") is not None:
        dev["battery_temp"] = bat["Temperature"] / 100
    dev["battery_charge"] = bat.get("CurrentCapacity")
    dev["battery_serial"] = bat.get("Serial") or (bat.get("BatteryData") or {}).get("Serial")


def _count_new(folder, since):
    """Сколько файлов в папке записано после момента since (для счётчика «37 из 52»)."""
    n = 0
    for root, _dirs, files in os.walk(folder):
        for f in files:
            try:
                if os.path.getmtime(os.path.join(root, f)) >= since:
                    n += 1
            except OSError:
                pass
    return n


async def _device_job(serial, out_root, on_info, on_progress=None):
    from pymobiledevice3.lockdown import create_using_usbmux
    from pymobiledevice3.services.crash_reports import CrashReportsManager

    lockdown = await _ma(create_using_usbmux(serial=serial))
    v = getattr(lockdown, "all_values", {}) or {}
    product = v.get("ProductType", "")
    dev = {
        "udid": serial,
        "name": v.get("DeviceName", "") or "iPhone",
        "product": product,
        "model": PRODUCTS.get(product, product or "iPhone"),
        "ios": v.get("ProductVersion", ""),
        "build": v.get("BuildVersion", ""),
        "serial": v.get("SerialNumber", ""),
        "imei": v.get("InternationalMobileEquipmentIdentity", ""),
        "is_iphone": v.get("DeviceClass", "iPhone") == "iPhone",
        "baseband": v.get("BasebandVersion", ""),
        "hw_model": v.get("HardwareModel", ""),
        "wifi_mac": v.get("WiFiAddress", ""),
        "bt_mac": v.get("BluetoothAddress", ""),
    }
    await _read_battery(lockdown, dev)
    on_info(dev)

    safe = re.sub(r'[\\/:*?"<>|]+', "_", f'{dev["model"]}_{dev["serial"] or serial}')
    out_dir = os.path.join(out_root, safe)
    os.makedirs(out_dir, exist_ok=True)
    dev["dir"] = out_dir

    crm = CrashReportsManager(lockdown)
    try:
        await _ma(crm.flush())  # переносит свежие логи в папку CrashReports
    except Exception:
        pass
    # Сколько логов на телефоне — чтобы показать «Снимаю логи… 37 из 52». Если узнать не удалось,
    # окно показывает просто «Снимаю логи…».
    total = None
    try:
        names = await _ma(crm.ls("/", -1))
        total = len([n for n in names if os.path.splitext(str(n))[1]]) or None
    except Exception:
        total = None
    stop = threading.Event()
    started = time.time() - 1

    def watch():
        while not stop.wait(0.5):
            if on_progress:
                on_progress(_count_new(out_dir, started), total)
    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    try:
        try:
            await _ma(crm.pull(out_dir, erase=False, progress_bar=False))
        except TypeError:
            await _ma(crm.pull(out_dir, erase=False))
    finally:
        stop.set()
    try:
        await _ma(lockdown.close())
    except Exception:
        pass
    return dev


async def _erase_job(serial):
    from pymobiledevice3.lockdown import create_using_usbmux
    from pymobiledevice3.services.crash_reports import CrashReportsManager

    lockdown = await _ma(create_using_usbmux(serial=serial))
    await _ma(CrashReportsManager(lockdown).clear())
    try:
        await _ma(lockdown.close())
    except Exception:
        pass


class DeviceWatcher(threading.Thread):
    """Следит за подключением iPhone и сам снимает логи."""

    def __init__(self, events):
        super().__init__(daemon=True)
        self.events = events
        self.done = set()      # серийники, с которых уже сняли логи (или не смогли — чтобы не повторять)
        self.pulled = set()    # серийники, с которых логи действительно скопированы
        self.manual = queue.Queue()
        self.erase = queue.Queue()     # серийники (udid), на которых стереть логи
        self._last_state = None

    def state(self, code, text):
        if self._last_state != (code, text):
            self._last_state = (code, text)
            self.events.put(("state", code, text))

    def run(self):
        present = set()
        while True:
            try:
                serials = set(asyncio.run(_list_usb_serials()))
            except Exception as e:
                self.state("nodriver", e.__class__.__name__)
                time.sleep(4)
                continue

            for s in present - serials:
                self.events.put(("disconnected", s))
                self.done.discard(s)
                self.pulled.discard(s)
                self._last_state = None
            present = serials
            if not serials:
                self.state("wait", "")

            batch = []
            while not self.erase.empty():
                batch.append(self.erase.get())
            if batch:
                ok, failed = [], []
                for s in batch:
                    if s not in self.pulled:      # стираем только то, что уже скопировано на компьютер
                        failed.append((s, _("логи с этого телефона ещё не скопированы")))
                    elif s not in serials:
                        failed.append((s, _("телефон отключён")))
                    else:
                        try:
                            asyncio.run(_erase_job(s))
                            ok.append(s)
                        except Exception as e:
                            failed.append((s, f"{e.__class__.__name__}: {e}"))
                self.events.put(("erased", ok, failed))

            again = set()
            while not self.manual.empty():
                again.add(self.manual.get())
            for s in serials:
                if s in again or "*" in again or s not in self.done:
                    self.process(s)
            time.sleep(2)

    def process(self, serial):
        try:
            dev = asyncio.run(_device_job(serial, logs_root(),
                                          lambda d: self.events.put(("info", d)),
                                          lambda done, total: self.events.put(("progress", done, total))))
            self.done.add(serial)
            self.pulled.add(serial)
            self._last_state = None
            self.events.put(("pulled", dev))
        except Exception as e:
            name = e.__class__.__name__
            if "PairingDialog" in name or "NotPaired" in name or "NotTrusted" in name:
                self.state("trust", "")
            elif "PasswordRequired" in name:
                self.state("unlock", "")
            elif "UserDenied" in name:
                self.state("denied", "")
                self.done.add(serial)
            else:
                self.events.put(("log", f"{name}: {e}"))
                self.state("error", f"{name}: {e}")
                self.done.add(serial)
