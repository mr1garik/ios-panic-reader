<div align="center">

<img src="assets/icon.png" width="128" alt="">

# iOS Panic Reader

**Plug in an iPhone — the app pulls the logs and tells you which part is to blame.**

[![Latest release](https://img.shields.io/github/v/release/mr1garik/ios-panic-reader?label=version&color=c4501e)](https://github.com/mr1garik/ios-panic-reader/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/mr1garik/ios-panic-reader/total?label=downloads&color=16a34a)](https://github.com/mr1garik/ios-panic-reader/releases)
![Windows · macOS](https://img.shields.io/badge/Windows%20·%20macOS-111827)
![RU · EN · UK](https://img.shields.io/badge/RU%20·%20EN%20·%20UK-6b7280)
[![MIT license](https://img.shields.io/github/license/mr1garik/ios-panic-reader?color=6b7280)](LICENSE)

**English** · [Українська](README.uk.md) · [Русский](README.ru.md)

<a href="https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-Setup.exe"><img src="https://img.shields.io/badge/Download_for_Windows-c4501e?style=for-the-badge&logo=windows&logoColor=white" alt="Download for Windows"></a>
<a href="https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-macOS.zip"><img src="https://img.shields.io/badge/Download_for_Mac-111827?style=for-the-badge&logo=apple&logoColor=white" alt="Download for Mac"></a>

<br><br>

<img src="docs/screenshots/en/demo.gif" width="860" alt="Connecting an iPhone, pulling logs and the diagnosis">

</div>

---

## Features

|  |  |
|---|---|
| 🔌 **Pulls the logs for you** | Connect the cable, tap “Trust” on the phone — the app collects every fault log and shows the model, iOS, IMEI, battery wear and cycle count. |
| 🩺 **Tells you what's broken** | Not “thermalmonitord panic” but “**Charging flex** — the phone can't see the bottom microphone and the barometer”. With how the phone behaves, why, and what to do. |
| 📊 **All parts at a glance** | Three columns, like Mail on a Mac: faulty parts first with panic counts, then the healthy ones; click a part — what it does, why, a checklist and the supporting logs. Panics per day show when the trouble started. |
| 🧭 **Where to look on the board** | For every problem — the zone of the phone on a sketch and what to check. The raw log with found lines highlighted. |
| 🔧 **Before and after repair** | “Mark repair” — from then on only new faults count: “No panics since the repair ✓”. |
| 🗂 **Phone history** | Every connected phone with visits, repairs and notes. When a customer comes back, you see what happened last time. |
| 📄 **PDF for the customer** | A report with the conclusion, the state of each part and your workshop name. |
| 🔎 **Error search** | A code (4013), a sensor (mic1), a bus (i2c3), a word or a line from a panic — across the database and all logs. Paste panic text from the phone and get the analysis right away. |
| 🌍 **Three languages, auto-update** | Русский, English, Українська. Like 3uTools: at startup a “New version available” window with the changes, “Update now” downloads with a progress bar and restarts. Your data is never touched. |
| 📱 **By model** | Pick a model (or it's taken from the connected phone) — connector, Face ID / Touch ID, eSIM, which parts are serialized, where the sensors are, I2C buses and errors typical for that model. |
| ✍️ **Your own fixes** | “Add my description” on any log: what helped. The app recognises that panic from then on; you can send it to the shared database. |
| 🐞 **Report a problem** | One button — version, system and error logs without personal data, as a GitHub issue. |
| 🤝 **Grow the database** | “Suggest for the database” on any log: the app removes the serial number, IMEI, UDID and paths, shows exactly what will be sent and opens a GitHub issue. |

## Screenshots

<table>
<tr>
<td width="50%"><img src="docs/screenshots/en/4_result.png" alt=""><br><sub><b>Result</b> — problems found, most important first, with explanation and steps</sub></td>
<td width="50%"><img src="docs/screenshots/en/5_result_chart.png" alt=""><br><sub><b>Panics per day</b> and what else was found in the logs</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/en/7_parts.png" alt=""><br><sub><b>Parts</b> — the state of each part and its faults in the logs</sub></td>
<td><img src="docs/screenshots/en/6_logs.png" alt=""><br><sub><b>Logs for this part</b> — every panic explained</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/en/11_after_repair.png" alt=""><br><sub><b>After the repair</b> — only new faults count</sub></td>
<td><img src="docs/screenshots/en/8_history.png" alt=""><br><sub><b>History</b> — phones, visits, repairs, notes</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/en/9_search.png" alt=""><br><sub><b>Search</b> across the error database and all logs</sub></td>
<td><img src="docs/screenshots/en/12_pdf.png" alt=""><br><sub><b>PDF report</b> for the customer</sub></td>
</tr>
</table>

<sub>Screenshots use demo data.</sub>

## Installation

### Windows 10 / 11
1. Download the **installer** [`iOSPanicReader-Setup.exe`](https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-Setup.exe) — Start menu shortcut, uninstall via Settings → Apps, no admin rights needed. Or the **portable** [`iOSPanicReader.exe`](https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader.exe) — runs from any folder, no installation.
2. Install **Apple Devices** from the Microsoft Store (or iTunes) — it provides the iPhone driver.
3. If Windows shows “Windows protected your PC” — “More info” → “Run anyway” (the app isn't signed).

### Mac (M1 and newer)
1. Download [`iOSPanicReader-macOS.zip`](https://github.com/mr1garik/ios-panic-reader/releases/latest/download/iOSPanicReader-macOS.zip), unzip it, move `iOSPanicReader.app` to Applications.
2. First launch: **right-click → Open → Open** (the app isn't signed by Apple).
3. If macOS says the app is “damaged”:
   ```bash
   xattr -dr com.apple.quarantine /Applications/iOSPanicReader.app
   ```

No driver is needed on a Mac — it's built in. On Intel Macs run it from source (`scripts/start.command`).

## How to use

1. Launch the app and connect the iPhone with a cable.
2. Unlock the phone and tap **“Trust”**.
3. A few seconds later you get the result: what's wrong and what to do.

You can also open logs without a phone: **“Open log file…”** (`panic-full-*.ips` files from the phone:
Settings → Privacy & Security → Analytics & Improvements → Analytics Data).

## Your data

Everything stays on your computer in `Documents/iOSPanicReader`: logs, phone history, notes, the
workshop name. The app sends nothing anywhere — it only goes online to check GitHub for updates.
Updates never touch your data, and a copy of the history is kept in `backups/`.

## Panics it recognises

Typical lines from `panic-full-*.ips` and what the app turns them into:

| Line in the panic log | What it usually points to |
|---|---|
| `userspace watchdog timeout: no successful checkins from com.apple.thermalmonitord` | Restarts every 3 minutes: a sensor or microphone is missing — see the `Missing sensor(s)` line |
| `Missing sensor(s): mic1 prs0` | Charging flex (bottom microphone, barometer) on most models |
| `Missing sensor(s): TG0B TG0V` | Battery or its connector |
| `SEP Panic` | Secure Enclave: Face ID / Touch ID, board-level |
| `AOP PANIC` | Always-On Processor: motion and proximity sensors, buttons |
| `SMC PANIC` / `AppleSMC` | Power and sensor controller |
| `AppleBCMWLAN` / `apcie … link down` | Wi-Fi module or modem link |
| `ANS2` / `AppleANS` / `NVMe` | NAND / storage |
| `i2c3 … SCL is stuck low` | Shorted I2C line — the part on that bus depends on the model |
| `AppleBaseband` | Modem (no network, “Searching…”) |
| `btn_rst` | Forced restart by the buttons — not a fault |

Plus app crash codes (`0x8badf00d`, `EXC_BAD_ACCESS`, `jetsam`), iTunes/Finder errors (9, 4013, 53…) and symptoms (“restarts every 3 minutes”, bootloop, no charging).

## Error database

Almost a hundred entries: kernel panics (thermalmonitord, SEP, AOP, NAND, SMC, I2C…), sensors from
“Missing sensor(s)” (mic1, prs0, TG0B…), I2C buses per model, iTunes/Finder error codes (9, 4013,
53…), app crash codes (0x8badf00d…) and symptoms (“restarts every 3 minutes”). Every entry lists its
sources and reliability: Apple documentation, repeatedly confirmed, or “reported by repair shops”.

> The hints are a guide for diagnostics, not a final diagnosis: sensor and bus locations depend on
> the model.

## Support the project

The app is free. If it helps you in your work, you can support the author:

<img src="assets/donate_qr.png" width="160" alt="USDT TRC20" align="right">

**USDT · TRC20 (Tron)**
```
TQKtZpsdz7pm9cuXWPE3ZQEboPHva4Uuas
```
<sub>Send only USDT and only on the TRC20 network — a transfer on another network will be lost.</sub>

## My other projects

**[iActivator](https://github.com/mr1garik/iActivator)** — one-click iPhone activation and setup: activation, language, region, Wi-Fi, skipping the setup screens, diagnostics and a PDF report. Windows and macOS, free.

## License

[MIT](LICENSE) — free to use, change and share, keeping the author's name.
See also [CONTRIBUTING.md](CONTRIBUTING.md) — how to add a panic to the database or report a bug.

## For developers

Running from source, building, tests, the database and translations — see
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) (in Russian).
