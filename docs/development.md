# Development

Run from a checkout (needs the system Python, which has GTK):

```bash
/usr/bin/python3 -m sparkle                  # run
/usr/bin/python3 -m sparkle --reset          # emergency restore
/usr/bin/python3 -m sparkle --doctor         # environment check
/usr/bin/python3 -m sparkle --test-notification
/usr/bin/python3 -m sparkle --install-launcher    # app-search entry
/usr/bin/python3 -m sparkle --install-autostart   # start at login (--uninstall-autostart removes)
SPARKLE_DEBUG=1 /usr/bin/python3 -m sparkle       # log every gamma/brightness write
```

Tests:

```bash
/usr/bin/python3 -m venv .venv --system-site-packages && .venv/bin/pip install pytest
.venv/bin/python -m pytest -q
```

Packaging metadata is in `setup.cfg` (not `pyproject.toml`'s `[project]`) on purpose: Ubuntu 22.04's setuptools 59 ignores `[project]`.

Design notes: `docs/plan.md`, `docs/decisions.md`, `docs/research.md`, `docs/notifications.md`.
Adding quotes: `docs/notifications.md`.
