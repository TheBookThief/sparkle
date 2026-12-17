import argparse
import json
import sys
from .engine import Engine, STATE_DIR


def build():
    from .backends.gamma import MutterGamma
    from .backends.backlight import LogindBacklight
    from .backends.nightlight import NightLight
    return Engine(MutterGamma(), LogindBacklight(), NightLight())


def main(argv=None):
    p = argparse.ArgumentParser(prog="sparkle")
    p.add_argument("--reset", action="store_true", help="restore gamma, brightness and Night Light from saved state, then exit")
    p.add_argument("--status", action="store_true")
    p.add_argument("--once", action="store_true", help="apply the schedule once and exit (debug)")
    a = p.parse_args(argv)
    eng = build()
    if a.status:
        print("saved originals:" , (STATE_DIR / "saved.json").exists())
        return 0
    if a.reset:
        if not eng.state_file.exists():
            print("nothing to restore"); return 0
        eng._capture(); eng._restore(); print("restored"); return 0
    if a.once:
        eng.start_auto(); print(eng.current()); return 0
    from .app import run
    run(eng); return 0


if __name__ == "__main__":
    sys.exit(main())
