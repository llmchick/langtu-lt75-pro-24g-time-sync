# Langtu LT75 Pro — 2.4G Time Sync (Windows)

**Language:** [🇷🇺 Русский](README.md) | 🇬🇧 English

Background Windows time synchronization for the built-in screen on the **Langtu LT75 Pro** mechanical keyboard over **2.4G wireless** (`VID: 0x05AC, PID: 0x024F`, interface `MI_03`, `Usage Page: 0xFF60`).

The official `LANGTU Driver` utility hides the Time Sync button in 2.4G mode, even though the underlying command is supported by the firmware and protocol. This script sends the required 64-byte payload (split into two 33-byte HID output reports with a leading zero Report ID) without launching the official software or plugging in a USB cable.

## Disclaimer & Legal Notice

> **Unofficial project.** This repository is **not affiliated with, endorsed by, or supported by LANGTU**. All trademarks and product names (including *Langtu*, *LT75 Pro*, and *LANGTU Driver*) belong to their respective owners and are used solely to identify the compatible device.
>
> This repository contains **no** proprietary software, drivers, firmware, or manufacturer assets — only an independent Python interoperability script.
>
> **Use at your own risk.** Provided "AS IS", without warranty of any kind. The author is not responsible for any issues, data loss, hardware malfunction, or other consequences of using this script.
>
> Close the official `LANGTU Driver` utility before running the script to avoid HID interface access conflicts.

## Requirements

- Windows 10 / 11
- Python 3.10+
- `hidapi` library

```powershell
pip install hidapi
```

## Usage

Run once:

```powershell
pythonw sync_langtu_time.pyw
```

The script runs silently (no console window or error popups), sends the current local Windows time **twice with a 0.2 s pause** (the first packet wakes the keyboard over 2.4G, the second updates the clock), and exits silently if the receiver is unplugged or the keyboard is out of range.

## Windows Task Scheduler

To sync the clock automatically once a day (or on logon / unlock / wake from sleep), create a task in Windows Task Scheduler:

- **Program:** path to `pythonw.exe`
- **Arguments:** `"C:\path\to\sync_langtu_time.pyw"`
- **Trigger:** Daily (recommended) with *"Run task as soon as possible after a scheduled start is missed"* enabled.

## Protocol Details (2.4G)

The 64-byte payload is sent to interface **`MI_03`** (`Usage Page = 0xFF60`, `Usage = 0x0061`) as two **33-byte** chunks (`Report ID 0x00` + 32 bytes of payload):

| Offset | Value | Description |
|---|---|---|
| `0..3` | `0C 10 00 00` | 2.4G packet header |
| `4` | `01` | Sequence / `seq` |
| `5` | `5A` | Set time command |
| `6` | `YY` | Year (`year % 2000`) |
| `7` | `MM` | Month (`1..12`) |
| `8` | `DD` | Day (`1..31`) |
| `9` | `HH` | Hour (`0..23`) |
| `10` | `MM` | Minute (`0..59`) |
| `11` | `SS` | Second (`0..59`) |
| `12` | `00` | Reserved |
| `13` | `WD` | Day of week (`SYSTEMTIME.wDayOfWeek`: Sun=0 .. Sat=6) |
| `17..18` | `AA 55` | End marker |
| `19..63` | `00 ... 00` | Zero padding |

After the second chunk, the receiver replies with an ACK: `0C 10 00 00 ... 1C`.

## Credits

This project — protocol analysis, sync script, and documentation — was created by the **Gemini Helium** AI model.

## License

[MIT](LICENSE)
