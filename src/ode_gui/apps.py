"""The list of apps the shell shows.

Apps come from four places, merged in this order (a later entry with the
same id replaces an earlier one):

  1. the shell's own apps (Settings, Files, Notes, Calculator, About)
  2. data/apps.json shipped with ODE_GUI, then <config>/apps.json
  3. <config>/apps/*.json: one file per app, so a program installed later
     only has to drop a file there
  4. the system's installed apps: system_apps(), which on Linux reads the
     freedesktop .desktop files. It is a plain function on purpose, so
     the IFelxOS image can swap it for its own reader:
         AppRegistry.system_reader = my_reader

A JSON app looks like this (only "name" and "command" are needed):
    {"id": "terminal", "name": "Terminal", "command": ["xterm"],
     "icon": "menu", "color": [21, 90, 182], "platform": "linux"}

"icon" is one of ODE's built-in icon names, or a path to a PNG file.
"command" is a list (run as is) or a string (split like a shell would).
"platform" is "linux", "windows" or "any" (the default).
"""
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHIPPED_APPS = os.path.join(HERE, "data", "apps.json")


class AppEntry:
    """One app in the drawer."""

    def __init__(self, id, name, command=None, builtin=None, icon=None, color=None,
                 source="json", keywords=(), comment=""):
        self.id = str(id)
        self.name = str(name)
        self.command = command
        self.builtin = builtin
        self.icon = icon
        self.color = tuple(color[:3]) if color else None
        self.source = source
        self.keywords = tuple(keywords or ())
        self.comment = comment or ""

    def __repr__(self):
        return "AppEntry(%r, %r)" % (self.id, self.name)

    def matches(self, query):
        q = query.strip().casefold()
        if not q:
            return True
        hay = " ".join((self.name, self.comment) + self.keywords).casefold()
        return all(part in hay for part in q.split())

    def argv(self):
        """The command as an argument list (None for built-in apps)."""
        if self.command is None:
            return None
        if isinstance(self.command, (list, tuple)):
            return [str(c) for c in self.command]
        return shlex.split(str(self.command), posix=not sys.platform.startswith("win"))

    @classmethod
    def from_dict(cls, d, source="json"):
        if not isinstance(d, dict) or not d.get("name"):
            return None
        plat = str(d.get("platform", "any")).lower()
        if plat not in ("any", "", current_platform()):
            return None
        if not d.get("command") and not d.get("builtin"):
            return None
        app_id = d.get("id") or _slug(d["name"])
        return cls(app_id, d["name"], command=d.get("command"), builtin=d.get("builtin"),
                   icon=d.get("icon"), color=d.get("color"), source=source,
                   keywords=d.get("keywords", ()), comment=d.get("comment", ""))


def current_platform():
    return "windows" if sys.platform.startswith("win") else "linux"


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "app"


# ---------------------------------------------------------------- built in
def builtin_apps():
    return [
        AppEntry("settings", "Settings", builtin="settings", icon="settings", color=(72, 76, 88),
                 source="builtin", keywords=("theme", "font", "display", "fullscreen")),
        AppEntry("files", "Files", builtin="files", icon="folder", color=(21, 90, 182),
                 source="builtin", keywords=("folder", "browse")),
        AppEntry("notes", "Notes", builtin="notes", icon="file", color=(196, 120, 32),
                 source="builtin", keywords=("text", "write")),
        AppEntry("calculator", "Calculator", builtin="calculator", icon="plus", color=(36, 132, 84),
                 source="builtin", keywords=("math",)),
        AppEntry("about", "About", builtin="about", icon="info", color=(14, 116, 144),
                 source="builtin", keywords=("version", "license", "ifelx")),
    ]


