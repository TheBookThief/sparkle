"""Color/dim via Mutter's SetCrtcGamma (works on Wayland, no root)."""
from gi.repository import Gio, GLib

_NAME, _PATH, _IFACE = ("org.gnome.Mutter.DisplayConfig",) * 1 + ("/org/gnome/Mutter/DisplayConfig", "org.gnome.Mutter.DisplayConfig")


class MutterGamma:
    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)

    def _call(self, method, args=None, sig=None):
        return self.bus.call_sync(_NAME, _PATH, _IFACE, method,
                                  GLib.Variant(sig, args) if sig else None, None,
                                  Gio.DBusCallFlags.NONE, -1, None)

    def _crtcs(self):
        res = self._call("GetResources").unpack()
        return res[0], [c[0] for c in res[1]]

    def get_luts(self):
        serial, crtcs = self._crtcs()
        return {c: [list(x) for x in self._call("GetCrtcGamma", (serial, c), "(uu)").unpack()] for c in crtcs}

    def set_luts(self, luts):
        serial, crtcs = self._crtcs()
        for c in crtcs:
            if c in luts:
                r, g, b = luts[c]
                self._call("SetCrtcGamma", (serial, c, r, g, b), "(uuaqaqaq)")

    def apply(self, base_luts, rgb, dim):
        """Scale each channel of `base_luts` by rgb[i]*dim."""
        out = {c: [[int(v * m * dim) for v in ch] for ch, m in zip(lut, rgb)] for c, lut in base_luts.items()}
        self.set_luts(out)
        return out
