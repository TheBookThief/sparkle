import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

from ..core import curve  # noqa: E402
from .curve_editor import CurveEditor  # noqa: E402


class SettingsWindow(Gtk.Window):
    def __init__(self, app):
        super().__init__(title="Sparkle settings")
        self.app, self._updating = app, False
        self.set_default_size(720, -1)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=16)
        self.add(box)

        top = Gtk.Box(spacing=8)
        top.pack_start(Gtk.Label(label="Schedule"), False, False, 0)
        self.preset = Gtk.ComboBoxText()
        for p in curve.PRESETS:
            self.preset.append(p, p.capitalize())
        self.preset.append("custom", "Custom")
        self.preset.connect("changed", lambda c: self._updating or app.set_preset(c.get_active_id()))
        top.pack_start(self.preset, False, False, 0)
        self.revert = Gtk.Button(label="Reset curve to preset…")
        self.revert.connect("clicked", self._on_revert)
        top.pack_end(self.revert, False, False, 0)
        box.pack_start(top, False, False, 0)

        sl = Gtk.Box(spacing=8)
        self.bed = self._time_row(sl, "Bedtime", self._on_sleep)
        self.wake = self._time_row(sl, "Wake-up", self._on_sleep)
        box.pack_start(sl, False, False, 0)
        why = Gtk.Label(xalign=0, wrap=True, label=(
            "Presets follow the 2022 expert consensus on light (Brown et al.): from 3 hours before bedtime keep "
            "the light that reaches your eyes low in short wavelengths and dim, then as dark as practical while "
            "sleeping; full, bright light after waking and through the day. Edits to the curve make it Custom."))
        why.get_style_context().add_class("dim-label")
        box.pack_start(why, False, False, 0)

        modes = Gtk.Box(spacing=8)
        modes.pack_start(Gtk.Label(label="Edit points of:"), False, False, 0)
        w = Gtk.RadioButton.new_with_label_from_widget(None, "Warmth (orange)")
        b = Gtk.RadioButton.new_with_label_from_widget(w, "Brightness (blue)")
        w.connect("toggled", lambda r: r.get_active() and self.editor.set_mode("warmth"))
        b.connect("toggled", lambda r: r.get_active() and self.editor.set_mode("brightness"))
        modes.pack_start(w, False, False, 0)
        modes.pack_start(b, False, False, 0)
        box.pack_start(modes, False, False, 0)

        self.editor = CurveEditor(app.engine.frames, app.set_frames)
        self.hintlabel = Gtk.Label(xalign=0)
        self.editor.hint = self.hintlabel.set_text
        self.hintlabel.set_text("Drag points · double-click to add · right-click a point to delete")
        frame = Gtk.Frame(); frame.add(self.editor)
        box.pack_start(frame, True, True, 0)
        box.pack_start(self.hintlabel, False, False, 0)
        note = Gtk.Label(xalign=0, wrap=True, label=(
            "Brightness is relative to your normal level (100% = as you had it before Sparkle). "
            "Warm light and dimming in the evening are about sleep and comfort; the evidence that "
            "blue-light filtering itself reduces eye strain is weak."))
        note.get_style_context().add_class("dim-label")
        box.pack_start(note, False, False, 0)

        box.pack_start(Gtk.Separator(), False, False, 4)
        br = Gtk.Box(spacing=8)
        self.breaks = Gtk.CheckButton(label="Eye-break reminder every")
        self.breaks.connect("toggled", lambda c: self._updating or app.set_breaks(c.get_active()))
        self.minutes = Gtk.SpinButton.new_with_range(5, 120, 5)
        self.minutes.connect("value-changed", lambda s: self._updating or app.set_break_minutes(int(s.get_value())))
        for x in (self.breaks, self.minutes, Gtk.Label(label="minutes (look far away, blink fully)")):
            br.pack_start(x, False, False, 0)
        box.pack_start(br, False, False, 0)

        self.rand = Gtk.CheckButton(label="Random quote and image in each reminder (a changing notification is harder to tune out)")
        self.rand.connect("toggled", lambda c: self._updating or app.set_option("random_notifications", c.get_active()))
        self.instr = Gtk.CheckButton(label="Also add a short \"look far away and blink\" line")
        self.instr.connect("toggled", lambda c: self._updating or app.set_option("show_instruction", c.get_active()))
        dur = Gtk.Box(spacing=8)
        dur.pack_start(Gtk.Label(label="Keep reminder on screen for"), False, False, 0)
        self.secs = Gtk.SpinButton.new_with_range(0, 120, 5)
        self.secs.connect("value-changed", lambda s: self._updating or app.set_option("notification_seconds", int(s.get_value())))
        dur.pack_start(self.secs, False, False, 0)
        dur.pack_start(Gtk.Label(label="seconds (0 = GNOME default, a few seconds)"), False, False, 0)
        box.pack_start(dur, False, False, 0)
        test = Gtk.Button(label="Send test notification", halign=Gtk.Align.START)
        test.connect("clicked", lambda *_: app.test_notification())
        for x in (self.rand, self.instr, test):
            box.pack_start(x, False, False, 0)

        self.connect("delete-event", lambda *_: self.hide() or True)
        self.connect("key-press-event", lambda w, e: w.hide() if e.keyval == 65307 else None)
        self.refresh()

    def _time_row(self, row, label, cb):
        row.pack_start(Gtk.Label(label=label), False, False, 0)
        h = Gtk.SpinButton.new_with_range(0, 23, 1); h.set_wrap(True); h.set_width_chars(2)
        m = Gtk.SpinButton.new_with_range(0, 45, 15); m.set_wrap(True); m.set_width_chars(2)
        for x in (h, Gtk.Label(label=":"), m):
            row.pack_start(x, False, False, 0)
        row.pack_start(Gtk.Label(label="   "), False, False, 0)
        for x in (h, m):
            x.connect("value-changed", lambda *_: self._updating or cb())
        return h, m

    def _on_sleep(self):
        t = lambda hm: hm[0].get_value() + hm[1].get_value() / 60
        self.app.set_sleep_times(t(self.bed), t(self.wake))

    def _on_revert(self, _):
        d = Gtk.MessageDialog(transient_for=self, message_type=Gtk.MessageType.QUESTION,
                              buttons=Gtk.ButtonsType.OK_CANCEL, text="Replace the custom curve with a preset?")
        d.format_secondary_text("Pick the preset in the Schedule box afterwards; this discards your custom points.")
        if d.run() == Gtk.ResponseType.OK:
            self.app.discard_custom()
        d.destroy()

    def refresh(self):
        self._updating = True
        self.preset.set_active_id(self.app.cfg["preset"])
        for hm, v in ((self.bed, self.app.cfg["bedtime"]), (self.wake, self.app.cfg["wake"])):
            hm[0].set_value(int(v)); hm[1].set_value(round((v % 1) * 60 / 15) * 15 % 60)
        self.revert.set_sensitive(self.app.cfg["preset"] == "custom")
        if self.editor.drag is None:
            self.editor.set_frames(self.app.engine.frames)
        self.breaks.set_active(self.app.cfg["breaks"])
        self.minutes.set_value(self.app.cfg["break_minutes"])
        self.rand.set_active(self.app.cfg["random_notifications"])
        self.instr.set_active(self.app.cfg["show_instruction"])
        self.secs.set_value(self.app.cfg["notification_seconds"])
        self.instr.set_sensitive(self.app.cfg["random_notifications"])
        self.editor.queue_draw()
        self._updating = False
