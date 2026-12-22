"""`sparkle --doctor`: check that this system can run Sparkle and say what to fix."""
import os
import shutil
import subprocess

OK, WARN, FAIL = "ok", "warn", "FAIL"
APT = "sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0"


def _py_checks():
    out = []
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk  # noqa: F401
        out.append((OK, "GTK3 / PyGObject", "importable"))
    except Exception as e:
        out.append((FAIL, "GTK3 / PyGObject", f"{e}. Run with the system Python (/usr/bin/python3). Ubuntu/Debian: {APT}"))
    try:
        import cairo  # noqa: F401
        out.append((OK, "pycairo", "importable"))
    except Exception:
        out.append((FAIL, "pycairo", f"missing. Ubuntu/Debian: {APT}"))
    return out


def check_session(env=None):
    env = os.environ if env is None else env
    out = []
    desk = env.get("XDG_CURRENT_DESKTOP", "")
    out.append((OK if "GNOME" in desk.upper() else FAIL, "Desktop",
                desk or "unknown (Sparkle needs GNOME)"))
    st = env.get("XDG_SESSION_TYPE", "")
    out.append((OK if st == "wayland" else WARN, "Session type",
                st if st == "wayland" else (f"{st} (Sparkle is built and tested for Wayland)" if st else "unknown")))
    return out


def check_system(backlight_dir="/sys/class/backlight", geteuid=os.geteuid, which=shutil.which):
    out = []
    if geteuid() == 0:
        out.append((WARN, "User", "running as root; run Sparkle as your normal user"))
    try:
        bl = sorted(os.listdir(backlight_dir))
    except OSError:
        bl = []
    out.append((OK, "Backlight", ", ".join(bl)) if bl else
               (WARN, "Backlight", "none found: colour warmth works, brightness control will not"))
    out.append((OK if which("busctl") else WARN, "busctl", "found" if which("busctl") else "missing (second-launch panel opening needs systemd's busctl)"))
    return out


def _bus_checks():
    out = []
    try:
        from gi.repository import Gio
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        Gio.DBusProxy.new_sync(bus, 0, None, "org.gnome.Mutter.DisplayConfig", "/org/gnome/Mutter/DisplayConfig",
                               "org.gnome.Mutter.DisplayConfig", None).call_sync("GetResources", None, 0, 2000, None)
        out.append((OK, "Mutter DisplayConfig", "reachable (gamma control available)"))
    except Exception as e:
        out.append((FAIL, "Mutter DisplayConfig", f"not reachable ({e}); needs GNOME's Mutter"))
    try:
        r = subprocess.run(["gnome-extensions", "list", "--enabled"], capture_output=True, text=True, timeout=5)
        names = r.stdout.lower()
        if "appindicator" in names or "kstatusnotifier" in names:
            out.append((OK, "Tray (AppIndicator) extension", "enabled"))
        else:
            out.append((WARN, "Tray (AppIndicator) extension", "not enabled; the tray icon will not show. "
                        "Ubuntu has it built in; on other GNOME install 'AppIndicator and KStatusNotifierItem Support'"))
    except Exception:
        out.append((WARN, "Tray (AppIndicator) extension", "could not check"))
    return out


def run(print_fn=print):
    results = _py_checks() + check_session() + check_system()
    if not any(s == FAIL for s, _, _ in results[:2]):
        results += _bus_checks()
    for s, name, msg in results:
        print_fn(f"[{s:>4}] {name}: {msg}")
    bad = any(s == FAIL for s, _, _ in results)
    print_fn("Everything needed is present." if not bad else "Fix the FAIL items above, then run `sparkle --doctor` again.")
    return 1 if bad else 0
