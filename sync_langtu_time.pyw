"""
Фоновая синхронизация времени для клавиатуры Langtu LT75 Pro по радиоканалу 2.4G.

Протокол восстановлен из DeviceDriver.exe (0x0289be + 0x5c900) и подтверждён тестом:
- Ресивер: LT75PRO-2.4G (VID=0x05AC, PID=0x024F)
- Интерфейс: MI_03 (Usage Page = 0xFF60, Usage = 0x0061, Output Report = 33 байта)
- 64-байтный пакет времени разбивается на 2 чанка по 32 байта (+ ведущий Report ID 0x00 = 33 байта):
    [0..3]   : 0C 10 00 00      (заголовок 2.4G-пакета)
    [4]      : 01               (seq)
    [5]      : 5A               (команда установки времени)
    [6]      : YY               (год % 2000)
    [7]      : MM               (месяц, 1..12)
    [8]      : DD               (день, 1..31)
    [9]      : HH               (час, 0..23)
    [10]     : MM               (минута, 0..59)
    [11]     : SS               (секунда, 0..59)
    [12]     : 00               (зарезервировано)
    [13]     : WD               (Windows SYSTEMTIME.wDayOfWeek: Вс=0 .. Сб=6)
    [17..18] : AA 55            (маркер конца пакета)
    [19..63] : 00 .. 00         (нули)
- Ожидаемый ACK после второго чанка: 0C 10 00 00 ... 1C.
"""

from __future__ import annotations

import datetime
import time

TARGET_VID = 0x05AC
TARGET_PID = 0x024F
TARGET_USAGE_PAGE = 0xFF60
TARGET_USAGE = 0x0061

REPORT_ID = 0x00
CHUNK_LEN = 32
REPEAT_COUNT = 2
CHUNK_DELAY_SEC = 0.05
REPEAT_DELAY_SEC = 0.2


def build_time_payload(dt: datetime.datetime | None = None, seq: int = 1) -> bytes:
    """Формирует 64-байтный payload команды синхронизации времени для 2.4G."""
    if dt is None:
        dt = datetime.datetime.now()

    payload = bytearray(64)
    payload[0] = 0x0C
    payload[1] = 0x10
    payload[2] = 0x00
    payload[3] = 0x00
    payload[4] = seq & 0xFF
    payload[5] = 0x5A
    payload[6] = dt.year % 2000
    payload[7] = dt.month
    payload[8] = dt.day
    payload[9] = dt.hour
    payload[10] = dt.minute
    payload[11] = dt.second
    payload[12] = 0x00
    payload[13] = (dt.weekday() + 1) % 7  # Вс=0 .. Сб=6 (как SYSTEMTIME.wDayOfWeek)
    payload[17] = 0xAA
    payload[18] = 0x55
    return bytes(payload)


def find_target_interface(hid_mod, vid: int, pid: int) -> dict | None:
    """Ищет интерфейс MI_03 (UsagePage=0xFF60, Usage=0x0061) 2.4G-ресивера."""
    candidates = [
        d for d in hid_mod.enumerate(vid, pid)
        if d.get("usage_page") == TARGET_USAGE_PAGE
    ]
    if not candidates:
        return None
    for d in candidates:
        if d.get("usage") == TARGET_USAGE:
            return d
    return candidates[0]


def _send_time_once(dev, dt: datetime.datetime, seq: int) -> bool:
    """Отправляет 64-байтный пакет двумя 33-байтными чанками (Report ID 0x00 + 32 байта)."""
    payload = build_time_payload(dt, seq=seq)
    c1 = bytes([REPORT_ID]) + payload[:CHUNK_LEN]
    c2 = bytes([REPORT_ID]) + payload[CHUNK_LEN:]

    if dev.write(c1) != len(c1):
        return False
    time.sleep(CHUNK_DELAY_SEC)
    if dev.write(c2) != len(c2):
        return False
    # Считываем ACK, чтобы не засорять входной буфер
    dev.read(CHUNK_LEN + 1, timeout_ms=200)
    return True


def sync_time() -> bool:
    """Отправляет текущее время 2 раза с паузой 0.2 с. Тихо завершается при любой ошибке."""
    try:
        import hid
    except Exception:
        return False

    try:
        info = find_target_interface(hid, TARGET_VID, TARGET_PID)
        if info is None:
            return False

        dev = hid.device()
        try:
            dev.open_path(info["path"])
            for i in range(REPEAT_COUNT):
                if not _send_time_once(dev, datetime.datetime.now(), seq=1):
                    return False
                if i + 1 < REPEAT_COUNT:
                    time.sleep(REPEAT_DELAY_SEC)
            return True
        finally:
            try:
                dev.close()
            except Exception:
                pass
    except Exception:
        return False


if __name__ == "__main__":
    try:
        sync_time()
    except Exception:
        pass
