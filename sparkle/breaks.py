"""20-20-20 / blink reminders via org.freedesktop.Notifications (no libnotify typelib needed).

With `random_notifications` on, each reminder carries a random verified quote (author as title) and a freshly
generated image, because identical notifications are quickly tuned out (habituation)."""
from gi.repository import Gio, GLib

MSG = ("Eye break", "Look at something ~6 m (20 ft) away for 20 seconds, and blink fully a few times.")
INSTRUCTION = "Look far away for 20 s and blink."


def notify(summary, body, image=None):
    hints = {"image-path": GLib.Variant("s", image)} if image else {}
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications",
                  "Notify", GLib.Variant("(susssasa{sv}i)", ("Sparkle", 0, image or "view-reveal-symbolic", summary, body,
                  [], hints, 8000)), None, Gio.DBusCallFlags.NONE, -1, None)


def compose(random_on=True, show_instruction=False, quotes=None, state=None):
    """(summary, body, image-path or None). Falls back to the fixed message if anything goes wrong."""
    if random_on:
        try:
            from . import notify_art, quotes as qmod
            q = qmod.pick(quotes, **({"state": state} if state else {}))
            if q:
                title, body = qmod.render(q, INSTRUCTION if show_instruction else None)
                return title, body, notify_art.render()
        except Exception as e:                      # never lose a reminder because decoration failed
            print("sparkle: random notification failed, using plain message:", e)
    return MSG[0], MSG[1], None


def send(cfg):
    notify(*compose(cfg.get("random_notifications", True), cfg.get("show_instruction", False)))


class BreakReminder:
    def __init__(self, minutes_getter, enabled_getter, cfg_getter=lambda: {}):
        self.minutes, self.enabled, self.cfg = minutes_getter, enabled_getter, cfg_getter
        self._schedule()

    def _schedule(self):
        GLib.timeout_add_seconds(max(60, int(self.minutes() * 60)), self._fire)

    def _fire(self):
        if self.enabled():
            send(self.cfg())
        self._schedule()
        return False
