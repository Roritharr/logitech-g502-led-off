"""CLI entry point.

  g502-led-off          turn both LED zones off and persist to flash
  g502-led-off --no-persist   turn off for this session only (RAM)
  g502-led-off --probe        dump the HID++ feature table (diagnostics)
"""
import argparse
import sys

from .core import leds_off, probe


def main(argv=None):
    p = argparse.ArgumentParser(prog="g502-led-off", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--probe", action="store_true", help="dump HID++ feature table and exit")
    p.add_argument("--no-persist", action="store_true",
                   help="apply to RAM only; LEDs come back after reboot/unplug")
    p.add_argument("-q", "--quiet", action="store_true", help="suppress progress output")
    args = p.parse_args(argv)

    if args.probe:
        return probe()
    return leds_off(persist=not args.no_persist, verbose=not args.quiet)


if __name__ == "__main__":
    sys.exit(main())
