"""Backlight read via sysfs, write via logind (no root)."""
import glob
import os
from gi.repository import Gio, GLib


class LogindBacklight:
    def __init__(self):
        dirs = glob.glob("/sys/class/backlight/*")
        if not dirs:
            raise RuntimeError("no backlight device")
        self.dir = dirs[0]
        self.name = os.path.basename(self.dir)
        self.max = int(open(f"{self.dir}/max_brightness").read())
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)

    def get(self) -> int:
        return int(open(f"{self.dir}/brightness").read())

    def set(self, raw: int):
        raw = max(1, min(self.max, int(raw)))
        self.bus.call_sync("org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
                           "org.freedesktop.login1.Session", "SetBrightness",
                           GLib.Variant("(ssu)", ("backlight", self.name, raw)), None,
                           Gio.DBusCallFlags.NONE, -1, None)
