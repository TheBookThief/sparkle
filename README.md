# Sparkle

Personal GNOME/Wayland app that automatically adjusts display brightness and color warmth by time of day, with a tray panel, an Off switch and Reset. See `docs/`.

Run (needs the system Python for GTK): `/usr/bin/python3 -m sparkle`
Emergency restore: `/usr/bin/python3 -m sparkle --reset`
Tests: `.venv/bin/python -m pytest` (venv: `/usr/bin/python3 -m venv .venv --system-site-packages && .venv/bin/pip install pytest`)

Launcher entry (app search): `/usr/bin/python3 -m sparkle --install-launcher`.

Random quotes and images in eye-break reminders: see `docs/notifications.md` (test with `/usr/bin/python3 -m sparkle --test-notification`).

Status: core, tray icon + menu and small panel working. Autostart: `/usr/bin/python3 -m sparkle --install-autostart` (remove with `--uninstall-autostart`). Settings window with curve editor done. Still to do: custom icon, lock/suspend verification.
