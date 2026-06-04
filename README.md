# g502-led-off

Persistently turn off the RGB LEDs on a **Logitech G502 HERO** without leaving
Logitech G HUB running in the background.

G HUB can set the lighting to "off", but the setting is only honoured while the
G HUB agent keeps running. This tool talks to the mouse directly over its HID++
2.0 vendor interface, sets both LED zones to the *disabled* effect, and writes
that to the mouse's flash so it survives reboots and unplugging — no daemon
required.

```
$ g502-led-off
opened: Logitech G502 HERO Gaming Mouse
device index=0xff  HID++ 4.2
feature 0x8070 (Color LED Effects) index = 2
  set Primary zone OFF (persist): OK
  set Logo zone OFF (persist): OK
DONE
```

## Install

Requires Python 3.8+ and [`hidapi`](https://pypi.org/project/hidapi/).

```sh
pip install .
```

Or run from a checkout without installing:

```sh
python -m pip install hidapi
python -m g502_led_off
```

## Usage

```
g502-led-off               # turn both zones off and persist to flash
g502-led-off --no-persist  # off for this session only (returns after reboot)
g502-led-off --probe       # dump the HID++ feature table (diagnostics)
g502-led-off --quiet       # no progress output
```

## How it works

The G502 HERO speaks **HID++ 2.0** on its vendor HID interface
(`usage_page 0xff00`). Lighting lives behind feature **`0x8070` (Color LED
Effects)**, which exposes two zones — `0` Primary (the DPI indicator) and `1`
Logo. Setting a zone to effect id `0x0000` disables it; byte 12 of the request
is a persist flag that stores the change to flash.

## The macOS gotcha: `open failed` is not a permissions problem

On macOS, opening the device may fail with a generic:

```
OSError: open failed
```

It is tempting to blame **Input Monitoring** (and most guides do). That is
usually wrong. The real cause is this:

- **hidapi opens devices in *exclusive* (seize) mode by default** on macOS
  (`hid_darwin_set_open_exclusive` defaults to `1`).
- If Logitech G HUB is installed, its **HID filter DriverKit extension**
  (`com.logi.ghub.hidfilter`) is attached to the mouse and **refuses the
  seize**, so the exclusive open fails.
- A **shared (non-exclusive) open succeeds.** You can confirm the device is
  openable by calling `IOHIDDeviceOpen(dev, 0)` directly — it returns
  `kIOReturnSuccess` even when hidapi's exclusive open does not.

So this tool flips hidapi into shared mode before opening:

```python
import ctypes, hid
lib = ctypes.CDLL(hid.__file__)               # hidapi is statically linked here
lib.hid_darwin_set_open_exclusive(0)          # 0 = shared, 1 = exclusive (default)
```

The `cython-hidapi` Python wrapper does not expose this setter directly, but
the symbol is exported from the compiled extension, so we reach it via `ctypes`.
On non-macOS builds (or older hidapi without the symbol) the call is a safe
no-op.

If a shared open *still* fails, then — and only then — check that the mouse is
plugged in, quit G HUB (including `lghub_agent`), and as a last resort grant
Input Monitoring to your terminal.

## Compatibility

Written and tested against the **Logitech G502 HERO** (`046d:c08b`) on macOS.
The HID++ 2.0 / feature `0x8070` approach is shared by other Logitech G-series
mice; the VID/PID in `g502_led_off/hidpp.py` would need adjusting for those.

## License

MIT — see [LICENSE](LICENSE).
