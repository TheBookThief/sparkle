"""24h schedule graph: drag points, double-click to add, right-click to delete."""
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

from ..core import curve  # noqa: E402

L, R, T, B = 52, 52, 16, 50
WARM_RGB, BRIGHT_RGB = (0.95, 0.55, 0.15), (0.30, 0.55, 0.95)
HIT = 12


class CurveEditor(Gtk.DrawingArea):
    def __init__(self, frames, on_change):
        super().__init__()
        self.frames, self.on_change = curve.normalize(frames), on_change
        self.mode = "warmth"            # which curve the handles edit: "warmth" | "brightness"
        self.drag = None
        self.hint = lambda text: None
        self.set_size_request(640, 300)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK)
        self.connect("draw", self._draw)
        self.connect("button-press-event", self._press)
        self.connect("button-release-event", self._release)
        self.connect("motion-notify-event", self._motion)

    # -- geometry --------------------------------------------------------
    def _box(self):
        a = self.get_allocation()
        return a.width - L - R, a.height - T - B

    def _x(self, h):
        return L + h / 24 * self._box()[0]

    def _hour(self, x):
        return max(0.0, min(23.95, (x - L) / self._box()[0] * 24))

    def _yk(self, k):
        return T + (1 - (k - curve.MIN_K) / (curve.MAX_K - curve.MIN_K)) * self._box()[1]

    def _ys(self, s):
        return T + (1 - (s - curve.MIN_SCALE) / (1 - curve.MIN_SCALE)) * self._box()[1]

    def _y(self, f):
        return self._yk(f.kelvin) if self.mode == "warmth" else self._ys(f.scale)

    def _value_from_y(self, y):
        t = 1 - (y - T) / self._box()[1]
        if self.mode == "warmth":
            return {"kelvin": round((curve.MIN_K + t * (curve.MAX_K - curve.MIN_K)) / 50) * 50}
        return {"scale": round((curve.MIN_SCALE + t * (1 - curve.MIN_SCALE)) * 100) / 100}

    def _nearest(self, x, y):
        best = None
        for i, f in enumerate(self.frames):
            d = ((self._x(f.hour) - x) ** 2 + (self._y(f) - y) ** 2) ** 0.5
            if d <= HIT and (best is None or d < best[0]):
                best = (d, i)
        return best[1] if best else None

    # -- drawing ---------------------------------------------------------
    def _draw(self, w, cr):
        pw, ph = self._box()
        cr.set_source_rgb(0.12, 0.12, 0.14)
        cr.paint()
        cr.set_font_size(11)
        # colour strip: what the screen looks like through the day
        for px in range(0, int(pw), 2):
            k, s = curve.evaluate(self.frames, px / pw * 24)
            rgb = curve.kelvin_to_rgb(k)
            norm = curve.kelvin_to_rgb(curve.DAY_K)
            cr.set_source_rgb(*[min(1, a / n) * (0.25 + 0.75 * s) for a, n in zip(rgb, norm)])
            cr.rectangle(L + px, T + ph + 10, 2, 14)
            cr.fill()
        # grid + labels
        cr.set_line_width(1)
        for h in range(0, 25, 3):
            cr.set_source_rgba(1, 1, 1, 0.12)
            cr.move_to(self._x(h) + .5, T); cr.line_to(self._x(h) + .5, T + ph); cr.stroke()
            cr.set_source_rgba(1, 1, 1, 0.6)
            cr.move_to(self._x(h) - 12, T + ph + 40); cr.show_text(f"{h % 24:02d}:00")
        for k in range(2000, 6501, 1000):
            cr.set_source_rgba(1, 1, 1, 0.12)
            cr.move_to(L, self._yk(k) + .5); cr.line_to(L + pw, self._yk(k) + .5); cr.stroke()
            cr.set_source_rgba(*WARM_RGB, 0.9)
            cr.move_to(4, self._yk(k) + 4); cr.show_text(f"{k}K")
        for p in (10, 25, 50, 75, 100):
            cr.set_source_rgba(*BRIGHT_RGB, 0.9)
            cr.move_to(L + pw + 8, self._ys(p / 100) + 4); cr.show_text(f"{p}%")
        # curves
        for name, rgb, fy in (("warmth", WARM_RGB, lambda k, s: self._yk(k)),
                              ("brightness", BRIGHT_RGB, lambda k, s: self._ys(s))):
            cr.set_source_rgba(*rgb, 1 if name == self.mode else 0.45)
            cr.set_line_width(2.5 if name == self.mode else 1.5)
            for px in range(0, int(pw) + 1, 3):
                k, s = curve.evaluate(self.frames, px / pw * 24)
                (cr.move_to if px == 0 else cr.line_to)(L + px, fy(k, s))
            cr.stroke()
        # now marker
        t = time.localtime()
        nx = self._x(t.tm_hour + t.tm_min / 60)
        cr.set_source_rgba(1, 1, 1, 0.7); cr.set_dash([4, 4]); cr.set_line_width(1)
        cr.move_to(nx, T); cr.line_to(nx, T + ph); cr.stroke(); cr.set_dash([])
        # handles
        rgb = WARM_RGB if self.mode == "warmth" else BRIGHT_RGB
        for i, f in enumerate(self.frames):
            cr.arc(self._x(f.hour), self._y(f), 7 if i == self.drag else 5.5, 0, 6.2832)
            cr.set_source_rgb(*rgb); cr.fill_preserve()
            cr.set_source_rgb(1, 1, 1); cr.set_line_width(1.5); cr.stroke()

    # -- interaction -----------------------------------------------------
    def _describe(self, f):
        return f"{int(f.hour):02d}:{int(round((f.hour % 1) * 60)) % 60:02d} · {int(f.kelvin)} K · {int(round(f.scale * 100))}%"

    def _press(self, w, e):
        i = self._nearest(e.x, e.y)
        if e.button == 3 and i is not None:
            self.frames = curve.remove(self.frames, i); self.queue_draw(); self.on_change(self.frames)
        elif e.button == 1 and e.type == Gdk.EventType._2BUTTON_PRESS and i is None:
            self.frames = curve.insert(self.frames, round(self._hour(e.x) * 12) / 12)
            self.queue_draw(); self.on_change(self.frames)
        elif e.button == 1 and i is not None:
            self.drag = i
        return True

    def _motion(self, w, e):
        if self.drag is not None:
            h = round(self._hour(e.x) * 12) / 12           # 5-minute steps
            self.frames = curve.move(self.frames, self.drag, hour=h, **self._value_from_y(e.y))
            self.hint(self._describe(self.frames[self.drag]))
            self.queue_draw()
        else:
            i = self._nearest(e.x, e.y)
            self.hint(self._describe(self.frames[i]) if i is not None else
                      "Drag points · double-click to add · right-click a point to delete")
        return True

    def _release(self, w, e):
        if self.drag is not None:
            self.drag = None
            self.queue_draw()
            self.on_change(self.frames)
        return True

    def set_frames(self, frames):
        self.frames = curve.normalize(frames)
        self.queue_draw()

    def set_mode(self, mode):
        self.mode = mode
        self.queue_draw()
