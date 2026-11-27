"""Removing an app from the system for real.

An app can be removed when the shell knows what installed it
(AppEntry.package, filled in by apps.py):

  xv4     xv4 3.x package: /dex/db/<name>/manifest.json. Removed the way
          "xv4 remove" does it: the link in symlink_path, the folder in
          install_path, then the record.
  xv4-2   xv4 2.x package: the files it put in INSTALL_DIR, then
          /var/lib/xv4/packages/<name>.
  system  an app that came with the system image (it has no package
          manager): /dex/db/<name>/manifest.json with "kind": "system" and
          the list of its "files" (folders are removed whole), then the
          record.

Apps without a record (a .desktop file someone copied in) are not offered
for removal. Every path is checked before anything is deleted: absolute,
already normal, and never a system folder itself (/usr/lib, /etc, ...).
Symbolic links are removed, never followed.
"""
import json
import os
import posixpath
import shutil

from .apps import _in_root

# folders that are never removed, whatever a record says
PROTECTED = {
    "/", "/bin", "/boot", "/dev", "/etc", "/home", "/lib", "/lib32", "/lib64", "/media", "/mnt",
    "/opt", "/proc", "/root", "/run", "/sbin", "/srv", "/sys", "/tmp", "/users", "/usr", "/var",
    "/dex", "/dex/apps", "/dex/bin", "/dex/db", "/dex/etc", "/dex/usr", "/dex/var", "/dex/cache",
    "/usr/bin", "/usr/sbin", "/usr/lib", "/usr/lib64", "/usr/libexec", "/usr/include", "/usr/share",
    "/usr/local", "/usr/local/bin", "/usr/local/sbin", "/usr/local/lib", "/usr/local/share",
    "/usr/lib/x86_64-linux-gnu", "/usr/lib/modules", "/usr/lib/firmware", "/usr/lib/systemd",
    "/usr/share/applications", "/usr/share/icons", "/usr/share/icons/hicolor", "/usr/share/pixmaps",
    "/usr/share/doc", "/usr/share/man", "/usr/share/man/man1", "/usr/share/locale", "/usr/share/fonts",
    "/etc/systemd", "/etc/default", "/var/lib", "/var/lib/xv4", "/var/lib/xv4/packages", "/var/cache",
}
NEVER_UNDER = ("/proc/", "/sys/", "/dev/", "/run/", "/boot/")


class UninstallError(Exception):
    pass


def can_uninstall(app):
    return bool(getattr(app, "package", None))


def check_path(p):
    """p when it may be removed, else UninstallError."""
    if not isinstance(p, str) or not p.startswith("/") or "\0" in p:
        raise UninstallError("not an absolute path: %r" % (p,))
    norm = posixpath.normpath(p)
    if norm != p.rstrip("/") or "//" in p:
        raise UninstallError("not a plain path: %s" % p)
    if norm in PROTECTED or norm.startswith(NEVER_UNDER) or norm.count("/") < 2:
        raise UninstallError("a system folder, never removed: %s" % norm)
    return norm


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError) as e:
        raise UninstallError("cannot read the package record %s: %s" % (path, e))
    if not isinstance(m, dict):
        raise UninstallError("bad package record %s" % path)
    return m


def plan(app, root="/"):
    """The paths (as the system sees them) that uninstall() removes, in order."""
    pkg = getattr(app, "package", None)
    if not pkg:
        raise UninstallError("%s has no package record, so it cannot be removed here" % app.name)
    manifest = pkg["manifest"]
    record_dir = posixpath.dirname(manifest)
    paths = []
    if pkg["kind"] == "xv4":
        m = _read_json(_in_root(root, manifest))
        link = m.get("symlink_path")
        if link and os.path.islink(_in_root(root, link)):
            paths.append(link)
        if m.get("install_path"):
            paths.append(m["install_path"].rstrip("/"))
    elif pkg["kind"] == "xv4-2":
        paths.extend(pkg.get("files", []))
    elif pkg["kind"] == "system":
        m = _read_json(_in_root(root, manifest))
        files = m.get("files")
        if not isinstance(files, list) or not files:
            raise UninstallError("the record of %s lists no files" % app.name)
        paths.extend(f.rstrip("/") for f in files)
    else:
        raise UninstallError("unknown package kind %r" % pkg["kind"])
    paths.append(record_dir)
    return [check_path(p) for p in paths]


def uninstall(app, root="/"):
    """Remove the app's files and its record. Returns the paths removed.
    Raises UninstallError (bad record) or OSError (no permission, ...)."""
    removed = []
    for p in plan(app, root):
        h = _in_root(root, p)
        if os.path.islink(h) or os.path.isfile(h):
            os.unlink(h)
        elif os.path.isdir(h):
            shutil.rmtree(h)
        else:
            continue
        removed.append(p)
    return removed
