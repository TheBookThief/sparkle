"""Save/disable/restore GNOME Night Light so it doesn't fight over the gamma LUT."""
import subprocess

SCHEMA = "org.gnome.settings-daemon.plugins.color"


class NightLight:
    def get_enabled(self) -> bool:
        out = subprocess.run(["gsettings", "get", SCHEMA, "night-light-enabled"], capture_output=True, text=True)
        return out.stdout.strip() == "true"

    def set_enabled(self, value: bool):
        subprocess.run(["gsettings", "set", SCHEMA, "night-light-enabled", "true" if value else "false"], check=False)
