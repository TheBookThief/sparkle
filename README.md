# Sparkle

Sparkle automatically adjusts your screen's **brightness and colour warmth through the day**: bright and neutral in daytime, gradually warmer and dimmer in the evening, very dim at night. It sits in the top-right tray, has an on/off switch and a reset button, and can remind you to take eye breaks with a different quote and picture each time.

**Linux only: GNOME on Wayland** (built and tested on Ubuntu 22.04, GNOME 42). It does not work on KDE, X11-only sessions or other desktops.

## Install (one command)

Open a terminal (Ctrl+Alt+T) and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/TheBookThief/sparkle/main/install.sh | bash
```

It asks for your password once to install a few system packages (GTK and `pipx`), installs Sparkle, adds it to your app search and asks whether to start it at login. You can read the script first: [`install.sh`](install.sh).

Then open **Sparkle** from the app search, or type `sparkle`. A small icon appears at the **top-right** of the screen; click it.

<details><summary>Manual install (Ubuntu/Debian)</summary>

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 pipx
pipx install --system-site-packages --python /usr/bin/python3 git+https://github.com/TheBookThief/sparkle
sparkle --install-launcher        # optional: app-search entry
sparkle --install-autostart       # optional: start at login
sparkle --doctor                  # checks everything is in place
```
Other distros: install the equivalents of PyGObject, GTK 3 and pycairo (Fedora: `python3-gobject gtk3 python3-cairo`; Arch: `python-gobject gtk3 python-cairo`), then the `pipx` line. Only Ubuntu 22.04 is tested.
</details>

## Using it

- **Tray icon (top-right):** click for the panel: on/off switch, warmth and brightness sliders, schedule choice, *Resume automatic schedule*, *Reset*.
- **Settings:** a larger window with a 24-hour curve editor (drag points, double-click to add, right-click to delete), your bedtime and wake time, and break reminders.
- **Schedules:** *Gentle*, *Standard*, *Strong*, or your own *Custom* curve, all anchored on your bedtime (default 23:00) and wake time (07:00).
- **Off** puts brightness, colour and GNOME's Night Light back exactly as they were; after that your brightness keys work as usual.
- **Break reminders:** every 20 minutes (changeable), a notification with a random quote (mostly scientists, plus philosophers, leaders and writers) and a random picture, so you notice it. Quotes were checked against their sources and unverifiable ones dropped; see [`docs/notifications.md`](docs/notifications.md). You can switch this off or add your own quotes.

If something goes wrong with the screen colour or brightness, run `sparkle --reset`.

## Does this actually help? (honest summary)

Details and references are in [`docs/research.md`](docs/research.md).

- **Warmer, dimmer screens in the evening** are justified: light in the hours before bed delays your body clock and sleep, and the defaults follow the 2022 expert consensus (Brown et al., *PLoS Biology*) on evening light.
- **"Blue-light filtering" does not reduce eye strain**: a Cochrane review found no benefit. Sparkle does not claim that.
- **Breaks and blinking** (the 20-20-20 habit) have the best support for comfort, which is why the reminders exist.

Sparkle is not a medical device.

## Troubleshooting

Run `sparkle --doctor` first; it names what is missing.

- **No tray icon:** Ubuntu has it built in. On other GNOME installs add the *AppIndicator and KStatusNotifierItem Support* extension. Starting `sparkle` a second time opens the panel of the running one.
- **`sparkle: command not found`:** log out and back in (the installer puts it in `~/.local/bin`).
- **Brightness doesn't change:** your laptop may not expose a backlight; warmth will still work. External monitors are not supported.
- **Colours look different from the setting:** GNOME's Night Light also controls colour; Sparkle turns it off while it runs and restores it when you switch Sparkle off.

## Uninstall

```bash
curl -fsSL https://raw.githubusercontent.com/TheBookThief/sparkle/main/uninstall.sh | bash          # keeps your settings
curl -fsSL https://raw.githubusercontent.com/TheBookThief/sparkle/main/uninstall.sh | bash -s -- --purge   # also deletes them
```

## Developing

See [`docs/development.md`](docs/development.md). Issues and pull requests are welcome.

## License

[MIT](LICENSE). Quotes are short attributed excerpts with sources in `sparkle/data/quotes.json`.
