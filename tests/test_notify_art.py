import struct

from sparkle import notify_art


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", head[16:24])


def test_every_glyph_renders_128_png(tmp_path):
    for i, g in enumerate(notify_art.GLYPHS):
        p = tmp_path / f"{i}.png"
        notify_art.render_surface(i, g).write_to_png(str(p))
        assert png_size(p) == (128, 128)


def test_seed_is_deterministic(tmp_path):
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    notify_art.render_surface(7).write_to_png(str(a)); notify_art.render_surface(7).write_to_png(str(b))
    assert a.read_bytes() == b.read_bytes()


def test_cache_is_pruned(tmp_path):
    for _ in range(notify_art.KEEP + 5):
        notify_art.render(directory=tmp_path)
    assert len(list(tmp_path.glob("n*.png"))) == notify_art.KEEP


def test_compose_falls_back_when_no_quotes(tmp_path):
    from sparkle import breaks
    assert breaks.compose(True, quotes=[]) == (*breaks.MSG, None)
    assert breaks.compose(False) == (*breaks.MSG, None)
