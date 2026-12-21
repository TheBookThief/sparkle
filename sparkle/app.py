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
        engine.frames = self._frames_for(self.cfg["preset"])
        self.panel = self.settings = None
        self.tray = TrayIcon(self._menu, on_activate=self.toggle_panel)
        self.breaks = BreakReminder(lambda: self.cfg["break_minutes"], lambda: self.cfg["breaks"], lambda: self.cfg)
        if self.cfg["enabled"]:
            engine.start_auto()
            self._after_resume()          # GNOME Night Light fades out for a few seconds after being disabled
        GLib.timeout_add_seconds(5, self._tick)     # cheap: only writes when something changed or was reset
        # re-apply after resume from suspend
        Gio.bus_get_sync(Gio.BusType.SYSTEM).signal_subscribe(
            "org.freedesktop.login1", "org.freedesktop.login1.Manager", "PrepareForSleep",
            "/org/freedesktop/login1", None, Gio.DBusSignalFlags.NONE,
            lambda *a: None if a[5][0] else self._after_resume(), None)
        # monitor (re)configuration / hotplug also resets gamma
        self.bus_session = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.bus_session.signal_subscribe("org.gnome.Mutter.DisplayConfig", "org.gnome.Mutter.DisplayConfig",
                                          "MonitorsChanged", None, None, Gio.DBusSignalFlags.NONE,
                                          lambda *a: GLib.timeout_add_seconds(1, self._once, self._force_tick), None)
        if self.cfg["enabled"]:
            self.tray.set_icon("sparkle-on-symbolic")
        else:
            self.tray.set_icon("sparkle-off-symbolic")
        atexit.register(engine.off)
        for s in (signal.SIGINT, signal.SIGTERM):
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, s, lambda: Gtk.main_quit() or False)

    def _frames_for(self, name):
        if name == "custom" and self.cfg.get("custom"):
            return curve.from_json(self.cfg["custom"])
        if name not in curve.LEVELS:
            name = "standard"
        return curve.normalize(curve.preset_frames(name, self.cfg["bedtime"], self.cfg["wake"]))

    def _force_tick(self):
        self._tick(force=True)

    @staticmethod
    def _once(fn):
        fn()
        return False

    def _after_resume(self):
        # firmware/compositor may reset brightness and gamma a moment after wake: re-apply a few times
        for delay in (2, 6, 15):
            GLib.timeout_add_seconds(delay, self._once, self._force_tick)

    def set_sleep_times(self, bedtime, wake):
        self.cfg["bedtime"], self.cfg["wake"] = bedtime, wake
        config.save(self.cfg)
        if self.cfg["preset"] != "custom":          # custom curves are left exactly as the user drew them
            self.engine.frames = self._frames_for(self.cfg["preset"])
            self.engine.tick(force=True)
        self._changed()

    def _menu(self):
        items = [("Open panel…", self.toggle_panel), ("Settings & schedule editor…", self.open_settings), (None, None)]
        if self.engine.mode != "off":
            items += [("Resume automatic schedule", self.resume_auto), ("Reset to defaults", self.reset),
                      ("Turn off (system control)", lambda: self.set_enabled(False))]
        else:
            items += [("Turn on", lambda: self.set_enabled(True))]
        return items + [(None, None), ("Quit Sparkle", Gtk.main_quit)]

    def _tick(self, force=False):
        try:
            self.engine.tick(force=force)
        except Exception as e:                 # never let a D-Bus hiccup kill the periodic re-apply
            print("sparkle: tick failed:", e)
        if self.panel and self.panel.get_visible():
            self.panel.refresh()
        if self.settings and self.settings.get_visible():
            self.settings.refresh()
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
        self.tray.set_icon("sparkle-on-symbolic" if self.engine.mode != "off" else "sparkle-off-symbolic")
        self.tray.refresh_menu()
        if self.panel:
            self.panel.refresh()
        if self.settings:
            self.settings.refresh()

    def set_enabled(self, on):
        self.cfg["enabled"] = on
        config.save(self.cfg)
        if on:
            self.engine.start_auto()
            self._after_resume()
        else:
            self.engine.off()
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
        if name == "custom" and not self.cfg.get("custom"):
            self.cfg["custom"] = curve.to_json(self.engine.frames)   # start from what is active now
        self.cfg["preset"] = name
        config.save(self.cfg)
        self.engine.frames = self._frames_for(name)
        self.engine.tick(force=True)
        self._changed()

    def set_frames(self, frames):
        """Called by the curve editor: any edit turns the schedule into the custom one."""
        self.cfg["custom"], self.cfg["preset"] = curve.to_json(frames), "custom"
        config.save(self.cfg)
        self.engine.frames = list(frames)
        self.engine.tick(force=True)
        self._changed()

    def discard_custom(self):
        self.cfg["custom"] = None
        self.set_preset("standard")

    def open_settings(self):
        from .ui.settings import SettingsWindow
        if self.settings is None:
            self.settings = SettingsWindow(self)
        self.settings.refresh()
        self.settings.show_all()
        self.settings.present()

    def set_option(self, key, value):
        self.cfg[key] = value
        config.save(self.cfg)
        if self.settings:
            self.settings.refresh()

    def test_notification(self):
        from .breaks import send
        send(self.cfg)

    def set_break_minutes(self, minutes):
        self.cfg["break_minutes"] = minutes
        config.save(self.cfg)

    def set_breaks(self, on):
        self.cfg["breaks"] = on
        config.save(self.cfg)


def run(engine):
    SparkleApp(engine)
    Gtk.main()
