"""Pure time -> (temperature, brightness scale) schedule. No I/O."""
from dataclasses import dataclass

DAY_K = 6500


@dataclass(frozen=True)
class Keyframe:
    hour: float      # 0 <= hour < 24
    kelvin: float
    scale: float     # brightness multiplier vs. the user's daytime brightness (1.0 = as is)


# Science-based presets, anchored on bedtime and wake time instead of fixed clock times.
# Basis (docs/research.md): Brown et al. 2022 consensus -- from >=3 h before bed, melanopic EDI at the eye
# should be <=10 lux; sleeping environment <=1 lux; daytime >=250 lux. A bright white screen alone can supply
# >60 melanopic lux, so the pre-sleep target needs both a spectrum depleted in short wavelengths (warm
# shift, roughly halving melanopic content) AND a lower luminance. Estimated scales below are therefore
# ~0.35-0.45 at the start of the evening window and lower toward bedtime. The absolute lux depends on the
# user's display and room, so these are the best default direction, not a measurement.
# level: (kelvin, scale) at bed-3h, at bed-1h, and overnight.
LEVELS = {
    "gentle":   ((3800, 0.70), (3200, 0.55), (2700, 0.40)),   # softer than the consensus; for people who need more light
    "standard": ((3000, 0.45), (2700, 0.35), (2400, 0.20)),   # consensus-aligned
    "strong":   ((2700, 0.35), (2400, 0.25), (2000, 0.12)),   # strict: aims for the 1 lux sleep target
}
DEFAULT_BEDTIME, DEFAULT_WAKE = 23.0, 7.0
EVENING_LEAD = 3.0        # hours before bedtime when the evening limit starts (Brown 2022: "at least 3 hours")
MORNING_RAMP = 1.0        # hours after waking to return to full daytime light


def preset_frames(name, bedtime=DEFAULT_BEDTIME, wake=DEFAULT_WAKE):
    (k3, s3), (k1, s1), (kn, sn) = LEVELS[name]
    h = lambda x: x % 24
    return [Keyframe(h(wake), kn, sn), Keyframe(h(wake + MORNING_RAMP), DAY_K, 1.0),
            Keyframe(h(bedtime - EVENING_LEAD - 1), DAY_K, 1.0), Keyframe(h(bedtime - EVENING_LEAD), k3, s3),
            Keyframe(h(bedtime - 1), k1, s1), Keyframe(h(bedtime), kn, sn)]


PRESETS = {n: preset_frames(n) for n in LEVELS}


def _smooth(t: float) -> float:
    return t * t * (3 - 2 * t)


def evaluate(frames, hour: float):
    """Interpolate the cyclic keyframe list at `hour` (0-24). Returns (kelvin, scale)."""
    hour %= 24
    pts = sorted(((f.hour, f.kelvin, f.scale) for f in frames), key=lambda p: p[0])
    # cyclic: previous = last point shifted -24, next = first point shifted +24
    ext = [(pts[-1][0] - 24, pts[-1][1], pts[-1][2])] + pts + [(pts[0][0] + 24, pts[0][1], pts[0][2])]
    for (h0, k0, s0), (h1, k1, s1) in zip(ext, ext[1:]):
        if h0 <= hour <= h1:
            if h1 == h0:
                return k1, s1
            t = _smooth((hour - h0) / (h1 - h0))
            return k0 + (k1 - k0) * t, s0 + (s1 - s0) * t
    return pts[0][1], pts[0][2]


def kelvin_to_rgb(k: float):
    """Approximate blackbody -> (r, g, b) multipliers in 0..1, normalised so 6500K ~ (1,1,1)."""
    t = max(1000.0, min(40000.0, k)) / 100.0

    def c(v):
        return max(0.0, min(255.0, v)) / 255.0
    r = 255 if t <= 66 else 329.698727446 * (t - 60) ** -0.1332047592
    import math
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * (t - 60) ** -0.0755148492
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    return c(r), c(g), c(b)


# --- editing helpers (used by the settings curve editor; pure and unit-tested) ---------------
MIN_K, MAX_K, MIN_SCALE = 1900, 6500, 0.05
MIN_POINTS = 3


def normalize(frames):
    """Sort by hour and drop duplicate hours (presets repeat the first point to close the loop)."""
    out = []
    for f in sorted(frames, key=lambda f: f.hour):
        if not out or abs(out[-1].hour - f.hour) > 1e-6:
            out.append(Keyframe(f.hour % 24 if f.hour >= 24 else f.hour, f.kelvin, f.scale))
    return out


def move(frames, i, hour=None, kelvin=None, scale=None):
    """Return a new list with point i changed; hour is clamped between its neighbours (no crossing)."""
    f = frames[i]
    lo = frames[i - 1].hour + 0.05 if i > 0 else 0.0
    hi = frames[i + 1].hour - 0.05 if i < len(frames) - 1 else 23.95
    h = f.hour if hour is None else max(lo, min(hi, hour))
    k = f.kelvin if kelvin is None else max(MIN_K, min(MAX_K, kelvin))
    s = f.scale if scale is None else max(MIN_SCALE, min(1.0, scale))
    return frames[:i] + [Keyframe(h, k, s)] + frames[i + 1:]


def insert(frames, hour):
    k, s = evaluate(frames, hour)
    return normalize(frames + [Keyframe(hour, k, s)])


def remove(frames, i):
    return frames if len(frames) <= MIN_POINTS else frames[:i] + frames[i + 1:]


def to_json(frames):
    return [[f.hour, f.kelvin, f.scale] for f in frames]


def from_json(data):
    return normalize([Keyframe(float(h), float(k), float(s)) for h, k, s in data])
