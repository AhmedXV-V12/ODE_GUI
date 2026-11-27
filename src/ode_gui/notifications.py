"""Notifications for the top panel.

The shell posts its own (NotificationCenter.add). Any other program can
post one by dropping a JSON file in <config>/notifications/:

    {"title": "Download done", "text": "file.iso", "app": "Downloader"}

or with the command line:  ode-gui notify "Title" "Text" --app Name

The shell reads the folder about once a second and removes the files it
has read.
"""
import itertools
import json
import os
import time
import uuid


class Notification:
    _ids = itertools.count(1)

    def __init__(self, title, text="", app="System", when=None):
        self.id = next(Notification._ids)
        self.title = str(title)
        self.text = str(text or "")
        self.app = str(app or "System")
        self.time = when if when is not None else time.time()

    def __repr__(self):
        return "Notification(%r)" % self.title


class NotificationCenter:
    def __init__(self, spool_dir=None, limit=200):
        self.spool_dir = spool_dir
        self.limit = limit
        self.items = []          # newest first
        self.listeners = []

    def __len__(self):
        return len(self.items)

    def add(self, title, text="", app="System", when=None):
        n = Notification(title, text, app, when)
        self.items.insert(0, n)
        del self.items[self.limit:]
        for cb in list(self.listeners):
            cb(n)
        return n

    def remove(self, n):
        self.items = [x for x in self.items if x is not n and x.id != getattr(n, "id", n)]

    def clear(self):
        self.items = []

    def poll(self):
        """Read the files programs dropped in the spool folder."""
        d = self.spool_dir
        if not d or not os.path.isdir(d):
            return []
        got = []
        try:
            names = sorted(os.listdir(d))
        except OSError:
            return []
        for name in names:
            if not name.endswith(".json"):
                continue
            path = os.path.join(d, name)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                os.remove(path)
            except (OSError, ValueError):
                try:
                    os.replace(path, path + ".bad")
                except OSError:
                    pass
                continue
            if isinstance(data, dict) and data.get("title"):
                got.append(self.add(data["title"], data.get("text", ""), data.get("app", "App")))
        return got


def post(spool_dir, title, text="", app="App"):
    """Drop a notification file for a running shell (used by `ode-gui notify`)."""
    os.makedirs(spool_dir, exist_ok=True)
    name = "%d-%s.json" % (int(time.time() * 1000), uuid.uuid4().hex[:8])
    tmp = os.path.join(spool_dir, name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"title": title, "text": text, "app": app}, f, ensure_ascii=False)
    final = os.path.join(spool_dir, name)
    os.replace(tmp, final)
    return final
