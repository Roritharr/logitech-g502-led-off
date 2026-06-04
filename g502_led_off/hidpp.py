"""Minimal HID++ 2.0 helper for the Logitech G502 HERO (046d:c08b).

The interesting part is :func:`open_dev`. hidapi defaults to *exclusive*
(seize) open on macOS. When Logitech G HUB is installed, its HID filter
DriverKit extension (``com.logi.ghub.hidfilter``) is attached to the mouse and
refuses the seize, so the exclusive open fails with a generic
``OSError('open failed')`` that looks exactly like a permissions problem but
is not. A *shared* (non-exclusive) open succeeds. We flip hidapi into shared
mode by calling the statically linked ``hid_darwin_set_open_exclusive(0)``.
"""
import ctypes
import time

import hid

VID, PID = 0x046D, 0xC08B
SHORT, LONG = 0x10, 0x11
SWID = 0x09  # software id (1..15); tags our requests so we can match replies


def set_shared_open():
    """Switch hidapi to shared (non-exclusive) open on macOS.

    Returns True if the flag was flipped, False on non-macOS builds or if the
    symbol is unavailable (older hidapi). Safe to call unconditionally.
    """
    try:
        lib = ctypes.CDLL(hid.__file__)
        lib.hid_darwin_set_open_exclusive.argtypes = [ctypes.c_int]
        lib.hid_darwin_set_open_exclusive.restype = None
        lib.hid_darwin_set_open_exclusive(0)
        return True
    except (OSError, AttributeError):
        return False


def open_dev():
    """Open the HID++ (0xff00) interface of the mouse, shared mode."""
    path = None
    for d in hid.enumerate(VID, PID):
        if d["usage_page"] == 0xFF00 and d["usage"] == 0x02:
            path = d["path"]
            break
    if path is None:
        for d in hid.enumerate(VID, PID):
            if d["usage_page"] == 0xFF00:
                path = d["path"]
                break
    if path is None:
        raise SystemExit("No 0xff00 HID++ interface found (is the mouse plugged in?)")

    set_shared_open()
    dev = hid.device()
    try:
        dev.open_path(path)
    except OSError as e:
        raise SystemExit(
            f"open failed ({e}).\n"
            "  hidapi was set to shared (non-exclusive) open, so the Logitech G HUB\n"
            "  HID Driver Extension should not be blocking this. If it still fails:\n"
            "    - ensure the mouse is plugged in (046d:c08b),\n"
            "    - quit Logitech G HUB (including lghub_agent),\n"
            "    - on macOS, grant Input Monitoring to your terminal as a last resort."
        )
    return dev


def _drain(dev):
    while dev.read(64, 30):
        pass


def call(dev, dev_index, feat_index, func, params=b"", long=True, swid=SWID, timeout=500):
    """Send one HID++ 2.0 request and return ('OK'|'ERR'|'TIMEOUT', reply)."""
    rid = LONG if long else SHORT
    size = 20 if long else 7
    buf = bytearray(size)
    buf[0] = rid
    buf[1] = dev_index
    buf[2] = feat_index
    buf[3] = (func << 4) | (swid & 0x0F)
    for i, b in enumerate(params):
        buf[4 + i] = b

    _drain(dev)
    dev.write(list(buf))

    deadline = time.time() + timeout / 1000.0
    while time.time() < deadline:
        r = dev.read(64, 200)
        if not r:
            continue
        r = bytes(r)
        if len(r) >= 6 and r[2] == 0xFF and r[1] == feat_index:  # HID++ 2.0 error
            return ("ERR", r)
        if len(r) >= 4 and r[1] == dev_index and r[2] == feat_index and r[3] == buf[3]:
            return ("OK", r)
        if len(r) >= 4 and r[2] == feat_index and r[3] == buf[3]:  # some fw answer on 0xff
            return ("OK", r)
    return ("TIMEOUT", None)


def hexs(b):
    return " ".join(f"{x:02x}" for x in b)


def find_dev_index(dev):
    """Ping (root feature 0x0000, func 1) to find the live device index."""
    for di in (0xFF, 0x01, 0x00):
        for long in (True, False):
            st, r = call(dev, di, 0x00, 0x01, bytes([0, 0, 0x5A]), long=long)
            if st == "OK" and len(r) >= 7 and r[6] == 0x5A:
                return di, r
    return None, None


def get_feature(dev, di, feat_id):
    """Return the feature index for a 16-bit feature id (0 == unsupported)."""
    st, r = call(dev, di, 0x00, 0x00, bytes([(feat_id >> 8) & 0xFF, feat_id & 0xFF]))
    return r[4] if st == "OK" else 0
