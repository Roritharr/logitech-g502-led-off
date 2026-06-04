"""Persistently turn off the RGB LEDs on a Logitech G502 HERO, no G HUB required."""

from .core import leds_off, probe

__version__ = "1.0.0"
__all__ = ["leds_off", "probe"]
