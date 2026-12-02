# -*- coding: utf-8 -*-
"""Связь с системой: драйвер Apple, автозапуск с Windows, значок в трее, один экземпляр программы.

Один экземпляр: первая копия слушает локальный порт (только 127.0.0.1, с секретным ключом из файла
в папке данных). Вторая копия (двойной клик по .ips, «Открыть в iOS Panic Reader», ярлык) передаёт ей
пути к файлам и просьбу показать окно — и сразу закрывается. Так две копии не борются за телефон.
"""

import json
import os
import secrets
import socket
import sys
import threading

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

# «Apple Devices» в Microsoft Store — драйвер и служба для подключения iPhone к Windows
STORE_APP = "ms-windows-store://pdp/?productid=9NP83LWLPZ9K"
STORE_WEB = "https://apps.microsoft.com/detail/9NP83LWLPZ9K"
USBMUX_PORT = 27015              # служба Apple Mobile Device на Windows слушает этот порт
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "iOSPanicReader"
TRAY_ARG = "--tray"


# ---------------------------------------------------------------- драйвер Apple
def driver_ok():
    """Драйвер Apple работает (на Mac он встроен в систему)."""
    if os.environ.get("IOSPR_TEST_NODRIVER"):        # автотест: как будто драйвера нет
        return False
    if not IS_WIN:
        return True
    try:
        with socket.create_connection(("127.0.0.1", USBMUX_PORT), timeout=0.4):
            return True
    except OSError:
        return False


def open_driver_store():
    """Открыть «Apple Devices» в Microsoft Store (если Store не открылся — страницу в браузере)."""
    try:
        os.startfile(STORE_APP)                      # noqa — только Windows
        return True
    except Exception:
        import webbrowser
        return webbrowser.open(STORE_WEB)


# ---------------------------------------------------------------- автозапуск с Windows
def autostart_supported():
    return IS_WIN and getattr(sys, "frozen", False)


def _run_command():
    return f'"{sys.executable}" {TRAY_ARG}'


def autostart_enabled():
    if not IS_WIN:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return bool(winreg.QueryValueEx(k, RUN_NAME)[0])
    except OSError:
        return False


def set_autostart(on):
    """Запускать вместе с Windows (сразу в трей). Только у собранной программы."""
    if not autostart_supported():
        return False
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
        if on:
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, _run_command())
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except OSError:
                pass
    return True


def autostart_fix_path():
    """После обновления или переноса программы путь в автозапуске должен вести на текущий файл."""
    if autostart_supported() and autostart_enabled():
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                cur = winreg.QueryValueEx(k, RUN_NAME)[0]
            if cur != _run_command():
                set_autostart(True)
        except OSError:
            pass


# ---------------------------------------------------------------- .ips двойным кликом и меню правой кнопки
# Те же ключи, что пишет установщик (installer/iOSPanicReader.iss), — для портативной версии и тех,
# кто обновился автоматически без повторной установки. Только для текущего пользователя (HKCU).
PROGID = "iOSPanicReader.log"
EXTS = (".ips", ".panic")


def assoc_supported():
    return IS_WIN and getattr(sys, "frozen", False)


def _assoc_keys(exe, label, type_name):
    cmd = f'"{exe}" "%1"'
    icon = f"{exe},0"
    keys = [(rf"Software\Classes\{PROGID}", "", type_name),
            (rf"Software\Classes\{PROGID}\DefaultIcon", "", icon),
            (rf"Software\Classes\{PROGID}\shell\open\command", "", cmd),
            (r"Software\Classes\SystemFileAssociations\.ips\shell\iOSPanicReader", "", label),
            (r"Software\Classes\SystemFileAssociations\.ips\shell\iOSPanicReader", "Icon", icon),
            (r"Software\Classes\SystemFileAssociations\.ips\shell\iOSPanicReader\command", "", cmd),
            (r"Software\Classes\Directory\shell\iOSPanicReader", "", label),
            (r"Software\Classes\Directory\shell\iOSPanicReader", "Icon", icon),
            (r"Software\Classes\Directory\shell\iOSPanicReader\command", "", cmd)]
    for e in EXTS:
        keys += [(rf"Software\Classes\{e}", "", PROGID), (rf"Software\Classes\{e}\OpenWithProgids", PROGID, "")]
    return keys


def assoc_enabled():
    if not IS_WIN:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{PROGID}\shell\open\command") as k:
            return bool(winreg.QueryValueEx(k, "")[0])
    except OSError:
        return False


def _notify_shell():
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)   # SHCNE_ASSOCCHANGED
    except Exception:
        pass


