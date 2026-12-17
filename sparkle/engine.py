"""State machine: AUTO follows the curve, MANUAL holds user values, OFF restores everything."""
import json
import os
import time
from pathlib import Path

from .core import curve

STATE_DIR = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "sparkle"
BACKLIGHT_FLOOR = 0.02   # fraction of max luminance below which we dim via gamma instead


class Engine:
    def __init__(self, gamma, backlight, nightlight, frames=None, state_dir=STATE_DIR):
        self.gamma, self.backlight, self.nightlight = gamma, backlight, nightlight
        self.frames = frames or curve.PRESETS["standard"]
        self.state_file = Path(state_dir) / "saved.json"
        self.mode = "off"
        self.manual = (curve.DAY_K, 1.0)
        self.orig = None

    # -- originals -------------------------------------------------------
    def _capture(self):
        if self.state_file.exists():          # crashed earlier: keep the true originals
            self.orig = json.loads(self.state_file.read_text())
            self.orig["luts"] = {int(k): v for k, v in self.orig["luts"].items()}
            return
        self.orig = {"raw": self.backlight.get(), "nightlight": self.nightlight.get_enabled(),
                     "luts": self.gamma.get_luts()}
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(self.orig))

    def _restore(self):
        self.gamma.set_luts(self.orig["luts"])
        self.backlight.set(self.orig["raw"])
        self.nightlight.set_enabled(self.orig["nightlight"])
        self.state_file.unlink(missing_ok=True)
        self.orig = None

    # -- modes -----------------------------------------------------------
    def start_auto(self, now=None):
        if self.orig is None:
            self._capture()
            self.nightlight.set_enabled(False)
        self.mode = "auto"
        self.tick(now)

    def set_manual(self, kelvin, scale):
        if self.orig is None:
            self._capture()
            self.nightlight.set_enabled(False)
        self.mode, self.manual = "manual", (kelvin, scale)
        self.tick()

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

    def tick(self, now=None):
        if self.mode == "off" or self.orig is None:
            return None
        kelvin, scale = self.current(now)
        lum = max(0.0, min(1.0, scale))
        base_frac = self.orig["raw"] / self.backlight.max
        target = base_frac * lum
        bl_frac = max(target, min(base_frac, BACKLIGHT_FLOOR))
        dim = 1.0 if bl_frac <= 0 else min(1.0, target / bl_frac)
        self.backlight.set(round(bl_frac * self.backlight.max))
        rgb = curve.kelvin_to_rgb(kelvin)
        norm = curve.kelvin_to_rgb(curve.DAY_K)
        rgb = tuple(min(1.0, a / n) if n else a for a, n in zip(rgb, norm))
        self.gamma.apply(self.orig["luts"], rgb, dim)
        return kelvin, scale
