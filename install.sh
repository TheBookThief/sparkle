#!/usr/bin/env bash
# Sparkle installer (GNOME on Wayland). Safe to re-run: it upgrades.
#   curl -fsSL https://raw.githubusercontent.com/TheBookThief/sparkle/main/install.sh | bash
# Options: --yes (no questions, enable autostart)   --no-autostart   --dry-run
set -euo pipefail

REPO="git+https://github.com/TheBookThief/sparkle"
ASSUME_YES=0; AUTOSTART=ask; DRY=0
for a in "$@"; do case "$a" in
  --yes) ASSUME_YES=1;; --no-autostart) AUTOSTART=no;; --dry-run) DRY=1;;
  *) echo "unknown option: $a" >&2; exit 2;; esac; done

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }
run() { if [ "$DRY" = 1 ]; then echo "[dry-run] $*"; else "$@"; fi; }
ask() { # ask "question" -> default yes
  [ "$ASSUME_YES" = 1 ] && return 0
  [ -r /dev/tty ] || return 0
  read -r -p "$1 [Y/n] " ans < /dev/tty || return 0
  case "${ans:-y}" in [Nn]*) return 1;; *) return 0;; esac; }

[ "$(uname -s)" = Linux ] || { echo "Sparkle only supports Linux." >&2; exit 1; }
[ "$(id -u)" -ne 0 ] || { echo "Run this as your normal user, not root (it asks for sudo only when needed)." >&2; exit 1; }
case "${XDG_CURRENT_DESKTOP:-}" in *GNOME*) ;; *) echo "Warning: this is not a GNOME session (${XDG_CURRENT_DESKTOP:-unknown}). Sparkle is built for GNOME on Wayland and probably won't work here." >&2;; esac
[ "${XDG_SESSION_TYPE:-}" = wayland ] || echo "Warning: session type is '${XDG_SESSION_TYPE:-unknown}', not Wayland." >&2

say "1/4 System packages"
if command -v apt-get >/dev/null; then
  need=()
  SYSPY=/usr/bin/python3
  $SYSPY -c 'import gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk' 2>/dev/null || need+=(python3-gi gir1.2-gtk-3.0)
  $SYSPY -c 'import cairo, gi; gi.require_foreign("cairo")' 2>/dev/null || need+=(python3-gi-cairo)
  command -v pipx >/dev/null || need+=(pipx)
  $SYSPY -c 'import venv, ensurepip' 2>/dev/null || need+=(python3-venv)
  if [ "${#need[@]}" -gt 0 ]; then
    echo "Needs: ${need[*]}"
    run sudo apt-get install -y "${need[@]}"
  else echo "All present."; fi
else
  echo "No apt found. Install these with your package manager, then re-run:"
  echo "  Fedora:  sudo dnf install python3-gobject gtk3 python3-cairo pipx"
  echo "  Arch:    sudo pacman -S python-gobject gtk3 python-cairo python-pipx"
  command -v pipx >/dev/null || [ "$DRY" = 1 ] || exit 1
fi

say "2/4 Installing Sparkle"
# --system-site-packages: Sparkle uses the system GTK; /usr/bin/python3 is the interpreter that has it.
PY=/usr/bin/python3; [ -x "$PY" ] || PY=$(command -v python3)
run pipx install --force --system-site-packages --python "$PY" "$REPO"
export PATH="$HOME/.local/bin:$PATH"

say "3/4 App launcher and autostart"
run sparkle --install-launcher
if [ "$AUTOSTART" = ask ]; then ask "Start Sparkle automatically at login?" && AUTOSTART=yes || AUTOSTART=no; fi
[ "$AUTOSTART" = yes ] && run sparkle --install-autostart

say "4/4 Checking your system"
run sparkle --doctor || true

cat <<'MSG'

Done. Start Sparkle from the app search ("Sparkle") or run: sparkle
Look for the icon in the top-right of the screen. If "~/.local/bin" is not on your PATH, log out and in once.
Emergency restore of brightness/colour: sparkle --reset      Uninstall: see the README.
MSG
