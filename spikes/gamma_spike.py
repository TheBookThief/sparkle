#!/usr/bin/python3
"""Spike: verify Mutter SetCrtcGamma and logind SetBrightness work without root."""
import time
from gi.repository import Gio, GLib

bus = Gio.bus_get_sync(Gio.BusType.SESSION)
def mc(method, args, sig):
    return bus.call_sync("org.gnome.Mutter.DisplayConfig", "/org/gnome/Mutter/DisplayConfig",
        "org.gnome.Mutter.DisplayConfig", method, GLib.Variant(sig, args) if args is not None else None,
        None, Gio.DBusCallFlags.NONE, -1, None)

res = mc("GetResources", None, None).unpack()
serial, crtcs = res[0], res[1]
crtc = crtcs[0][0]
r, g, b = mc("GetCrtcGamma", (serial, crtc), "(uu)").unpack()
print("serial", serial, "crtc", crtc, "lut size", len(r), "r[-1]", r[-1])

def apply(mult):
    mr, mg, mb = mult
    mc("SetCrtcGamma", (serial, crtc, [int(v*mr) for v in r], [int(v*mg) for v in g], [int(v*mb) for v in b]), "(uuaqaqaq)")

apply((1.0, 0.75, 0.45)); rb = mc("GetCrtcGamma", (serial, crtc), "(uu)").unpack()
print("after set: b[-1] =", rb[2][-1], "(orig", b[-1], ")")
time.sleep(3)
mc("SetCrtcGamma", (serial, crtc, r, g, b), "(uuaqaqaq)")
rb = mc("GetCrtcGamma", (serial, crtc), "(uu)").unpack()
print("restored exact:", list(rb[0]) == list(r) and list(rb[1]) == list(g) and list(rb[2]) == list(b))

# logind: set brightness to its current value (no visible change) to test permission
sysb = Gio.bus_get_sync(Gio.BusType.SYSTEM)
cur = int(open("/sys/class/backlight/intel_backlight/brightness").read())
sysb.call_sync("org.freedesktop.login1", "/org/freedesktop/login1/session/auto", "org.freedesktop.login1.Session",
    "SetBrightness", GLib.Variant("(ssu)", ("backlight", "intel_backlight", cur)), None, Gio.DBusCallFlags.NONE, -1, None)
print("logind SetBrightness ok at", cur)
