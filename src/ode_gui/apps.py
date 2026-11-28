"""The list of apps the shell shows: only apps that really exist.

Apps come from these places, merged in this order (a later entry with
the same id replaces an earlier one):

  1. Settings, the shell's own app
  2. <config>/apps.json, then <config>/apps/*.json (one file per app), for
     programs that have no .desktop file
  3. the system's installed apps, read by system_apps():
       - freedesktop .desktop files (/usr/share/applications, ...)
       - xv4 packages. xv4 3.x keeps one /dex/db/<name>/manifest.json per
         package (IFelxOS2.5); xv4 2.x keeps /var/lib/xv4/packages/<name>/
         manifest. Every package is an app on the desktop: with its own
         .desktop file when it has one; else its program, with its icon
         or a letter tile. A program that is not graphical (no AppImage,
         no display library) is a command-line tool and opens in the
         Terminal. A package that replaces a system file (the shell
         itself, "system_file" in its record) is not shown.
     system_apps is a plain function on purpose, so it can be swapped:
         AppRegistry.system_reader = my_reader

A JSON app looks like this (only "name" and "command" are needed):
    {"id": "terminal", "name": "Terminal", "command": ["xterm"],
     "icon": "/usr/share/pixmaps/xterm.png", "platform": "linux"}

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
DESKTOP_NAME = "ODE_GUI"         # for OnlyShowIn= / NotShowIn= in .desktop files
RUN_AS_SESSION_USER = True       # a root shell starts apps as the person's account (tests turn it off)


class AppEntry:
    """One app on the desktop. package is the record of what installed it
    (see packages.py), or None when it cannot be removed from the shell."""

    def __init__(self, id, name, command=None, builtin=None, icon=None, color=None,
                 source="json", keywords=(), comment="", desktop_file=None, package=None,
                 terminal=False):
        self.id = str(id)
        self.name = str(name)
        self.command = command
        self.builtin = builtin
        self.icon = icon
        self.color = tuple(color[:3]) if color else None
        self.source = source
        self.keywords = tuple(keywords or ())
        self.comment = comment or ""
        self.desktop_file = desktop_file
        self.package = package
        self.terminal = bool(terminal)      # a command-line program: it runs inside the Terminal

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
                 source="builtin",
                 keywords=("theme", "font", "wallpaper", "about", "version")),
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


def _local(root):
    return root in (None, "", "/")


def _in_root(root, path):
    """path inside another system tree (root "/" is this system)."""
    if _local(root):
        return path
    return os.path.join(root, path.lstrip("/"))


def _system_path(root, path):
    """The reverse of _in_root: where a file in root is, seen from that system."""
    if _local(root):
        return path
    rel = os.path.relpath(path, root).replace(os.sep, "/")
    return "/" if rel == "." else "/" + rel


def _which(name, root="/"):
    if _local(root):
        return shutil.which(name)
    for d in ("/usr/local/bin", "/usr/bin", "/bin", "/usr/local/sbin", "/usr/sbin", "/sbin"):
        if os.access(_in_root(root, d + "/" + name), os.X_OK):
            return d + "/" + name
    return None


def _listed(value, word):
    return word.casefold() in [x.strip().casefold() for x in value.split(";") if x.strip()]


def parse_desktop_file(path, root="/", app_id=None):
    """An AppEntry from a freedesktop .desktop file, or None when it should
    not be shown (not an application, NoDisplay, Hidden, OnlyShowIn another
    desktop, missing TryExec). Icons and TryExec are looked up in root."""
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
    if d.get("OnlyShowIn") and not _listed(d["OnlyShowIn"], DESKTOP_NAME):
        return None
    if d.get("NotShowIn") and _listed(d["NotShowIn"], DESKTOP_NAME):
        return None
    name, exec_line = d.get("Name"), d.get("Exec")
    if not name or not exec_line:
        return None
    try_exec = d.get("TryExec")
    if try_exec:
        if try_exec.startswith("/"):
            ok = os.access(_in_root(root, try_exec), os.X_OK)
        else:
            ok = _which(try_exec, root)
        if not ok:
            return None
    exec_line = _FIELD_CODES.sub("", exec_line).replace("%%", "%")
    try:
        argv = shlex.split(exec_line)
    except ValueError:
        return None
    if not argv:
        return None
    keywords = [k for k in d.get("Keywords", "").split(";") if k]
    app_id = app_id or ("desktop:" + os.path.basename(path)[:-len(".desktop")])
    return AppEntry(app_id, name, command=argv, icon=find_icon(d.get("Icon", ""), root), source="system",
                    keywords=keywords, comment=d.get("Comment", ""),
                    desktop_file=_system_path(root, path),
                    terminal=d.get("Terminal", "").lower() == "true")


def find_icon(name, root="/"):
    """A PNG for an icon name (IFelxUi's icon set first, then the icon
    themes, then pixmaps), or None, and the shell draws a letter. PNG only:
    there is no SVG renderer."""
    if not name:
        return None
    if name.startswith("/"):
        p = _in_root(root, name)
        return p if name.lower().endswith(".png") and os.path.exists(p) else None
    base = re.sub(r"\.(png|svg|xpm)$", "", name, flags=re.I)
    places = ["/dex/IFelxUi/icons/apps/128/%s.png", "/dex/IFelxUi/icons/apps/64/%s.png"]
    for theme in ("/usr/share/icons/hicolor", "/usr/local/share/icons/hicolor", "/usr/share/icons/Papirus"):
        for size in ("128x128", "96x96", "64x64", "256x256", "72x72", "48x48", "512x512", "32x32"):
            places.append(theme + "/" + size + "/apps/%s.png")
    places.append("/usr/share/pixmaps/%s.png")
    for pat in places:
        p = _in_root(root, pat % base)
        if os.path.exists(p):
            return p
    if _local(root):
        p = os.path.expanduser("~/.local/share/icons/hicolor/64x64/apps/%s.png" % base)
        if os.path.exists(p):
            return p
    return None


def desktop_dirs(root="/"):
    """applications/ folders, lowest priority first."""
    if _local(root):
        home = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
        dirs = (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
        out = [os.path.join(d, "applications") for d in reversed(dirs) if d]
        out.append("/var/lib/flatpak/exports/share/applications")
        out.append(os.path.join(home, "applications"))
        return out
    return [_in_root(root, d) for d in ("/usr/share/applications", "/usr/local/share/applications",
                                        "/var/lib/flatpak/exports/share/applications")]


_GUI_LIBS = (b"libgtk-", b"libQt5Gui", b"libQt6Gui", b"libX11.so", b"libwayland-client",
             b"libSDL2", b"libSDL3", b"libGL.so", b"libEGL.so", b"libglfw")


def is_gui_program(path):
    """True for an AppImage or a program that links a display library."""
    if path.lower().endswith(".appimage"):
        return True
    try:
        with open(path, "rb") as f:
            head = f.read(2 * 1024 * 1024)
    except OSError:
        return False
    if len(head) > 11 and head[8:10] == b"AI" and head[10] in (1, 2):
        return True
    if not head.startswith(b"\x7fELF"):
        return False
    return any(lib in head for lib in _GUI_LIBS)


def _find_file(folder, suffix, depth=0):
    if depth > 3:
        return None
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return None
    for n in names:
        if not n.startswith(".") and n.lower().endswith(suffix) and len(n) > len(suffix):
            return os.path.join(folder, n)
    for n in names:
        p = os.path.join(folder, n)
        if not n.startswith(".") and os.path.isdir(p):
            r = _find_file(p, suffix, depth + 1)
            if r:
                return r
    return None


def xv4_apps(root="/"):
    """Apps installed with xv4 (3.x: /dex/db, 2.x: /var/lib/xv4/packages)."""
    out = []
    for mpath in sorted(glob.glob(os.path.join(_in_root(root, "/dex/db"), "*", "manifest.json"))):
        try:
            with open(mpath, "r", encoding="utf-8") as f:
                m = json.load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(m, dict) or m.get("kind") == "system" or m.get("system_file"):
            continue            # a system record (paired with its .desktop file), or the shell itself
        name, exe, folder = m.get("name"), m.get("exec_path"), m.get("install_path")
        if not name or not exe:
            continue
        app_id = "xv4:" + name
        package = {"kind": "xv4", "name": name, "manifest": _system_path(root, mpath)}
        desk = _find_file(_in_root(root, folder), ".desktop") if folder else None
        if desk:
            e = parse_desktop_file(desk, root, app_id=app_id)
            if e is None:
                continue
            e.source = "xv4"
            e.package = package
            argv = e.argv()
            # a packaged .desktop often names its program relative to its folder
            if argv and not argv[0].startswith("/") and not _which(argv[0], root):
                e.command = [exe] + argv[1:]
            if not e.icon and folder:
                e.icon = _find_file(_in_root(root, folder), ".png")
            out.append(e)
            continue
        if not os.path.lexists(_in_root(root, exe)):
            continue
        icon = find_icon(name, root) or (_find_file(_in_root(root, folder), ".png") if folder else None)
        out.append(AppEntry(app_id, name, command=[exe], icon=icon, source="xv4", package=package,
                            terminal=not is_gui_program(_in_root(root, exe))))
    # xv4 2.x: a text manifest, and the files it put in INSTALL_DIR
    for mpath in sorted(glob.glob(os.path.join(_in_root(root, "/var/lib/xv4/packages"), "*", "manifest"))):
        try:
            with open(mpath, "r", encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except OSError:
            continue
        info, files, in_files = {}, [], False
        for line in lines:
            if in_files:
                if line.strip():
                    files.append(line.strip())
            elif line.startswith("FILES:"):
                in_files = True
            elif ":" in line:
                k, v = line.split(":", 1)
                info[k.strip()] = v.strip()
        name = info.get("PACKAGE") or os.path.basename(os.path.dirname(mpath))
        inst = info.get("INSTALL_DIR", "/usr/local/bin").rstrip("/")
        package = {"kind": "xv4-2", "name": name, "manifest": _system_path(root, mpath),
                   "files": [inst + "/" + fn for fn in files if "/" not in fn]}
        exes = [inst + "/" + fn for fn in files if "/" not in fn and os.path.lexists(_in_root(root, inst + "/" + fn))]
        gui = [x for x in exes if is_gui_program(_in_root(root, x))]
        if gui or exes:
            exe = (gui or exes)[0]
            out.append(AppEntry("xv4:" + name, name, command=[exe], icon=find_icon(name, root),
                                source="xv4", package=package, terminal=not gui))
    return out


def system_records(root="/"):
    """Records of apps that came with the system image (no package
    manager there): /dex/db/<name>/manifest.json with "kind": "system" and
    the list of their "files". {desktop file: package} for every record
    whose files include a .desktop file."""
    out = {}
    for mpath in sorted(glob.glob(os.path.join(_in_root(root, "/dex/db"), "*", "manifest.json"))):
        try:
            with open(mpath, "r", encoding="utf-8") as f:
                m = json.load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(m, dict) or m.get("kind") != "system" or not isinstance(m.get("files"), list):
            continue
        pkg = {"kind": "system", "name": m.get("name") or os.path.basename(os.path.dirname(mpath)),
               "manifest": _system_path(root, mpath)}
        for f in m["files"]:
            if isinstance(f, str) and f.endswith(".desktop"):
                out[f] = pkg
    return out


def system_apps(root="/"):
    """The apps installed in the system: .desktop files and xv4 packages.
    Windows has none here (it is only used to review the shell)."""
    if sys.platform.startswith("win") and _local(root):
        return []
    found = {}
    for d in desktop_dirs(root):
        for path in sorted(glob.glob(os.path.join(d, "*.desktop"))):
            e = parse_desktop_file(path, root)
            key = os.path.basename(path)
            if e is not None:
                found[key] = e
            else:
                found.pop(key, None)    # a user file can hide a system one
    apps = list(found.values())
    records = system_records(root)
    for a in apps:
        a.package = records.get(a.desktop_file)
    names = {a.name.casefold() for a in apps}
    for e in xv4_apps(root):
        if e.name.casefold() not in names:
            apps.append(e)
    return apps


# ---------------------------------------------------------------- registry
class AppRegistry:
    """Collects the apps from every source. refresh() reads them again;
    the shell does that every few seconds, so new apps show up."""

    system_reader = staticmethod(system_apps)

    # the system whose app folders stamp() watches
    watch_root = "/"

    def __init__(self, config_dir, use_system=True):
        self.config_dir = config_dir
        self.use_system = use_system
        self.apps = []
        self._by_id = {}
        self._stamp = None

    def stamp(self):
        """When the places apps come from last changed."""
        paths = [os.path.join(self.config_dir, "apps.json"), os.path.join(self.config_dir, "apps")]
        if self.use_system:
            r = self.watch_root
            paths += desktop_dirs(r) + [_in_root(r, "/dex/db"), _in_root(r, "/var/lib/xv4/packages")]
        out = []
        for p in paths:
            # names and times of what is inside: a folder's own time can stay the
            # same when a file comes and goes within one clock tick
            try:
                if os.path.isdir(p):
                    with os.scandir(p) as it:
                        out.append((p, tuple(sorted((e.name, e.stat(follow_symlinks=False).st_mtime_ns)
                                                    for e in it))))
                else:
                    st = os.stat(p)
                    out.append((p, st.st_mtime_ns, st.st_size))
            except OSError:
                out.append((p, None))
        return tuple(out)

    def changed(self):
        return self.stamp() != self._stamp

    def refresh(self):
        self._stamp = self.stamp()
        merged = {}
        sources = [builtin_apps(),
                   load_json_apps(os.path.join(self.config_dir, "apps.json")),
                   load_app_folder(os.path.join(self.config_dir, "apps"))]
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


def session_user():
    """The account programs run as when the shell is root (the system's
    screen): ODE_GUI_USER, else the first ordinary account (uid 1000-59999
    with a login shell), the same rule as IFelxUi's ifelx-run. None when
    there is no such account."""
    import pwd
    want = os.environ.get("ODE_GUI_USER")
    if want:
        try:
            p = pwd.getpwnam(want)
            return p if p.pw_uid != 0 else None
        except KeyError:
            return None
    for p in sorted(pwd.getpwall(), key=lambda p: p.pw_uid):
        if 1000 <= p.pw_uid < 60000 and not p.pw_shell.endswith(("nologin", "false")):
            return p
    return None


def _user_env(user):
    """A clean environment for a program run as user, with its runtime
    folder, a copy of the X cookie it owns, and a log for what it prints."""
    run = "/run/user/%d" % user.pw_uid
    os.makedirs(run, mode=0o700, exist_ok=True)
    os.chown(run, user.pw_uid, user.pw_gid)
    os.chmod(run, 0o700)
    env = {"HOME": user.pw_dir, "USER": user.pw_name, "LOGNAME": user.pw_name,
           "SHELL": user.pw_shell or "/bin/sh", "XDG_RUNTIME_DIR": run,
           "PATH": "/usr/local/bin:/usr/bin:/bin:/usr/games", "LANG": os.environ.get("LANG", "C.UTF-8"),
           "XDG_SESSION_TYPE": "x11", "XDG_CURRENT_DESKTOP": DESKTOP_NAME}
    if os.environ.get("DISPLAY"):
        env["DISPLAY"] = os.environ["DISPLAY"]
    cookie = os.environ.get("XAUTHORITY")
    if cookie and os.path.isfile(cookie):
        mine = os.path.join(run, "Xauthority")
        with open(cookie, "rb") as f:
            data = f.read()
        fd = os.open(mine + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chown(mine + ".new", user.pw_uid, user.pw_gid)
        os.replace(mine + ".new", mine)
        env["XAUTHORITY"] = mine
    if user.pw_dir and not os.path.isdir(user.pw_dir):
        os.makedirs(user.pw_dir, mode=0o700, exist_ok=True)
        os.chown(user.pw_dir, user.pw_uid, user.pw_gid)
    groups = os.getgrouplist(user.pw_name, user.pw_gid)
    return env, groups, run


# terminals that can run a command-line app, best first: (path, arguments before the command)
TERMINALS = (("/dex/apps/ifelx-terminal/terminal.bin", ["--hold", "-e"]),
             ("terminal.bin", ["--hold", "-e"]),
             ("x-terminal-emulator", ["-e"]),
             ("xterm", ["-hold", "-e"]))


def find_terminal():
    """The command that runs a program in a terminal window, or None."""
    for path, args in TERMINALS:
        found = path if path.startswith("/") and os.access(path, os.X_OK) else \
            (None if path.startswith("/") else shutil.which(path))
        if found:
            return [found] + args
    return None


def launch(entry):
    """Start an external app. Returns the Popen object (raises OSError).
    When the shell runs as root (the system's screen on Linux), the app
    runs as the person's account, never as root: with no such account it
    is not started."""
    argv = entry.argv()
    if not argv:
        raise OSError("no command for %s" % entry.name)
    if getattr(entry, "terminal", False):
        term = find_terminal()
        if term is None:
            raise OSError("%s is a command-line program and needs a terminal: "
                          "sudo xv4.sh install ifelx-terminal" % entry.name)
        argv = term + argv
    kw = {}
    out = subprocess.DEVNULL
    if sys.platform.startswith("win"):
        kw["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        kw["start_new_session"] = True
        if RUN_AS_SESSION_USER and os.geteuid() == 0:
            user = session_user()
            if user is None:
                raise OSError("there is no ordinary account to run %s as (apps never run as root)" % entry.name)
            env, groups, run = _user_env(user)
            log = os.path.join(run, "app-%s.log" % _slug(entry.id))
            fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            os.fchown(fd, user.pw_uid, user.pw_gid)
            out = os.fdopen(fd, "wb")
            kw.update(user=user.pw_uid, group=user.pw_gid, extra_groups=groups, env=env,
                      cwd=user.pw_dir if os.path.isdir(user.pw_dir) else "/")
    try:
        return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT
                                if out is not subprocess.DEVNULL else subprocess.DEVNULL, close_fds=True, **kw)
    finally:
        if out is not subprocess.DEVNULL:
            out.close()
