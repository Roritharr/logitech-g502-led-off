"""High-level actions: turn the LEDs off, or probe the device's features."""

from . import hidpp
from .hidpp import call, get_feature, hexs

# Feature 0x8070 = Color LED Effects. Zones: 0 = Primary (DPI), 1 = Logo.
LED_FEATURE = 0x8070
EFFECT_OFF = 0x0000
PERSIST = 0x01  # 1 = store to flash (survives reboot/unplug), 0 = RAM only


def leds_off(persist=True, verbose=True):
    """Disable both LED zones on the G502 HERO via HID++ feature 0x8070.

    Returns 0 on success, non-zero on error (mirrors a process exit code).
    """
    dev = hidpp.open_dev()
    if verbose:
        print("opened:", dev.get_manufacturer_string(), dev.get_product_string())

    di, r = hidpp.find_dev_index(dev)
    if di is None:
        dev.close()
        raise SystemExit("HID++ ping failed; cannot talk to the mouse.")
    if verbose:
        print(f"device index={di:#04x}  HID++ {r[4]}.{r[5]}")

    led = get_feature(dev, di, LED_FEATURE)
    if not led:
        dev.close()
        raise SystemExit("This mouse does not expose feature 0x8070 (Color LED Effects).")
    if verbose:
        print(f"feature 0x8070 (Color LED Effects) index = {led}")

    persist_byte = PERSIST if persist else 0x00
    ok = True
    for zone, name in ((0, "Primary"), (1, "Logo")):
        params = bytes([zone, (EFFECT_OFF >> 8) & 0xFF, EFFECT_OFF & 0xFF] + [0x00] * 9 + [persist_byte])
        st, r = call(dev, di, led, 0x03, params)  # func 0x03 = set_zone_effect
        if verbose:
            print(f"  set {name} zone OFF ({'persist' if persist else 'ram'}): {st} {hexs(r) if r else ''}")
        if st != "OK":
            ok = False

    dev.close()
    if verbose:
        print("DONE" if ok else "COMPLETED WITH ERRORS")
    return 0 if ok else 2


def probe(verbose=True):
    """Dump the device's HID++ feature table and probe known lighting features."""
    dev = hidpp.open_dev()
    print("opened:", dev.get_manufacturer_string(), dev.get_product_string())

    di, r = hidpp.find_dev_index(dev)
    if di is None:
        dev.close()
        raise SystemExit("HID++ ping failed; cannot talk to the mouse.")
    print(f"device index = {di:#04x}  HID++ {r[4]}.{r[5]}  ping: {hexs(r)}")

    fs = get_feature(dev, di, 0x0001)  # Feature Set
    print(f"FeatureSet index = {fs}")
    if fs:
        st, r = call(dev, di, fs, 0x00)  # getCount
        count = r[4] if st == "OK" else 0
        print(f"feature count = {count}")
        for i in range(count + 1):
            st, r = call(dev, di, fs, 0x01, bytes([i]))  # getFeatureId(index)
            if st == "OK":
                fid = (r[4] << 8) | r[5]
                flags = r[6] if len(r) > 6 else 0
                print(f"  idx {i:3d}: feature 0x{fid:04x}  flags=0x{flags:02x}")

    print("--- direct feature probes ---")
    for fid in (0x8070, 0x8071, 0x8060, 0x8100, 0x1300, 0x8090):
        print(f"  0x{fid:04x} -> index {get_feature(dev, di, fid)}")
    dev.close()
    return 0
