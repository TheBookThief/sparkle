import time
from sparkle.engine import Engine


class FG:
    def __init__(s): s.luts = {0: [[0, 65535]] * 3}; s.last = None
    def get_luts(s): return s.luts
    def set_luts(s, l): s.last = l
    def apply(s, base, rgb, dim):
        s.last = (rgb, dim); s.applies = getattr(s, 'applies', 0) + 1
        return None


class FB:
    max = 1000
    def __init__(s): s.raw = 750
    def get(s): return s.raw
    def set(s, r): s.raw = r


class FN:
    def __init__(s): s.on = True
    def get_enabled(s): return s.on
    def set_enabled(s, v): s.on = v


def mk(tmp_path):
    g, b, n = FG(), FB(), FN()
    return Engine(g, b, n, state_dir=tmp_path), g, b, n


def test_off_restores_everything(tmp_path):
    e, g, b, n = mk(tmp_path)
    e.set_manual(2700, 0.5)
    assert n.on is False and b.raw != 750 and (tmp_path / "saved.json").exists()
    e.off()
    assert (n.on, b.raw, g.last) == (True, 750, {0: [[0, 65535]] * 3})
    assert not (tmp_path / "saved.json").exists()


def test_reset_is_defaults(tmp_path):
    e, g, b, n = mk(tmp_path)
    e.set_manual(2700, 0.3)
    e.reset()
    assert b.raw == 750 and g.last[1] == 1.0


def test_deep_dim_uses_gamma_below_floor(tmp_path):
    e, g, b, n = mk(tmp_path)
    e.set_manual(6500, 0.01)       # 0.75 * 0.01 = 0.75% < 2% floor
    assert b.raw == 20 and g.last[1] < 0.5


def test_tick_skips_redundant_writes(tmp_path):
    e, g, b, n = mk(tmp_path)
    e.start_auto(now=time.mktime((2026, 1, 1, 12, 0, 0, 0, 0, -1)))     # midday: neutral
    n0 = g.applies
    for _ in range(5):
        e.tick(now=time.mktime((2026, 1, 1, 12, 0, 30, 0, 0, -1)))
    assert g.applies == n0                      # nothing changed -> no gamma writes
    e.tick(now=time.mktime((2026, 1, 1, 23, 30, 0, 0, 0, -1)))
    assert g.applies == n0 + 1                  # big change -> exactly one write
