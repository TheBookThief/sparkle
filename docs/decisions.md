# Decisions log

| Date | Decision | Why |
|---|---|---|
| 2026-12-17 | Python 3.10 (system `/usr/bin/python3`) + GTK3 | User knows Python; `gi` GTK3/4 available only on system Python |
| 2026-12-17 | Tray icon top-right via existing `ubuntu-appindicators` | User clarified "top-left" meant top-right; no JS extension needed |
| 2026-12-17 | Own gamma LUT through Mutter `SetCrtcGamma` + dimming via gamma factor below backlight floor | Wayland: xrandr gamma doesn't work; allows custom smooth curve |
| 2026-12-17 | Backlight via logind `SetBrightness` | No root needed |
| 2026-12-17 | Disable GNOME Night Light while Sparkle is active, restore on Off | Both fight for the gamma LUT; Night Light currently on (3700K, 20:00-06:00) |
| 2026-12-17 | Laptop panel only in v1; DDC/CI external monitors later | Only eDP-1 connected |
| 2026-12-17 | Include 20-20-20/blink reminders in v1 | Best evidence for eye strain (see research.md) |
| 2026-12-17 | JSON config at `~/.config/sparkle/` | `tomllib` not in Python 3.10 |
| 2026-12-17 | Track everything in git, commit per milestone | User request |
