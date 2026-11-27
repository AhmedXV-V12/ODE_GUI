"""Where ODE_GUI keeps its files, and the settings file itself.

The config folder is, in this order:
  - $ODE_GUI_HOME (tests and portable setups use this)
  - %APPDATA%\\ode_gui on Windows
  - $XDG_CONFIG_HOME/ode_gui, or ~/.config/ode_gui, elsewhere

Inside it:
  settings.json      the settings (written by the Settings app)
  apps.json          the user's own list of apps (optional)
  apps/*.json        one file per app; programs installed later drop a file here
  notifications/     any program can drop a JSON file here to post a notification
  notes.txt          the Notes app's text
"""
import copy
import json
import os
import sys

DEFAULTS = {
    "version": 1,
    "theme": "dark",            # "dark", "light" or a path to a JSON theme
    "font_size": 22,
    # The shell fills the screen on Linux; on Windows (review only) it is a
    # window of this size. run.py --window / --fullscreen override both.
    "window_size": [1280, 800],
    "apps_fullscreen": False,   # open apps full screen (always done on small screens)
    "usage_widget": False,      # CPU / RAM / battery card on the home screen
    "clock_24h": True,
    # a file in the shipped IFelxOS backgrounds, or a path to a picture
    "wallpaper": "background.png",
    "pinned": ["settings"],     # apps in the dock (ids)
    "folders": [],              # [{"name": "Internet", "apps": ["desktop:chromium"]}]
    # Commands for the power sheet. None = the platform default:
    # systemctl poweroff / reboot / suspend on Linux; "logout" ends the
    # shell. On Windows the shell never touches the machine.
    "power": {"poweroff": None, "reboot": None, "suspend": None, "logout": None},
}


def config_dir():
    env = os.environ.get("ODE_GUI_HOME")
    if env:
        return os.path.abspath(os.path.expanduser(env))
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ode_gui")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "ode_gui")


def _merge(defaults, data):
    """defaults with the known keys of data on top (wrong types are ignored)."""
    out = copy.deepcopy(defaults)
    for k, v in data.items():
        if k not in defaults:
            out[k] = v
            continue
        d = defaults[k]
        if isinstance(d, dict) and isinstance(v, dict):
            out[k] = _merge(d, v)
        elif d is None or v is None or isinstance(v, type(d)) or \
                (isinstance(d, (int, float)) and isinstance(v, (int, float)) and not isinstance(v, bool)):
            out[k] = v
    return out


class Config(dict):
    """The settings, as a dict with load() / save()."""

    def __init__(self, data=None, folder=None):
        super().__init__(_merge(DEFAULTS, data or {}))
        self.dir = folder or config_dir()

    @property
    def path(self):
        return os.path.join(self.dir, "settings.json")

    def sub(self, *parts):
        return os.path.join(self.dir, *parts)

    @classmethod
    def load(cls, folder=None):
        folder = folder or config_dir()
        data = {}
        path = os.path.join(folder, "settings.json")
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                data = {}
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            # a broken file: keep a copy and start from the defaults
            try:
                os.replace(path, path + ".broken")
            except OSError:
                pass
        return cls(data, folder)

    def save(self):
        os.makedirs(self.dir, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(self), f, indent=2, ensure_ascii=False)
        os.replace(tmp, self.path)
        return self.path

    def set(self, key, value, save=True):
        self[key] = value
        if save:
            self.save()