def set_assoc(on, label="Open in iOS Panic Reader", type_name="iOS log"):
    """Открывать .ips/.panic двойным кликом и пункт «Открыть в iOS Panic Reader» у файлов и папок."""
    if not assoc_supported():
        return False
    import winreg
    if on:
        for sub, name, value in _assoc_keys(sys.executable, label, type_name):
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, sub) as k:
                winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
    else:
        def drop(sub):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub, 0, winreg.KEY_ALL_ACCESS) as k:
                    while True:
                        try:
                            drop(sub + "\\" + winreg.EnumKey(k, 0))
                        except OSError:
                            break
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
            except OSError:
                pass
        for sub in (rf"Software\Classes\{PROGID}", r"Software\Classes\SystemFileAssociations\.ips\shell\iOSPanicReader",
                    r"Software\Classes\Directory\shell\iOSPanicReader"):
            drop(sub)
        for e in EXTS:
            for sub, name in ((rf"Software\Classes\{e}", ""), (rf"Software\Classes\{e}\OpenWithProgids", PROGID)):
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub, 0, winreg.KEY_ALL_ACCESS) as k:
                        if name or winreg.QueryValueEx(k, "")[0] == PROGID:
                            winreg.DeleteValue(k, name)
                except OSError:
                    pass
    _notify_shell()
    return True


def assoc_fix_path(label, type_name):
    """Программу перенесли или обновили портативную версию в другое место — поправить пути в реестре."""
    if assoc_supported() and assoc_enabled():
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\{PROGID}\shell\open\command") as k:
                cur = winreg.QueryValueEx(k, "")[0]
            if sys.executable.lower() not in cur.lower():
                set_assoc(True, label, type_name)
        except OSError:
            pass


# ---------------------------------------------------------------- один экземпляр
class Instance:
    """Первая копия программы принимает сообщения от следующих: {"paths": [...], "show": True}.

    Протокол: одна строка JSON {"key": <секрет из файла>, "msg": {...}} → ответ "ok". Все ожидания
    ограничены по времени: если копия упала и порт занял кто-то другой, новая копия просто запускается сама."""
    TIMEOUT = 2.0

    def __init__(self, data_dir):
        self.file = os.path.join(data_dir, "instance.json")
        self.sock = None
        self.key = None

    def send(self, msg):
        """Передать сообщение уже запущенной копии. True — передано (этой копии можно закрыться)."""
        try:
            with open(self.file, encoding="utf-8") as f:
                info = json.load(f)
            port, key = int(info["port"]), str(info["key"])
        except Exception:
            return False
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=self.TIMEOUT) as c:
                c.settimeout(self.TIMEOUT)
                c.sendall((json.dumps({"key": key, "msg": msg}, ensure_ascii=False) + "\n").encode("utf-8"))
                reply = b""
                while not reply.endswith(b"\n") and len(reply) < 16:
                    chunk = c.recv(16)
                    if not chunk:
                        break
                    reply += chunk
                return reply.strip() == b"ok"
        except Exception:
            return False

    def serve(self, handler):
        """Стать главной копией: слушать сообщения и передавать их handler(msg) в отдельном потоке."""
        import hmac
        self.key = secrets.token_hex(32)
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.bind(("127.0.0.1", 0))
            self.sock.listen(5)
        except OSError:
            self.sock = None
            return False
        os.makedirs(os.path.dirname(self.file), exist_ok=True)
        tmp = self.file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"port": self.sock.getsockname()[1], "key": self.key, "pid": os.getpid()}, f)
        os.replace(tmp, self.file)

        def one(c):
            with c:
                c.settimeout(self.TIMEOUT)
                data = b""
                while not data.endswith(b"\n") and len(data) < 1_000_000:
                    chunk = c.recv(65536)
                    if not chunk:
                        break
                    data += chunk
                req = json.loads(data.decode("utf-8"))
                if not hmac.compare_digest(str(req.get("key", "")), self.key):
                    return
                c.sendall(b"ok\n")
                msg = req.get("msg")
                handler(msg if isinstance(msg, dict) else {})

        def loop():
            while self.sock is not None:
                try:
                    c, _addr = self.sock.accept()
                except Exception:
                    if self.sock is None:
                        return
                    continue
                try:
                    one(c)
                except Exception:
                    pass
        threading.Thread(target=loop, daemon=True, name="instance").start()
        return True

    def close(self):
        sock, self.sock = self.sock, None
        try:
            if sock:
                sock.close()
            with open(self.file, encoding="utf-8") as f:
                mine = json.load(f).get("pid") == os.getpid()
            if mine:                       # удалять после закрытия: на Windows открытый файл не удаляется
                os.remove(self.file)
        except Exception:
            pass


# ---------------------------------------------------------------- значок в трее (Windows)
def tray_available():
    if not IS_WIN:
        return False
    try:
        import pystray  # noqa: F401
        from PIL import Image  # noqa: F401
        return True
    except Exception:
        return False


def start_tray(icon_path, title, on_open, on_quit, labels):
    """Значок в трее: клик — открыть окно; меню «Открыть» и «Выход». Возвращает объект значка или None."""
    if not tray_available():
        return None
    import pystray
    from PIL import Image
    try:
        image = Image.open(icon_path)
    except Exception:
        image = Image.new("RGBA", (64, 64), (29, 78, 216, 255))
    menu = pystray.Menu(pystray.MenuItem(labels["open"], lambda: on_open(), default=True),
                        pystray.MenuItem(labels["quit"], lambda: on_quit()))
    icon = pystray.Icon("iOSPanicReader", image, title, menu)
    threading.Thread(target=icon.run, daemon=True, name="tray").start()
    return icon
