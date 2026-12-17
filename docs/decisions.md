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
| 2026-12-17 | Spike OK: Mutter `SetCrtcGamma` (serial from `GetResources`) and logind `SetBrightness` work from Python with no root; gamma restores bit-exact | See `spikes/gamma_spike.py`. Still to verify: suspend/lock persistence, gsd-color interference |
| 2026-12-17 | Curve brightness is a *scale* of the user's pre-Sparkle brightness; below a 2% backlight floor, extra dimming goes through gamma | Keeps daytime "as now"; allows darker than hardware minimum |
| 2026-12-17 | Originals saved to `~/.local/state/sparkle/saved.json`; `python -m sparkle --reset` restores from it | Crash safety |
| 2026-12-17 | Tray icon implemented as a hand-written StatusNotifierItem (`sparkle/sni.py`); notifications via D-Bus directly | `gir1.2-ayatanaappindicator3` and `gir1.2-notify` typelibs are not installed and we avoid sudo. Left click -> panel |
| 2026-12-17 | Panel is a small GTK window that hides on focus loss | Wayland doesn't let apps position windows, so it can't anchor under the icon (GNOME places it itself). Revisit if annoying |
| 2026-12-17 | Live test passed: engine dimmed/warmed the real panel, Off restored backlight, gamma and Night Light exactly; SIGTERM restores via atexit | See `spikes/live_test.py` |
| 2026-12-17 | Tray item now exports a real `com.canonical.dbusmenu` at `/MenuBar` and registers with the path form | **Root cause of "no icon":** ubuntu-appindicators treats `Menu=/NO_DBUSMENU` as not ready and never shows the item (`appIndicator.js` `menuPath`). Left click opens the menu (Open panel, Resume, Reset, Off, Quit) |
| 2026-12-17 | Panel no longer hides on focus loss (closes with X/Escape/tray menu) | Opening the schedule dropdown stole focus and closed the window (Gdk "unmap the parent of a popup") |
| 2026-12-17 | Single-instance lock (`$XDG_RUNTIME_DIR/sparkle.lock`, flock) | Two copies (autostart + manual run) would fight over gamma/backlight and clobber saved originals |
| 2026-12-17 | User-verified: tray icon, menu, panel work; manual settings persist across lock/unlock | Suspend/resume still untested |
| 2026-12-17 | `--install-launcher` writes `~/.local/share/applications/sparkle.desktop`; launching Sparkle again while running opens its panel (pid in lock file -> SNI `Activate`) | Openable from GNOME app search; no duplicate instances |
| 2026-12-17 | Settings window with a cairo 24h curve editor (`ui/curve_editor.py`): drag points (5-min / 50 K / 1% snapping), double-click adds, right-click deletes (min 3), edit warmth or brightness curve; any edit becomes the saved "custom" schedule in `config.json` | Editing helpers (`normalize/move/insert/remove`) live in `core/curve.py` and are unit-tested; presets stay immutable |
| 2026-12-17 | Default schedules are derived from bedtime/wake (defaults 23:00 / 07:00, editable in settings) per Brown 2022: evening limit starts bedtime-3 h, scale ~0.45 @3000 K at -3 h -> 0.35 @2700 K at -1 h -> 0.20 @2400 K overnight (Standard); Gentle is deliberately softer, Strong aims at the 1 lux sleep target | User asked that defaults follow science, not preference. See `LEVELS` in `core/curve.py` and the research doc; custom curves are untouched by bedtime changes |
| 2026-12-17 | Custom tray icons (`sparkle/icons/`, on/off) referenced by absolute path; launcher icon installed to `~/.local/share/icons` by `--install-launcher` | Theme lookup for out-of-theme icons logged "unable to update icon" in the extension at startup; path form is supported by the extension. Unverified visually from here |
| 2026-12-17 | Re-apply after resume at 2/6/15 s, on Mutter `MonitorsChanged`, and every 30 s; tick errors are caught | I can't suspend the user's session; the periodic re-apply makes the result self-healing even if the compositor resets gamma. User still to verify on real suspend |
| 2026-12-17 | **Bug fix (flicker / warmer-then-whiter):** the "original" gamma was captured from the live LUT, which was tinted whenever GNOME Night Light was active or fading (it runs 20:00-06:00 here), so Sparkle double-tinted and the result depended on startup time; Night Light's fade after being disabled also overwrote our writes. Now the reference is always the neutral ramp (`identity_luts`), Off restores neutral and re-enables Night Light (gsd-color re-tints itself), and forced re-applies run 2/6/15 s after start/resume | Found by logging live LUT vs expectation: saved "original" blue end was 38587/65535 instead of 65535 |
| 2026-12-17 | Tick every 5 s but write only if a channel gain moved >= 1%, backlight >= 0.4%, forced, or the live LUT differs from what we last wrote (external reset detected) | Fewer redundant writes (possible flicker source on Intel panels) while still self-healing; `SPARKLE_DEBUG=1` prints every write |
