import pytest
from sparkle.core import curve


def test_day_is_neutral():
    for name, fr in curve.PRESETS.items():
        k, s = curve.evaluate(fr, 12)
        assert (k, s) == (6500, 1.0), name


def test_night_and_midnight_wrap():
    k, s = curve.evaluate(curve.PRESETS["standard"], 0)
    assert (k, s) == (2400, 0.20)
    k1, _ = curve.evaluate(curve.PRESETS["standard"], 23.99)
    k2, _ = curve.evaluate(curve.PRESETS["standard"], 0.01)
    assert abs(k1 - k2) < 5


def test_monotonic_ramp():
    ks = [curve.evaluate(curve.PRESETS["standard"], h / 10)[0] for h in range(190, 231)]
    assert all(a >= b for a, b in zip(ks, ks[1:]))


def test_kelvin_rgb():
    r, g, b = curve.kelvin_to_rgb(2700)
    assert r > g > b
    assert min(curve.kelvin_to_rgb(6500)) > 0.97


def test_normalize_dedupes_closing_point():
    fr = curve.normalize(curve.PRESETS["standard"])
    hours = [f.hour for f in fr]
    assert hours == sorted(set(hours)) and len(fr) == 6


def test_move_clamps_between_neighbours_and_limits():
    fr = curve.normalize(curve.PRESETS["standard"])
    out = curve.move(fr, 2, hour=99, kelvin=100, scale=5)
    assert fr[2].hour < out[2].hour < fr[3].hour
    assert out[2].kelvin == curve.MIN_K and out[2].scale == 1.0


def test_insert_keeps_curve_shape_and_remove_has_floor():
    fr = curve.normalize(curve.PRESETS["standard"])
    fr2 = curve.insert(fr, 21.0)
    assert len(fr2) == 7
    assert abs(curve.evaluate(fr2, 21.0)[0] - curve.evaluate(fr, 21.0)[0]) < 1e-6
    small = fr2
    for _ in range(6):
        small = curve.remove(small, 0)
    assert len(small) == curve.MIN_POINTS


def test_json_roundtrip():
    fr = curve.normalize(curve.PRESETS["strong"])
    assert curve.from_json(curve.to_json(fr)) == fr


def test_evening_limit_starts_three_hours_before_bed():
    for bed in (22.0, 23.0, 0.5, 1.5):
        fr = curve.preset_frames("standard", bedtime=bed, wake=7.0)
        k, s = curve.evaluate(fr, (bed - curve.EVENING_LEAD) % 24)
        assert k == pytest.approx(3000) and s == pytest.approx(0.45)
        assert curve.evaluate(fr, (bed - 5) % 24) == (6500, 1.0)
        k, s = curve.evaluate(fr, bed % 24)
        assert k == pytest.approx(2400) and s == pytest.approx(0.20)


def test_presets_get_darker_in_order():
    s = [curve.evaluate(curve.PRESETS[n], 23.0)[1] for n in ("gentle", "standard", "strong")]
    assert s == sorted(s, reverse=True)
