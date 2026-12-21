"""20-20-20 / blink reminders via org.freedesktop.Notifications (no libnotify typelib needed).

With `random_notifications` on, each reminder carries a random verified quote (author as title) and a freshly
generated image, because identical notifications are quickly tuned out (habituation)."""
from gi.repository import Gio, GLib

MSG = ("Eye break", "Look at something ~6 m (20 ft) away for 20 seconds, and blink fully a few times.")
INSTRUCTION = "Look far away for 20 s and blink."


def notify(summary, body, image=None, seconds=0):
    """Show a notification. GNOME Shell ignores expire_timeout, so to keep the banner up for `seconds` we mark it
    critical (critical banners stay until closed) and close it ourselves after the delay."""
    hints = {"image-path": GLib.Variant("s", image)} if image else {}
    if seconds:
        hints["urgency"] = GLib.Variant("y", 2)
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    res = bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications",
                        "Notify", GLib.Variant("(susssasa{sv}i)", ("Sparkle", 0, image or "view-reveal-symbolic", summary, body,
                        [], hints, seconds * 1000 if seconds else 8000)), None, Gio.DBusCallFlags.NONE, -1, None)
    nid = res.unpack()[0]
    if seconds:
        GLib.timeout_add_seconds(seconds, _close, bus, nid)
    return nid


def _close(bus, nid):
    try:
        bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications",
                      "CloseNotification", GLib.Variant("(u)", (nid,)), None, Gio.DBusCallFlags.NONE, -1, None)
    except GLib.Error:
        pass
    return False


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


def send(cfg, wait=False):
    """Send one reminder. `wait` runs a main loop until the auto-close fires (for the CLI test)."""
    seconds = int(cfg.get("notification_seconds", 0))
    notify(*compose(cfg.get("random_notifications", True), cfg.get("show_instruction", False)), seconds=seconds)
    if wait and seconds:
        loop = GLib.MainLoop()
        GLib.timeout_add_seconds(seconds + 1, loop.quit)
        loop.run()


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
