#!/usr/bin/env bash
# Removes Sparkle. Restores your display first. Keeps your settings unless --purge.
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
PURGE=0; [ "${1:-}" = --purge ] && PURGE=1
if command -v sparkle >/dev/null; then
  pid=$(cat "${XDG_RUNTIME_DIR:-/tmp}/sparkle.lock" 2>/dev/null || true)
  if [ -n "$pid" ] && grep -q sparkle "/proc/$pid/cmdline" 2>/dev/null; then kill "$pid" 2>/dev/null || true; fi
  sleep 1
  sparkle --reset || true
  sparkle --uninstall-autostart || true
fi
command -v pipx >/dev/null && pipx uninstall sparkle-display || true
rm -f "$HOME/.local/share/applications/sparkle.desktop" "$HOME/.config/autostart/sparkle.desktop" \
      "$HOME/.local/share/icons/hicolor/scalable/apps/sparkle.svg"
if [ "$PURGE" = 1 ]; then
  rm -rf "$HOME/.config/sparkle" "$HOME/.local/state/sparkle" "$HOME/.cache/sparkle"
  echo "Settings and saved state removed."
fi
echo "Sparkle removed."
