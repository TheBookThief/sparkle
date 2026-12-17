"""State machine: AUTO follows the curve, MANUAL holds user values, OFF restores everything."""
import json
import os
import time
from pathlib import Path

from .core import curve

STATE_DIR = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "sparkle"
BACKLIGHT_FLOOR = 0.02   # fraction of max luminance below which we dim via gamma instead
GAIN_STEP = 0.01         # re-write the gamma LUT only when a channel gain moved by >= 1%
RAW_STEP = 0.004         # re-write the backlight only when it moved by >= 0.4% of max


def identity_luts(live):
    """Neutral ramps with the same CRTC ids and sizes as the live ones.

    Never use the live LUT as the reference: while GNOME Night Light is active (or fading) it is tinted, and
    scaling a tinted ramp double-tints the screen and makes the result depend on when Sparkle was started."""
    out = {}
    for crtc, lut in live.items():
        n = len(lut[0])
        ramp = [round(i * 65535 / (n - 1)) for i in range(n)]
        out[crtc] = [list(ramp), list(ramp), list(ramp)]
    return out


class Engine:
    def __init__(self, gamma, backlight, nightlight, frames=None, state_dir=STATE_DIR):
        self.gamma, self.backlight, self.nightlight = gamma, backlight, nightlight
        self.frames = frames or curve.PRESETS["standard"]
        self.state_file = Path(state_dir) / "saved.json"
        self.mode = "off"
        self.manual = (curve.DAY_K, 1.0)
        self.orig = None
        self._last = self._expected = None

    # -- originals -------------------------------------------------------
    def _capture(self):
        if self.state_file.exists():          # crashed earlier: keep the true originals
            self.orig = json.loads(self.state_file.read_text())
            self.orig["luts"] = identity_luts(self.gamma.get_luts())
            return
        self.orig = {"raw": self.backlight.get(), "nightlight": self.nightlight.get_enabled(),
                     "luts": identity_luts(self.gamma.get_luts())}
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(self.orig))

    def _restore(self):
        self.gamma.set_luts(self.orig["luts"])
        self.backlight.set(self.orig["raw"])
        self.nightlight.set_enabled(self.orig["nightlight"])
        self.state_file.unlink(missing_ok=True)
        self.orig = None
        self._last = self._expected = None

    # -- modes -----------------------------------------------------------
    def start_auto(self, now=None):
        if self.orig is None:
            self._capture()
            self.nightlight.set_enabled(False)
        self.mode = "auto"
        self.tick(now, force=True)

    def set_manual(self, kelvin, scale):
        if self.orig is None:
            self._capture()
            self.nightlight.set_enabled(False)
        self.mode, self.manual = "manual", (kelvin, scale)
        self.tick(force=True)

    def reset(self):
        """Back to as-is values, but keep Sparkle controlling (manual, defaults)."""
        self.set_manual(curve.DAY_K, 1.0)

    def off(self):
        if self.orig is not None:
            self._restore()
        self.mode = "off"

    # -- apply -----------------------------------------------------------
    def current(self, now=None):
        if self.mode == "manual":
            return self.manual
        t = time.localtime(now) if now is not None else time.localtime()
        return curve.evaluate(self.frames, t.tm_hour + t.tm_min / 60 + t.tm_sec / 3600)

    def tick(self, now=None, force=False):
        """Apply the schedule. Writes to the panel only when something visibly changed (or `force`, or the
        gamma was reset by someone else): redundant backlight/gamma writes can cause flicker on some panels."""
        if self.mode == "off" or self.orig is None:
            return None
        kelvin, scale = self.current(now)
        lum = max(0.0, min(1.0, scale))
        base_frac = self.orig["raw"] / self.backlight.max
        target = base_frac * lum
        bl_frac = max(target, min(base_frac, BACKLIGHT_FLOOR))
        dim = 1.0 if bl_frac <= 0 else min(1.0, target / bl_frac)
        raw = round(bl_frac * self.backlight.max)
        rgb = curve.kelvin_to_rgb(kelvin)
        norm = curve.kelvin_to_rgb(curve.DAY_K)
        rgb = tuple(min(1.0, a / n) if n else a for a, n in zip(rgb, norm))
        gain = tuple(c * dim for c in rgb)

        last = self._last
        external = False
        if last is not None and self._expected is not None and not force:
            external = self.gamma.get_luts() != self._expected      # someone reset/changed the gamma
        if force or last is None or external or max(abs(a - b) for a, b in zip(gain, last["gain"])) >= GAIN_STEP:
            self._expected = self.gamma.apply(self.orig["luts"], rgb, dim)
            self._log(f"gamma gain={tuple(round(g, 3) for g in gain)} {'(external reset)' if external else ''}")
            gain_applied = gain
        else:
            gain_applied = last["gain"]
        if force or last is None or abs(raw - last["raw"]) >= self.backlight.max * RAW_STEP or external:
            self.backlight.set(raw)
            self._log(f"backlight raw={raw}")
            raw_applied = raw
        else:
            raw_applied = last["raw"]
        self._last = {"gain": gain_applied, "raw": raw_applied}
        return kelvin, scale

    def _log(self, msg):
        if os.environ.get("SPARKLE_DEBUG"):
            print(time.strftime("%H:%M:%S"), "sparkle:", msg, flush=True)
