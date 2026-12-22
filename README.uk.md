<div align="center">

<img src="assets/icon.png" width="128" alt="">

# iOS Panic Reader

**Під'єднали iPhone — програма сама зняла логи й сказала, яка деталь винна.**

[![Остання версія](https://img.shields.io/github/v/release/mr1garik/ios-panic-reader?label=версія&color=c4501e)](https://github.com/mr1garik/ios-panic-reader/releases/latest)
[![Завантаження](https://img.shields.io/github/downloads/mr1garik/ios-panic-reader/total?label=завантажень&color=16a34a)](https://github.com/mr1garik/ios-panic-reader/releases)
![Windows · macOS](https://img.shields.io/badge/Windows%20·%20macOS-111827)
![RU · EN · UK](https://img.shields.io/badge/RU%20·%20EN%20·%20UK-6b7280)
[![MIT license](https://img.shields.io/github/license/mr1garik/ios-panic-reader?color=6b7280)](LICENSE)

[English](README.md) · **Українська** · [Русский](README.ru.md)

<a href="https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-Setup.exe"><img src="https://img.shields.io/badge/Завантажити_для_Windows-c4501e?style=for-the-badge&logo=windows&logoColor=white" alt="Завантажити для Windows"></a>
<a href="https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-macOS.zip"><img src="https://img.shields.io/badge/Завантажити_для_Mac-111827?style=for-the-badge&logo=apple&logoColor=white" alt="Завантажити для Mac"></a>

<br><br>

<img src="docs/screenshots/uk/demo.gif" width="860" alt="Під'єднання iPhone, зняття логів і результат діагностики">

</div>

---

## Що вміє

|  |  |
|---|---|
| 🔌 **Сама знімає логи** | Під'єднали кабелем, натиснули «Довіряти» на телефоні — програма забирає всі логи збоїв, показує модель, iOS, IMEI, знос акумулятора й цикли. |
| 🩺 **Каже, що зламалося** | Не «паніка thermalmonitord», а «**Шлейф заряджання** — телефон не бачить нижній мікрофон і барометр». З поясненням: як поводиться телефон, чому й що робити. |
| 📊 **Усі деталі одразу** | Три колонки, як Пошта на Mac: спочатку несправні деталі з кількістю панік, далі справні; клік по деталі — як поводиться, чому, чек-лист і логи-докази. Паніки за днями — видно, коли почалися проблеми. |
| 🧭 **Де шукати на платі** | У кожної проблеми — зона телефона на схемі й що перевірити. Вихідний лог із підсвічуванням знайдених рядків. |
| 🔧 **До і після ремонту** | «Позначити ремонт» — далі враховуються лише нові збої: «Після ремонту панік немає ✓». |
| 🗂 **Історія телефонів** | Кожен під'єднаний телефон із візитами, ремонтами й нотатками. Повернувся клієнт — видно, що було минулого разу. |
| 📄 **PDF для клієнта** | Звіт із висновком, станом деталей і назвою вашої майстерні. |
| 🔎 **Пошук помилок** | Код (4013), датчик (mic1), шина (i2c3), слово або рядок із паніки — у базі й у всіх логах. Можна вставити текст паніки з телефону й одразу отримати розбір. |
| 🌍 **Три мови, автооновлення** | Русский, English, Українська. Як у 3uTools: під час запуску — вікно «Доступна нова версія» зі списком змін, «Оновити зараз» — завантаження з прогресом і перезапуск. Дані не чіпаються. |
| 📱 **За моделями** | Оберіть модель (або вона підставиться з під'єднаного телефону) — роз'єм, Face ID / Touch ID, eSIM, які деталі серіалізовані, де стоять датчики, шини I2C і помилки, характерні саме для неї. |
| ✍️ **Свої описи** | «Додати свій опис» біля будь-якого логу: що допомогло. Програма одразу почне впізнавати таку паніку; можна надіслати до спільної бази. |
| 🐞 **Повідомити про помилку** | Одна кнопка — версія, система й журнали помилок без особистих даних, заявкою на GitHub. |
| 🤝 **Поповнення бази** | «Запропонувати для бази» біля будь-якого логу: програма прибирає серійний номер, IMEI, UDID і шляхи, показує, що буде надіслано, і відкриває заявку на GitHub. |

## Знімки екрана

<table>
<tr>
<td width="50%"><img src="docs/screenshots/uk/4_result.png" alt=""><br><sub><b>Результат</b> — знайдені проблеми від найважливішої, з поясненням і кроками</sub></td>
<td width="50%"><img src="docs/screenshots/uk/5_result_chart.png" alt=""><br><sub><b>Графік панік за днями</b> і що ще знайшлося в логах</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/uk/7_parts.png" alt=""><br><sub><b>Деталі</b> — стан кожної деталі та її збої в логах</sub></td>
<td><img src="docs/screenshots/uk/6_logs.png" alt=""><br><sub><b>Логи цієї деталі</b> — розшифрування кожної паніки</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/uk/11_after_repair.png" alt=""><br><sub><b>Після ремонту</b> — враховуються лише нові збої</sub></td>
<td><img src="docs/screenshots/uk/8_history.png" alt=""><br><sub><b>Історія</b> — телефони, візити, ремонти, нотатки</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/uk/9_search.png" alt=""><br><sub><b>Пошук</b> у базі помилок і в усіх логах</sub></td>
<td><img src="docs/screenshots/uk/12_pdf.png" alt=""><br><sub><b>PDF-звіт</b> для клієнта</sub></td>
</tr>
</table>

<sub>Знімки зроблено на демонстраційних даних.</sub>

## Встановлення

### Windows 10 / 11
1. Завантажте **інсталятор** [`iOSPanicReader-Setup.exe`](https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-Setup.exe) — ярлик у «Пуску», видалення через «Параметри → Програми», права адміністратора не потрібні. Або **портативну** версію [`iOSPanicReader.exe`](https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader.exe) — запускається з будь-якої теки без встановлення.
2. Встановіть **Apple Devices** з Microsoft Store (або iTunes) — це драйвер iPhone.
3. Якщо Windows покаже «Windows захистила ваш комп'ютер» — «Докладніше» → «Однаково запустити» (програму не підписано).

### Mac (M1 і новіші)
1. Завантажте [`iOSPanicReader-macOS.zip`](https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-macOS.zip), розпакуйте, перенесіть `iOSPanicReader.app` у «Програми».
2. Перший запуск: **правий клік → «Відкрити» → «Відкрити»** (програму не підписано Apple).
3. Якщо macOS пише, що програма «пошкоджена»:
   ```bash
   xattr -dr com.apple.quarantine /Applications/iOSPanicReader.app
   ```

Драйвер на Mac не потрібен — він вбудований у систему. На Mac з Intel запускайте з вихідних кодів (`scripts/start.command`).

## Як користуватися

1. Запустіть програму й під'єднайте iPhone кабелем.
2. Розблокуйте телефон і натисніть **«Довіряти»**.
3. За кілька секунд — результат: що з телефоном і що робити.

Логи можна відкрити й без телефону: **«Відкрити файл логу…»** (файли `panic-full-*.ips` з телефону:
Параметри → Приватність і безпека → Аналітика й покращення → Дані аналітики).

## Ваші дані

Усе зберігається на вашому комп'ютері в `Документи/iOSPanicReader`: логи, історія телефонів,
нотатки, назва майстерні. Програма нічого нікуди не надсилає — в інтернет вона ходить лише по
оновлення на GitHub. Під час оновлення дані не чіпаються, а копія історії зберігається в `backups/`.

## Які паніки розпізнає

Типові рядки з `panic-full-*.ips` і на що їх перетворює програма:

| Рядок у лозі паніки | На що зазвичай вказує |
|---|---|
| `userspace watchdog timeout: no successful checkins from com.apple.thermalmonitord` | Перезавантаження кожні 3 хвилини: не видно датчик або мікрофон — дивіться рядок `Missing sensor(s)` |
| `Missing sensor(s): mic1 prs0` | Шлейф зарядки (нижній мікрофон, барометр) на більшості моделей |
| `Missing sensor(s): TG0B TG0V` | Акумулятор або його роз'єм |
| `SEP Panic` | Secure Enclave: Face ID / Touch ID, плата |
| `AOP PANIC` | Always-On Processor: датчики руху й наближення, кнопки |
| `SMC PANIC` / `AppleSMC` | Контролер живлення і датчиків |
| `AppleBCMWLAN` / `apcie … link down` | Модуль Wi-Fi або зв'язок із модемом |
| `ANS2` / `AppleANS` / `NVMe` | NAND / пам'ять |
| `i2c3 … SCL is stuck low` | Замкнена лінія I2C — деталь на шині залежить від моделі |
| `AppleBaseband` | Модем (немає мережі, «Пошук…») |
| `btn_rst` | Примусове перезавантаження кнопками — не поломка |

А також коди падінь застосунків (`0x8badf00d`, `EXC_BAD_ACCESS`, `jetsam`), помилки iTunes/Finder (9, 4013, 53…) і симптоми («перезавантажується кожні 3 хвилини», бутлуп, не заряджається).

## База помилок

Майже сто записів: паніки ядра (thermalmonitord, SEP, AOP, NAND, SMC, I2C…), датчики з
«Missing sensor(s)» (mic1, prs0, TG0B…), шини I2C за моделями, коди помилок iTunes/Finder (9, 4013,
53…), коди збоїв програм (0x8badf00d…) і симптоми («перезавантажується кожні 3 хвилини»). У кожного
запису вказано джерела й надійність: документація Apple, багаторазово підтверджено, або «за
повідомленнями сервісів».

> Підказки — орієнтир для діагностики, а не остаточний діагноз: розташування датчиків і шин
> залежить від моделі.

## Підтримати проєкт

Програма безкоштовна. Якщо вона допомагає в роботі, можна підтримати автора:

<img src="assets/donate_qr.png" width="160" alt="USDT TRC20" align="right">

**USDT · TRC20 (Tron)**
```
TQKtZpsdz7pm9cuXWPE3ZQEboPHva4Uuas
```
<sub>Надсилайте лише USDT і лише в мережі TRC20 — переказ в іншій мережі пропаде.</sub>

## Інші мої проєкти

**[iActivator](https://github.com/mr1garik/iActivator)** — активація й налаштування iPhone в один клік: активація, мова, регіон, Wi-Fi, пропуск екранів налаштування, діагностика й PDF-звіт. Windows і macOS, безкоштовно.

## Ліцензія

[MIT](LICENSE) — можна вільно користуватися, змінювати й поширювати, зберігаючи ім'я автора.
Як додати паніку в базу або повідомити про помилку — [CONTRIBUTING.md](CONTRIBUTING.md) (англійською).

## Для розробників

Запуск із вихідних кодів, збирання, тести, база помилок і переклади — у
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) (російською).
