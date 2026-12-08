from __future__ import annotations
import json, os
from pathlib import Path

APP_DIR = Path(os.environ.get("NEMO_HOME", Path.home() / ".config" / "offtec-nemo" )).expanduser()
CONFIG_FILE = APP_DIR / "config.json"
KEY_FILE = APP_DIR / "api_key"
HISTORY_FILE = APP_DIR / "history.json"
DEFAULTS = {"endpoint": "https://integrate.api.nvidia.com/v1", "model": "nvidia/nemotron-3.5-super-vl-120b-a12b", "timeout": 120, "retries": 3, "max_context_messages": 40, "stream": True, "cwd": str(Path.cwd()), "allow_outside_cwd": False, "shell_timeout": 60}

def ensure_dirs():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    try: APP_DIR.chmod(0o700)
    except OSError: pass

def load_config():
    ensure_dirs()
    try:
        data = json.loads(CONFIG_FILE.read_text())
        return {**DEFAULTS, **data}
    except (OSError, ValueError):
        return dict(DEFAULTS)

def save_config(config):
    ensure_dirs()
    tmp = CONFIG_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(config, indent=2) + "\n")
    os.chmod(tmp, 0o600); tmp.replace(CONFIG_FILE)

def load_key():
    ensure_dirs()
    try: return KEY_FILE.read_text().strip() or None
    except OSError: return None

def save_key(key):
    ensure_dirs()
    fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: f.write(key.strip())
    try: KEY_FILE.chmod(0o600)
    except OSError: pass

def delete_key():
    try: KEY_FILE.unlink()
    except FileNotFoundError: pass
