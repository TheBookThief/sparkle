from sparkle import doctor, quotes


def test_session_ok():
    r = doctor.check_session({"XDG_CURRENT_DESKTOP": "ubuntu:GNOME", "XDG_SESSION_TYPE": "wayland"})
    assert [s for s, _, _ in r] == [doctor.OK, doctor.OK]


def test_session_wrong_desktop_and_x11():
    r = doctor.check_session({"XDG_CURRENT_DESKTOP": "KDE", "XDG_SESSION_TYPE": "x11"})
    assert r[0][0] == doctor.FAIL and r[1][0] == doctor.WARN


def test_system_root_and_no_backlight(tmp_path):
    r = doctor.check_system(str(tmp_path), geteuid=lambda: 0, which=lambda n: None)
    s = {n: st for st, n, _ in r}
    assert s["User"] == doctor.WARN and s["Backlight"] == doctor.WARN and s["busctl"] == doctor.WARN


def test_system_backlight_found(tmp_path):
    (tmp_path / "intel_backlight").mkdir()
    r = doctor.check_system(str(tmp_path), geteuid=lambda: 1000, which=lambda n: "/x")
    assert all(st == doctor.OK for st, _, _ in r)


def test_package_data_present():
    assert quotes.DATA.exists()
    from sparkle import sni
    import os
    assert os.path.exists(os.path.join(sni.ICON_DIR, "hicolor/scalable/status/sparkle-on-symbolic.svg"))
