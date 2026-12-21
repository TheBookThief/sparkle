import json
import os
from pathlib import Path

PATH = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "sparkle" / "config.json"
DEFAULTS = {"preset": "standard", "enabled": True, "breaks": True, "break_minutes": 20, "custom": None, "bedtime": 23.0, "wake": 7.0,
            "random_notifications": True, "show_instruction": False,
            "notification_seconds": 25}


def load():
    try:
        return {**DEFAULTS, **json.loads(PATH.read_text())}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save(cfg):
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(cfg, indent=2))
