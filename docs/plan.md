# Sparkle: automatic display comfort app (GNOME/Wayland)

## Context
User wants a personal app on this machine that automatically adjusts display properties by time of day to reduce eye strain, with a small panel from a top-right tray icon, an off switch and a "reset to as-is" button. After it is off, brightness behaves normally. Inspiration: f.lux (liked), Twinkle Tray, CareUEyes, Iris, LightBulb. Python or C++ preferred. This step is planning only: persist research and plan as docs for future iterations.

## Machine facts (verified)
- Ubuntu 22.04, GNOME Shell 42.9, **Wayland**; Intel iGPU; only eDP-1 (laptop panel) connected (HDMI/DP disconnected).
- `xrandr` gamma is useless (Xwayland only). Mutter exposes `org.gnome.Mutter.DisplayConfig` with `GetCrtcGamma`/`SetCrtcGamma` (same path gsd-color uses) -> own gamma LUT feasible without root. Must be verified in a spike (caller restrictions, behaviour on suspend/hotplug).
- Backlight: `/sys/class/backlight/intel_backlight` (root-writable only) -> use logind `org.freedesktop.login1.Session.SetBrightness` over system D-Bus (no root). Max 192000.
- GNOME **Night Light is currently enabled** (3700K, 20:00-06:00, automatic): it competes for the gamma LUT, so Sparkle disables it while active and restores the prior values on exit/reset.
- `/usr/bin/python3` is 3.10 with GTK3 + GTK4 (`gi`); user's `~/.local/bin/python3` is 3.12 without `gi` -> run with `/usr/bin/python3` (or system-site venv). `ubuntu-appindicators` extension is already enabled -> AppIndicator tray icon appears in top-right bar (user confirmed top-right is what they meant). C++/cmake available but unnecessary.

## Research conclusions (see docs/research.md)
What the literature supports, ranked by value for the goal:
1. **Breaks and blinking** (strongest mechanism: blink rate falls and incomplete blinks rise on screens -> tear film instability). 20-20-20 itself only has small uncontrolled studies, but frequent breaks correlate with fewer symptoms. -> optional break/blink reminders.
2. **Evening melanopic light reduction** (melatonin suppression/sleep latency; 2023 study shows melanopic irradiance, not brightness alone, is the dose; ~80 lx from a PC screen is biologically active). Pooled polysomnography effects are imprecise, so claim is "plausible, modest". -> warm shift + dimming at night, strong curve after ~21:00.
3. **Matching display luminance to ambient light / avoid glare**: bright screen in dark room is the classic discomfort cause; dark mode only helps in dim rooms and the effect tracks luminance. -> night dimming curve below the backlight minimum; optional dark-mode toggle later.
4. **Blue-light filtering for eye strain itself: NOT supported** (Cochrane CD013244: 17 RCTs, low certainty, little/no effect on digital eye strain). Warmth is justified by sleep/comfort, not by "reducing strain" -> UI copy must not overclaim.
5. Flicker/PWM, font size, viewing distance/position: out of software scope for v1 (maybe note in UI tips).

## Architecture
Single Python 3.10 (system) GTK3 app, one process, no root:
- `sparkle/core/curve.py`: pure functions `time -> (temperature K, brightness %, dim overlay %)`. Presets (Gentle/Standard/Strong) + user keyframes; smooth interpolation; sun-based option (sunrise/sunset from lat/lon via astral-style formula, manual lat/lon since GNOME coordinates are invalid at 91,181) or fixed times. Unit-testable.
- `sparkle/backends/gamma.py`: Mutter DisplayConfig Get/SetCrtcGamma; builds LUT from kelvin->RGB multipliers (Tanner Helland/blackbody) x dim factor. Saves original LUT for exact restore.
- `sparkle/backends/backlight.py`: sysfs read + logind SetBrightness; maps 0-100% (perceptual curve) to raw; below hardware floor, remaining dimming goes to gamma factor.
- `sparkle/backends/nightlight.py`: reads/saves/disables/restores GNOME Night Light gsettings.
- `sparkle/engine.py`: tick every ~30-60 s + on wake/resume (logind PrepareForSleep) + on monitor change; states: **Auto**, **Manual** (sliders override, auto paused), **Off** (everything restored: gamma identity, backlight returned to the user's pre-Sparkle value, Night Light restored). "Reset" button = jump to defaults captured at first run/each Off.
- `sparkle/breaks.py`: optional 20-20-20 notification (+ blink prompt) via libnotify, configurable interval, snooze.
- `sparkle/ui/tray.py`: AppIndicator3 icon (top-right) with menu: status, Pause for 1h, Off, Open panel; `ui/panel.py`: small popover window (f.lux-style: big on/off, warmth slider, brightness slider, "now: 3400K, 40%" line, preset selector, Reset to defaults, Sleep-in/Wake-up times) and `ui/settings.py`: larger window (curve editor with 24h graph, location, break reminders, startup, per-feature toggles).
- Config `~/.config/sparkle/config.toml` (tomllib is 3.11+ -> use JSON on 3.10). Autostart via `~/.config/autostart/sparkle.desktop`. Safety: on crash/SIGTERM/atexit restore gamma; a `sparkle --reset` CLI that restores everything independently of the daemon.
- Layout: `/home/aleks/repos/sparkle/{sparkle/, tests/, docs/, pyproject.toml, README.md}`.

## Milestones
0. **Git first:** `git init` in `/home/aleks/repos/sparkle` (currently not a repo), add `.gitignore` (`__pycache__/`, `.venv/`, `*.egg-info/`), and track all changes with git from here on: one commit per milestone/logical step (small, descriptive messages, with the required Co-Authored-By trailer). No remote/push unless asked.
0b. **Docs (right after, first commit):** write `docs/research.md` (findings above, with sources), `docs/plan.md` (this plan, without machine-specific noise trimmed), `docs/decisions.md` (decisions: Python+GTK3, top-right AppIndicator, own gamma LUT + overlay/dim, laptop panel only, break reminders in v1, Night Light handled by disabling/restoring).
1. **Spike:** call Mutter `SetCrtcGamma` + logind `SetBrightness` from Python; confirm it works on this machine, survives lock/suspend, and restores exactly. Decide fallback (fullscreen click-through overlay is not reliable on Wayland/GNOME without an extension -> fallback would be a tiny GNOME extension; only if the spike fails).
2. Core: curve + backends + engine + CLI (`sparkle --reset/--off/--status`) with tests for curve.
3. Tray + small panel; 4. settings window + curve editor; 5. break reminders; 6. autostart, packaging, polish.

## Verification
- `pytest` for curve math/interpolation/preset boundaries and midnight wrap; fake backends for engine state machine (Auto/Manual/Off/Reset).
- On machine: run spike script; observe temperature shift via screenshot pixel sampling (`gnome-screenshot`/grim-equivalent) and `GetCrtcGamma` readback; read `actual_brightness` after logind call.
- Off/Reset: gamma readback equals original LUT, `brightness` equals pre-Sparkle value, gsettings Night Light equals saved values.
- Kill -9 the app then run `sparkle --reset` to confirm recovery; suspend/resume and lock screen check.

## Open items (not blocking)
- Location for sun-based schedule (manual lat/lon vs fixed times; default fixed 20:00 -> 06:00 matching current Night Light).
- External monitors via DDC/CI deferred to a later iteration.