# ---------------------------------------------------------------- JSON
def load_json_apps(path, source="json"):
    """Apps from a JSON file: a list, or {"apps": [...]}. Bad entries are skipped."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    if isinstance(data, dict):
        data = data.get("apps", [data] if "name" in data else [])
    if not isinstance(data, list):
        return []
    out = []
    for d in data:
        e = AppEntry.from_dict(d, source)
        if e is not None:
            out.append(e)
    return out


def load_app_folder(folder):
    out = []
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        out.extend(load_json_apps(path, source="folder"))
    return out


# ---------------------------------------------------------------- system
_FIELD_CODES = re.compile(r"%[fFuUdDnNickvm]")


def parse_desktop_file(path):
    """An AppEntry from a freedesktop .desktop file, or None when it should
    not be shown (not an application, NoDisplay, Hidden, missing TryExec)."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    section = None
    d = {}
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            continue
        if section != "Desktop Entry" or "=" not in line:
            continue
        k, v = line.split("=", 1)
        d[k.strip()] = v.strip()
    if d.get("Type", "Application") != "Application":
        return None
    if d.get("NoDisplay", "").lower() == "true" or d.get("Hidden", "").lower() == "true":
        return None
    name, exec_line = d.get("Name"), d.get("Exec")
    if not name or not exec_line:
        return None
    try_exec = d.get("TryExec")
    if try_exec and not (os.path.isabs(try_exec) and os.path.exists(try_exec)) and not shutil.which(try_exec):
        return None
    exec_line = _FIELD_CODES.sub("", exec_line).replace("%%", "%")
    try:
        argv = shlex.split(exec_line)
    except ValueError:
        return None
    if not argv:
        return None
    if d.get("Terminal", "").lower() == "true":
        term = shutil.which("x-terminal-emulator") or shutil.which("xterm")
        if term:
            argv = [term, "-e"] + argv
    icon = _find_icon(d.get("Icon", ""))
    keywords = [k for k in d.get("Keywords", "").split(";") if k]
    app_id = "desktop:" + os.path.basename(path)[:-len(".desktop")]
    return AppEntry(app_id, name, command=argv, icon=icon, source="system",
                    keywords=keywords, comment=d.get("Comment", ""))


def _find_icon(name):
    """A PNG path for an icon name, or None (the shell then draws a letter)."""
    if not name:
        return None
    if os.path.isabs(name):
        return name if name.lower().endswith(".png") and os.path.exists(name) else None
    for size in ("64x64", "48x48", "128x128", "256x256", "32x32"):
        for base in ("/usr/share/icons/hicolor", os.path.expanduser("~/.local/share/icons/hicolor")):
            p = os.path.join(base, size, "apps", name + ".png")
            if os.path.exists(p):
                return p
    p = os.path.join("/usr/share/pixmaps", name + ".png")
    return p if os.path.exists(p) else None


def desktop_dirs():
    """applications/ folders, lowest priority first."""
    home = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    dirs = (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    out = [os.path.join(d, "applications") for d in reversed(dirs) if d]
    out.append(os.path.join(home, "applications"))
    return out


def system_apps():
    """The apps installed in the system. Linux: .desktop files. Other
    systems: none yet (Windows is only used to review the shell)."""
    if sys.platform.startswith("win"):
        return []
    found = {}
    for d in desktop_dirs():
        for path in sorted(glob.glob(os.path.join(d, "*.desktop"))):
            e = parse_desktop_file(path)
            key = os.path.basename(path)
            if e is not None:
                found[key] = e
            else:
                found.pop(key, None)    # a user file can hide a system one
    return list(found.values())


# ---------------------------------------------------------------- registry
class AppRegistry:
    """Collects the apps from every source. refresh() reads them again,
    which the drawer does each time it opens (so new apps show up)."""

    system_reader = staticmethod(system_apps)

    def __init__(self, config_dir, shipped=SHIPPED_APPS, use_system=True):
        self.config_dir = config_dir
        self.shipped = shipped
        self.use_system = use_system
        self.apps = []
        self._by_id = {}

    def refresh(self):
        merged = {}
        sources = [builtin_apps()]
        if self.shipped:
            sources.append(load_json_apps(self.shipped, source="shipped"))
        sources.append(load_json_apps(os.path.join(self.config_dir, "apps.json")))
        sources.append(load_app_folder(os.path.join(self.config_dir, "apps")))
        if self.use_system:
            try:
                sources.append(list(type(self).system_reader()))
            except Exception:
                pass
        for src in sources:
            for e in src:
                merged[e.id] = e
        self.apps = sorted(merged.values(), key=lambda e: e.name.casefold())
        self._by_id = {e.id: e for e in self.apps}
        return self.apps

    def get(self, app_id):
        return self._by_id.get(app_id)

    def search(self, query):
        return [e for e in self.apps if e.matches(query)]


def launch(entry):
    """Start an external app. Returns the Popen object (raises OSError)."""
    argv = entry.argv()
    if not argv:
        raise OSError("no command for %s" % entry.name)
    kw = {}
    if sys.platform.startswith("win"):
        kw["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        kw["start_new_session"] = True
    return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, close_fds=True, **kw)
