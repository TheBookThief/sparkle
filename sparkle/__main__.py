import argparse
import json
import sys
from .engine import Engine, STATE_DIR


def build():
    from .backends.gamma import MutterGamma
    from .backends.backlight import LogindBacklight
    from .backends.nightlight import NightLight
    return Engine(MutterGamma(), LogindBacklight(), NightLight())


def _exec_lines():
    """Desktop-entry Exec (and Path for a source checkout). Prefer the installed `sparkle` script."""
    import shutil
    from pathlib import Path
    exe = shutil.which("sparkle")
    if exe:
        return f"Exec={exe}\n"
    root = Path(__file__).resolve().parent.parent
    return f"Exec=/usr/bin/python3 -m sparkle\nPath={root}\n"


def main(argv=None):
    p = argparse.ArgumentParser(prog="sparkle")
    p.add_argument("--reset", action="store_true", help="restore gamma, brightness and Night Light from saved state, then exit")
    p.add_argument("--status", action="store_true")
    p.add_argument("--once", action="store_true", help="apply the schedule once and exit (debug)")
    p.add_argument("--test-notification", action="store_true", help="send one break notification now")
    p.add_argument("--art-sheet", metavar="PNG", help="write a contact sheet of all notification images")
    p.add_argument("--version", action="store_true")
    p.add_argument("--doctor", action="store_true", help="check that this system can run Sparkle")
    p.add_argument("--install-launcher", action="store_true", help="add Sparkle to the app search/launcher")
    p.add_argument("--install-autostart", action="store_true", help="start Sparkle at login")
    p.add_argument("--uninstall-autostart", action="store_true")
    a = p.parse_args(argv)
    if a.version:
        from . import __version__
        print("sparkle", __version__); return 0
    if a.doctor:
        from .doctor import run
        return run()
    if a.art_sheet:
        from .notify_art import contact_sheet
        print(contact_sheet(a.art_sheet)); return 0
    if a.test_notification:
        from . import config
        from .breaks import send
        send(config.load(), wait=True); print("sent"); return 0
    if a.install_launcher:
        from pathlib import Path
        f = Path.home() / ".local/share/applications/sparkle.desktop"
        f.parent.mkdir(parents=True, exist_ok=True)
        pkg = Path(__file__).resolve().parent
        import shutil
        icon_dir = Path.home() / ".local/share/icons/hicolor/scalable/apps"
        icon_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy(pkg / "icons/hicolor/scalable/apps/sparkle.svg", icon_dir / "sparkle.svg")
        f.write_text("[Desktop Entry]\nType=Application\nName=Sparkle\nComment=Automatic display brightness and warmth\n"
                     f"{_exec_lines()}Icon=sparkle\nTerminal=false\n"
                     "Categories=Utility;Settings;\nKeywords=brightness;night;warm;eyes;flux;\n")
        print("installed", f); return 0
    if a.install_autostart or a.uninstall_autostart:
        from pathlib import Path
        f = Path.home() / ".config/autostart/sparkle.desktop"
        if a.uninstall_autostart:
            f.unlink(missing_ok=True); print("removed", f); return 0
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("[Desktop Entry]\nType=Application\nName=Sparkle\nComment=Automatic display brightness and warmth\n"
                     f"{_exec_lines()}X-GNOME-Autostart-Delay=5\nX-GNOME-Autostart-enabled=true\n")
        print("installed", f); return 0
    if a.status:
        print("saved originals:", (STATE_DIR / "saved.json").exists())
        return 0
    if a.reset:
        eng = build()
        if not eng.state_file.exists():
            print("nothing to restore"); return 0
        eng._capture(); eng._restore(); print("restored"); return 0
    if a.once:
        eng = build()
        eng.start_auto(); print(eng.current()); return 0
    import fcntl, os
    lock = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "sparkle.lock"), "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        import subprocess
        lock.seek(0); pid = lock.read().strip()
        subprocess.run(["busctl", "--user", "call", f"org.kde.StatusNotifierItem-{pid}-1", "/StatusNotifierItem",
                        "org.kde.StatusNotifierItem", "Activate", "ii", "0", "0"], capture_output=True)
        print("Sparkle is already running; opened its panel"); return 1
    lock.truncate(0); lock.write(str(os.getpid())); lock.flush()
    from .app import run
    run(build()); return 0


if __name__ == "__main__":
    sys.exit(main())
