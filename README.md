# Sparkle

Personal GNOME/Wayland app that automatically adjusts display brightness and color warmth by time of day, with a tray panel, an Off switch and Reset. See `docs/`.

Run (needs the system Python for GTK): `/usr/bin/python3 -m sparkle`
Emergency restore: `/usr/bin/python3 -m sparkle --reset`
Tests: `.venv/bin/python -m pytest` (venv: `/usr/bin/python3 -m venv .venv --system-site-packages && .venv/bin/pip install pytest`)

Status: core, tray icon and small panel working; settings window, autostart and curve editor still to do.
