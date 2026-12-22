"""Live engine test: deep-dim warm for 4s, check readback, then Off must restore exactly."""
import sys, time
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
from sparkle.__main__ import build
e = build()
before = (e.backlight.get(), e.nightlight.get_enabled(), e.gamma.get_luts())
e.set_manual(2700, 0.4)
print("during:", e.backlight.get(), "nightlight", e.nightlight.get_enabled(), "b[-1]", e.gamma.get_luts()[0][2][-1])
time.sleep(4)
e.off()
after = (e.backlight.get(), e.nightlight.get_enabled(), e.gamma.get_luts())
print("restored exactly:", before == after, before[0], after[0])
