import atexit
import signal

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk  # noqa: E402

from . import config  # noqa: E402
from .breaks import BreakReminder  # noqa: E402
from .core import curve  # noqa: E402
from .sni import TrayIcon  # noqa: E402
from .ui.panel import Panel  # noqa: E402


class SparkleApp:
    def __init__(self, engine):
        self.engine, self.cfg = engine, config.load()
        engine.frames = curve.PRESETS[self.cfg["preset"]]
        self.panel = None
        self.tray = TrayIcon(self._menu, on_activate=self.toggle_panel)
        self.breaks = BreakReminder(lambda: self.cfg["break_minutes"], lambda: self.cfg["breaks"])
        if self.cfg["enabled"]:
            engine.start_auto()
        GLib.timeout_add_seconds(30, self._tick)
        # re-apply after resume from suspend
        Gio.bus_get_sync(Gio.BusType.SYSTEM).signal_subscribe(
            "org.freedesktop.login1", "org.freedesktop.login1.Manager", "PrepareForSleep",
            "/org/freedesktop/login1", None, Gio.DBusSignalFlags.NONE,
            lambda *a: None if a[5][0] else GLib.timeout_add_seconds(2, self._tick), None)
        atexit.register(engine.off)
        for s in (signal.SIGINT, signal.SIGTERM):
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, s, lambda: Gtk.main_quit() or False)

    def _menu(self):
        items = [("Open panel…", self.toggle_panel), (None, None)]
        if self.engine.mode != "off":
            items += [("Resume automatic schedule", self.resume_auto), ("Reset to defaults", self.reset),
                      ("Turn off (system control)", lambda: self.set_enabled(False))]
        else:
            items += [("Turn on", lambda: self.set_enabled(True))]
        return items + [(None, None), ("Quit Sparkle", Gtk.main_quit)]

    def _tick(self):
        self.engine.tick()
        if self.panel and self.panel.get_visible():
            self.panel.refresh()
        return True

    def toggle_panel(self):
        if self.panel is None:
            self.panel = Panel(self)
        if self.panel.get_visible():
            self.panel.hide()
        else:
            self.panel.refresh()
            self.panel.show_all()
            self.panel.present()

    def _changed(self):
        self.tray.set_icon("weather-clear-night-symbolic" if self.engine.mode != "off" else "weather-clear-symbolic")
        self.tray.refresh_menu()
        if self.panel:
            self.panel.refresh()

    def set_enabled(self, on):
        self.cfg["enabled"] = on
        config.save(self.cfg)
        self.engine.start_auto() if on else self.engine.off()
        self._changed()

    def manual(self, kelvin, scale):
        self.engine.set_manual(kelvin, scale)
        self.panel.status.set_markup(f"<b>Manual</b>\n{int(kelvin)} K · {int(scale * 100)}%")

    def resume_auto(self):
        self.engine.start_auto()
        self._changed()

    def reset(self):
        self.engine.reset()
        self._changed()

    def set_preset(self, name):
        self.cfg["preset"] = name
        config.save(self.cfg)
        self.engine.frames = curve.PRESETS[name]
        self.engine.tick()
        self._changed()

    def set_breaks(self, on):
        self.cfg["breaks"] = on
        config.save(self.cfg)


def run(engine):
    SparkleApp(engine)
    Gtk.main()
