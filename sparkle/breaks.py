"""20-20-20 / blink reminders via org.freedesktop.Notifications (no libnotify typelib needed)."""
from gi.repository import Gio, GLib

MSG = ("Eye break", "Look at something ~6 m (20 ft) away for 20 seconds, and blink fully a few times.")


def notify(summary, body):
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications",
                  "Notify", GLib.Variant("(susssasa{sv}i)", ("Sparkle", 0, "view-reveal-symbolic", summary, body,
                  [], {}, 8000)), None, Gio.DBusCallFlags.NONE, -1, None)


class BreakReminder:
    def __init__(self, minutes_getter, enabled_getter):
        self.minutes, self.enabled = minutes_getter, enabled_getter
        self._schedule()

    def _schedule(self):
        GLib.timeout_add_seconds(max(60, int(self.minutes() * 60)), self._fire)

    def _fire(self):
        if self.enabled():
            notify(*MSG)
        self._schedule()
        return False
