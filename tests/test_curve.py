from sparkle.core import curve


def test_day_is_neutral():
    for name, fr in curve.PRESETS.items():
        k, s = curve.evaluate(fr, 12)
        assert (k, s) == (6500, 1.0), name


def test_night_and_midnight_wrap():
    k, s = curve.evaluate(curve.PRESETS["standard"], 0)
    assert (k, s) == (2900, 0.5)
    k1, _ = curve.evaluate(curve.PRESETS["standard"], 23.99)
    k2, _ = curve.evaluate(curve.PRESETS["standard"], 0.01)
    assert abs(k1 - k2) < 5


def test_monotonic_ramp():
    ks = [curve.evaluate(curve.PRESETS["standard"], h / 10)[0] for h in range(190, 226)]
    assert all(a >= b for a, b in zip(ks, ks[1:]))


def test_kelvin_rgb():
    r, g, b = curve.kelvin_to_rgb(2700)
    assert r > g > b
    assert min(curve.kelvin_to_rgb(6500)) > 0.97
