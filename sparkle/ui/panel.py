import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib  # noqa: E402

from ..core import curve  # noqa: E402


class Panel(Gtk.Window):
    """Small f.lux-style control panel. Close with the window button, Escape, or the tray menu."""

    def __init__(self, app):
        super().__init__(title="Sparkle")
        self.app, self._updating = app, False
        self.set_default_size(300, -1)
        self.set_resizable(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_type_hint(__import__("gi.repository.Gdk", fromlist=["x"]).WindowTypeHint.DIALOG)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=14)
        self.add(box)

        row = Gtk.Box(spacing=8)
        self.status = Gtk.Label(xalign=0, hexpand=True)
        self.switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.switch.connect("notify::active", self._on_switch)
        row.pack_start(self.status, True, True, 0)
        row.pack_start(self.switch, False, False, 0)
        box.pack_start(row, False, False, 0)

        self.warm = self._slider(box, "Warmth (K)", 1900, 6500, 100)
        self.bright = self._slider(box, "Brightness (%)", 5, 100, 5)
        self.warm.connect("value-changed", self._on_slider)
        self.bright.connect("value-changed", self._on_slider)

        self.preset = Gtk.ComboBoxText()
        for p in curve.PRESETS:
            self.preset.append(p, p.capitalize())
        self.preset.append("custom", "Custom")
        self.preset.connect("changed", lambda c: self._updating or app.set_preset(c.get_active_id()))
        pr = Gtk.Box(spacing=8)
        pr.pack_start(Gtk.Label(label="Schedule"), False, False, 0)
        pr.pack_start(self.preset, True, True, 0)
        box.pack_start(pr, False, False, 0)

        btns = Gtk.Box(spacing=8, homogeneous=True)
        for label, cb in (("Resume auto", lambda *_: app.resume_auto()), ("Reset", lambda *_: app.reset())):
            b = Gtk.Button(label=label)
            b.connect("clicked", cb)
            btns.pack_start(b, True, True, 0)
        box.pack_start(btns, False, False, 0)

        more = Gtk.Button(label="Settings & schedule editor…")
        more.connect("clicked", lambda *_: app.open_settings())
        box.pack_start(more, False, False, 0)

        self.breaks = Gtk.CheckButton(label="Eye-break reminders")
        self.breaks.connect("toggled", lambda b: self._updating or app.set_breaks(b.get_active()))
        box.pack_start(self.breaks, False, False, 0)

        self.connect("delete-event", lambda *_: self.hide() or True)
        # No hide-on-focus-loss: opening the schedule dropdown steals focus and closed the window.
        self.connect("key-press-event", lambda w, e: w.hide() if e.keyval == 65307 else None)  # Escape
        self.refresh()

    def _slider(self, box, label, lo, hi, step):
        box.pack_start(Gtk.Label(label=label, xalign=0), False, False, 0)
        s = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, step)
        s.set_value_pos(Gtk.PositionType.RIGHT)
        box.pack_start(s, False, False, 0)
        return s

    def _on_switch(self, sw, _):
        if not self._updating:
            self.app.set_enabled(sw.get_active())

    def _on_slider(self, _):
        if not self._updating:
            self.app.manual(self.warm.get_value(), self.bright.get_value() / 100)

    def refresh(self):
        self._updating = True
        e = self.app.engine
        self.switch.set_active(e.mode != "off")
        k, s = e.current() if e.mode != "off" else (curve.DAY_K, 1.0)
        mode = {"auto": "Automatic", "manual": "Manual", "off": "Off (system control)"}[e.mode]
        self.status.set_markup(f"<b>{mode}</b>\n{int(k)} K · {int(s * 100)}%")
        self.warm.set_value(k)
        self.bright.set_value(s * 100)
        self.preset.set_active_id(self.app.cfg["preset"])
        self.breaks.set_active(self.app.cfg["breaks"])
        for w in (self.warm, self.bright, self.preset):
            w.set_sensitive(e.mode != "off")
        self._updating = False
