<div align="center">

<img src="assets/icon.png" width="128" alt="">

# iOS Panic Reader

**Подключили iPhone — программа сама сняла логи и сказала, какая деталь виновата.**

[![Последняя версия](https://img.shields.io/github/v/release/mr1garik/ios-panic-reader?label=версия&color=c4501e)](https://github.com/mr1garik/ios-panic-reader/releases/latest)
[![Скачивания](https://img.shields.io/github/downloads/mr1garik/ios-panic-reader/total?label=скачиваний&color=16a34a)](https://github.com/mr1garik/ios-panic-reader/releases)
![Windows · macOS](https://img.shields.io/badge/Windows%20·%20macOS-111827)
![RU · EN · UK](https://img.shields.io/badge/RU%20·%20EN%20·%20UK-6b7280)
[![MIT license](https://img.shields.io/github/license/mr1garik/ios-panic-reader?color=6b7280)](LICENSE)

[English](README.md) · [Українська](README.uk.md) · **Русский**

<a href="https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-Setup.exe"><img src="https://img.shields.io/badge/Скачать_для_Windows-c4501e?style=for-the-badge&logo=windows&logoColor=white" alt="Скачать для Windows"></a>
<a href="https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-macOS.zip"><img src="https://img.shields.io/badge/Скачать_для_Mac-111827?style=for-the-badge&logo=apple&logoColor=white" alt="Скачать для Mac"></a>

<br><br>

<img src="docs/screenshots/ru/demo.gif" width="860" alt="Подключение iPhone, снятие логов и результат диагностики">

</div>

---

## Что умеет

|  |  |
|---|---|
| 🔌 **Сама снимает логи** | Подключили кабелем, нажали «Доверять» на телефоне — программа забирает все логи сбоев, показывает модель, iOS, IMEI, износ аккумулятора и циклы. |
| 🩺 **Говорит, что сломалось** | Не «паника thermalmonitord», а «**Шлейф зарядки** — телефон не видит нижний микрофон и барометр». С объяснением: как ведёт себя телефон, почему и что делать. |
| 📊 **Все детали сразу** | Три колонки, как Почта на Mac: сначала неисправные детали с числом паник, потом исправные; клик по детали — как ведёт себя, почему, чек-лист и подтверждающие логи. Паники по дням — видно, когда начались проблемы. |
| 🧭 **Где искать на плате** | У каждой проблемы — зона телефона на схеме и что проверить. Исходный лог с подсветкой найденных строк. |
| 🔧 **До и после ремонта** | «Отметить ремонт» — дальше считаются только новые сбои: «После ремонта паник нет ✓». |
| 🗂 **История телефонов** | Каждый подключённый телефон с визитами, ремонтами и заметками. Вернулся клиент — видно, что было в прошлый раз. |
| 📄 **PDF для клиента** | Отчёт с выводом, состоянием деталей и названием вашей мастерской. |
| 🔎 **Поиск по ошибкам** | Код (4013), датчик (mic1), шина (i2c3), слово или строка из паники — по базе и по всем логам. Можно вставить текст паники с телефона и сразу получить разбор. |
| 🌍 **Три языка, автообновление** | Русский, English, Українська. Как в 3uTools: при запуске — окно «Доступна новая версия» со списком изменений, «Обновить сейчас» — загрузка с прогрессом и перезапуск. Данные не трогаются. |
| 📱 **По моделям** | Выберите модель (или она подставится с подключённого телефона) — разъём, Face ID / Touch ID, eSIM, какие детали сериализованы, где стоят датчики, шины I2C и ошибки, характерные именно для неё. |
| ✍️ **Свои описания** | «Добавить своё описание» у любого лога: что помогло. Программа сразу начнёт узнавать такую панику; можно отправить в общую базу. |
| 🐞 **Сообщить об ошибке** | Одна кнопка — версия, система и журналы ошибок без личных данных, заявкой на GitHub. |
| 🤝 **Пополнение базы** | «Предложить для базы» у любого лога: программа убирает серийный номер, IMEI, UDID и пути, показывает, что будет отправлено, и открывает заявку на GitHub. |

## Скриншоты

<table>
<tr>
<td width="50%"><img src="docs/screenshots/ru/4_result.png" alt=""><br><sub><b>Результат</b> — найденные проблемы от самой важной, с объяснением и шагами</sub></td>
<td width="50%"><img src="docs/screenshots/ru/5_result_chart.png" alt=""><br><sub><b>График паник по дням</b> и что ещё нашлось в логах</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/ru/7_parts.png" alt=""><br><sub><b>Детали</b> — что с каждой деталью и какие сбои в логах</sub></td>
<td><img src="docs/screenshots/ru/6_logs.png" alt=""><br><sub><b>Логи этой детали</b> — расшифровка каждой паники</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/ru/11_after_repair.png" alt=""><br><sub><b>После ремонта</b> — учитываются только новые сбои</sub></td>
<td><img src="docs/screenshots/ru/8_history.png" alt=""><br><sub><b>История</b> — телефоны, визиты, ремонты, заметки</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/ru/9_search.png" alt=""><br><sub><b>Поиск</b> по базе ошибок и по всем логам</sub></td>
<td><img src="docs/screenshots/ru/12_pdf.png" alt=""><br><sub><b>PDF-отчёт</b> для клиента</sub></td>
</tr>
</table>

<sub>Скриншоты сняты на демонстрационных данных.</sub>

## Установка

### Windows 10 / 11
1. Скачайте **установщик** [`iOSPanicReader-Setup.exe`](https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-Setup.exe) — ярлык в «Пуске», удаление через «Параметры → Приложения», права администратора не нужны. Или **портативную** версию [`iOSPanicReader.exe`](https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader.exe) — запускается из любой папки без установки.
2. Установите **Apple Devices** из Microsoft Store (или iTunes) — это драйвер iPhone.
3. Если Windows покажет «Windows защитила ваш компьютер» — «Подробнее» → «Выполнить в любом случае» (программа не подписана).

### Mac (M1 и новее)
1. Скачайте [`iOSPanicReader-macOS.zip`](https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-macOS.zip), распакуйте, перенесите `iOSPanicReader.app` в «Программы».
2. Первый запуск: **правый клик → «Открыть» → «Открыть»** (программа не подписана Apple).
3. Если macOS пишет, что приложение «повреждено»:
   ```bash
   xattr -dr com.apple.quarantine /Applications/iOSPanicReader.app
   ```

Драйвер на Mac не нужен — он встроен в систему. На Mac с Intel запускайте из исходников (`scripts/start.command`).

## Как пользоваться

1. Запустите программу и подключите iPhone кабелем.
2. Разблокируйте телефон и нажмите **«Доверять»**.
3. Через несколько секунд — результат: что с телефоном и что делать.

Логи можно открыть и без телефона: **«Открыть файл лога…»** (файлы `panic-full-*.ips` с телефона:
Настройки → Конфиденциальность и безопасность → Аналитика и улучшения → Данные аналитики).

## Ваши данные

Всё хранится у вас на компьютере в `Документы/iOSPanicReader`: логи, история телефонов, заметки,
название мастерской. Программа ничего никуда не отправляет — в интернет она ходит только за
обновлениями на GitHub. При обновлении данные не трогаются, а копия истории сохраняется в `backups/`.

## Какие паники узнаёт

Типичные строки из `panic-full-*.ips` и во что их превращает программа:

| Строка в логе паники | На что обычно указывает |
|---|---|
| `userspace watchdog timeout: no successful checkins from com.apple.thermalmonitord` | Перезагрузка каждые 3 минуты: не виден датчик или микрофон — смотрите строку `Missing sensor(s)` |
| `Missing sensor(s): mic1 prs0` | Шлейф зарядки (нижний микрофон, барометр) на большинстве моделей |
| `Missing sensor(s): TG0B TG0V` | Аккумулятор или его разъём |
| `SEP Panic` | Secure Enclave: Face ID / Touch ID, плата |
| `AOP PANIC` | Always-On Processor: датчики движения и приближения, кнопки |
| `SMC PANIC` / `AppleSMC` | Контроллер питания и датчиков |
| `AppleBCMWLAN` / `apcie … link down` | Модуль Wi-Fi или связь с модемом |
| `ANS2` / `AppleANS` / `NVMe` | NAND / память |
| `i2c3 … SCL is stuck low` | Замкнута линия I2C — деталь на шине зависит от модели |
| `AppleBaseband` | Модем (нет сети, «Поиск…») |
| `btn_rst` | Принудительная перезагрузка кнопками — не поломка |

А также коды падений приложений (`0x8badf00d`, `EXC_BAD_ACCESS`, `jetsam`), ошибки iTunes/Finder (9, 4013, 53…) и симптомы («перезагружается каждые 3 минуты», бутлуп, не заряжается).

## База ошибок

Почти сто записей: паники ядра (thermalmonitord, SEP, AOP, NAND, SMC, I2C…), датчики из
«Missing sensor(s)» (mic1, prs0, TG0B…), шины I2C по моделям, коды ошибок iTunes/Finder (9, 4013,
53…), коды вылетов приложений (0x8badf00d…) и симптомы («перезагружается каждые 3 минуты»).
У каждой записи указаны источники и надёжность: документация Apple, многократно подтверждено, или
«по сообщениям сервисов».

> Подсказки — ориентир для диагностики, а не окончательный диагноз: расположение датчиков и шин
> зависит от модели.

## Поддержать проект

Программа бесплатная. Если она помогает в работе, можно поддержать автора:

<img src="assets/donate_qr.png" width="160" alt="USDT TRC20" align="right">

**USDT · TRC20 (Tron)**
```
TQKtZpsdz7pm9cuXWPE3ZQEboPHva4Uuas
```
<sub>Отправляйте только USDT и только в сети TRC20 — перевод в другой сети пропадёт.</sub>

## Другие мои проекты

**[iActivator](https://github.com/mr1garik/iActivator)** — активация и настройка iPhone в один клик: активация, язык, регион, Wi-Fi, пропуск экранов настройки, диагностика и PDF-отчёт. Windows и macOS, бесплатно.

## Лицензия

[MIT](LICENSE) — можно свободно пользоваться, менять и распространять, сохраняя имя автора.
Как добавить панику в базу или сообщить об ошибке — [CONTRIBUTING.md](CONTRIBUTING.md) (на английском).

## Для разработчиков

Запуск из исходников, сборка, тесты, база ошибок и переводы — в [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).
