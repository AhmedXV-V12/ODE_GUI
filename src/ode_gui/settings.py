"""Settings: Wi-Fi, wallpaper, theme (dark / light / a JSON file), font
size, apps full screen, a few home screen options, and About. Every change
is applied at once and saved to <config>/settings.json."""
import os
import time

import pygame

from ODE import (ODE, button, column, confirm, dialog, file_picker, label, radio_group, row, scroll_panel,
                 slider, spacer, text_field, toast, toggle, widget)

from . import ODE_TAG, __version__, network, ui

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES = {"dark": os.path.join(HERE, "themes", "ifelx-dark.json"),
          "light": os.path.join(HERE, "themes", "ifelx-light.json")}
FONT_MIN, FONT_MAX = 16, 30


def theme_source(name):
    """The file for a theme setting: dark, light or a JSON path."""
    if name in THEMES:
        return THEMES[name]
    return name


def apply_theme(cfg):
    """Make the setting the live ODE theme. A missing or broken custom
    theme falls back to dark (and says so)."""
    fs = int(max(FONT_MIN, min(FONT_MAX, cfg.get("font_size", 22))))
    src = theme_source(cfg.get("theme", "dark"))
    try:
        ODE().set_theme(src, font_size=fs, small_font_size=fs - 4)
        return True
    except (ValueError, OSError):
        ODE().set_theme(THEMES["dark"], font_size=fs, small_font_size=fs - 4)
        return False


class wallpaper_picker(widget):
    """The IFelxOS wallpapers as pictures; click one to use it."""

    THUMB = (168, 95)
    GAP = 12

    def __init__(self, choices, selected=None, on_change=None, **kw):
        super().__init__(**kw)
        self.choices = list(choices)          # [(name, path)]
        self.selected = selected
        self.on_change = on_change
        self._hover_i = -1
        self._down = -1

    def cols(self):
        w = self.rect.w or 560
        return max(1, (w + self.GAP) // (self.THUMB[0] + self.GAP))

    def default_size(self):
        rows = (len(self.choices) + 2) // 3
        return (3 * self.THUMB[0] + 2 * self.GAP, rows * (self.THUMB[1] + self.GAP))

    def pref_size(self):
        cols = self.cols()
        rows = (len(self.choices) + cols - 1) // cols
        return (self.default_size()[0], max(1, rows) * (self.THUMB[1] + self.GAP))

    def thumb_rect(self, i):
        c = self.cols()
        tw, th_ = self.THUMB
        return pygame.Rect(self.rect.x + (i % c) * (tw + self.GAP), self.rect.y + (i // c) * (th_ + self.GAP), tw, th_)

    def index_at(self, pos):
        if not self.visible_rect().collidepoint(pos):
            return -1
        for i in range(len(self.choices)):
            if self.thumb_rect(i).collidepoint(pos):
                return i
        return -1

    def select(self, name, notify=True):
        self.selected = name
        if notify and self.on_change is not None:
            self.on_change(name)

    def on_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self._hover_i = self.index_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._down = self.index_at(event.pos)
            if self._down >= 0:
                return "press"
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            i, self._down = self._down, -1
            if i >= 0 and self.index_at(event.pos) == i:
                self.select(self.choices[i][0])
                return "select"
        return None

    def paint(self, surface):
        t = self.theme
        for i, (name, path) in enumerate(self.choices):
            r = self.thumb_rect(i)
            img = ui.thumbnail(path, r.size)
            if img is not None:
                surface.blit(img, r.topleft)
            else:
                pygame.draw.rect(surface, t["surface_alt"], r)
            on = name == self.selected or path == self.selected
            if on:
                pygame.draw.rect(surface, t["accent"], r.inflate(6, 6), 3, border_radius=8)
            elif i == self._hover_i:
                pygame.draw.rect(surface, t["border_focus"], r.inflate(2, 2), 1, border_radius=6)
            else:
                pygame.draw.rect(surface, t["border"], r, 1, border_radius=4)


class _password_dialog(dialog):
    """Asks for a Wi-Fi password; Enter in the field presses Connect."""

    def on_event(self, event):
        r = super().on_event(event)
        if r == "submit":
            self.close(self.buttons[0].text)
        return r


def ask_password(name, on_ok):
    tf = text_field("Password", masked=True, max_len=63)
    d = _password_dialog("Join %s" % name, "", ("Connect", "Cancel"), content=tf, width=460,
                         on_result=lambda b: on_ok(tf.value) if b == "Connect" and tf.value else None)
    d.open()
    ODE().focus.set(tf)
    d.field = tf
    return d


class WifiSection:
    """The Wi-Fi part of Settings: the state, Scan, and the networks
    around as buttons (click to join, or to leave the one you are on).
    iwctl runs in the background (shell.run_job), never in the drawing loop."""

    def __init__(self, shell, dev):
        self.shell = shell
        self.dev = dev
        t = ui.th()
        self.state = label("Looking for networks…", size=18)
        self.ip = label("", size=16, color=t["text_muted"])
        self.list = column([], spacing=6)
        self.nets = []
        self.busy = False

    def widgets(self):
        return [self.state, self.ip,
                row([button("Scan", on_click=lambda: self.refresh(True)), spacer()], spacing=10),
                self.list]

    def relayout(self):
        t = self.shell.tasks.find("settings")
        if t is not None and t.window is not None:
            t.window.layout()

    def refresh(self, scan=True):
        if self.busy:
            return
        self.busy = True
        if scan:
            self.state.text = "Scanning…"
        dev = self.dev

        def work():
            if scan:
                network.scan(dev)
                time.sleep(3)
            return network.status(dev), network.networks(dev), network.addresses()
        self.shell.run_job(work, self.show)

    def show(self, result):
        self.busy = False
        if isinstance(result, Exception):
            self.state.text = "Wi-Fi: %s" % result
            return
        st, nets, addrs = result
        self.nets = nets
        if st.get("network"):
            self.state.text = "Connected to %s" % st["network"]
        else:
            self.state.text = "Not connected" + (" (%s)" % st["state"] if st.get("state") else "")
        mine = addrs.get(self.dev)
        self.ip.text = ("Address: %s" % ", ".join(mine)) if mine else ""
        self.list.clear()
        for n in nets:
            lock = "open" if n["security"] == "open" else "secured"
            text = "%s   ·   %s   ·   signal %d/4" % (n["name"], lock, n["signal"])
            if n["connected"]:
                text = "Connected:  " + text
            self.list.add(button(text, on_click=(lambda n=n: self.choose(n))))
        if not nets:
            self.list.add(label("No networks found. Press Scan to look again.", size=16,
                                color=ui.th()["text_muted"]))
        self.relayout()

    def choose(self, n):
        if n["connected"]:
            return confirm("Disconnect?", "Leave the network %s." % n["name"],
                           on_result=lambda ok: ok and self.run(lambda: network.disconnect(self.dev)),
                           yes="Disconnect", no="Cancel")
        if n["security"] == "open":
            return self.join(n["name"], None)
        return ask_password(n["name"], lambda pw: self.join(n["name"], pw))

    def join(self, name, password):
        self.state.text = "Connecting to %s…" % name
        return self.run(lambda: network.connect(self.dev, name, password))

    def run(self, fn):
        def done(r):
            if isinstance(r, Exception):
                toast(str(r), "danger")
            elif r[1]:
                toast(r[1], "success" if r[0] else "danger")
            self.busy = False
            self.refresh(False)
        self.busy = True
        self.shell.run_job(fn, done)
        return True


def wifi_widgets(shell, note):
    """The Wi-Fi section's widgets, and the WifiSection (None without Wi-Fi)."""
    if not network.iwctl():
        return [note("Wi-Fi needs iwd (iwctl), which is not on this system.")], None
    devs = network.wifi_devices()
    if not devs:
        return [note("No Wi-Fi device was found.")], None
    sec = WifiSection(shell, devs[0])
    sec.refresh(True)
    return sec.widgets(), sec


def settings_app(shell):
    cfg = shell.cfg
    t = ui.th()

    def changed(key):
        cfg.save()
        shell.settings_changed(key)

    # -- wallpaper ----------------------------------------------------------
    choices = ui.wallpaper_choices()
    cur_wall = cfg.get("wallpaper") or ui.DEFAULT_WALLPAPER
    if os.path.isabs(cur_wall) and all(p != cur_wall for _n, p in choices):
        choices.append((cur_wall, cur_wall))

    def wall_changed(name):
        cfg["wallpaper"] = name
        changed("wallpaper")

    walls = wallpaper_picker(choices, selected=cur_wall, on_change=wall_changed)

    def pick_picture():
        def picked(path):
            if path:
                if all(p != path for _n, p in walls.choices):
                    walls.choices.append((path, path))
                walls.select(path)
        file_picker(on_pick=picked, extensions=[".png", ".jpg", ".jpeg"], title="Choose a picture").open()

    # -- theme --------------------------------------------------------------
    cur = cfg.get("theme", "dark")
    sel = 0 if cur == "dark" else 1 if cur == "light" else 2
    json_label = label(cur if sel == 2 else "No file chosen", size=16, color=t["text_muted"], weight=1)

    def set_theme(name):
        cfg["theme"] = name
        if not apply_theme(cfg):
            toast("That theme could not be read; using dark", "warning")
            cfg["theme"] = "dark"
            theme_pick.select(0, notify=False)
        changed("theme")

    def pick_json():
        def picked(path):
            if path:
                json_label.text = path
                set_theme(path)
            elif cfg.get("theme") in THEMES:
                theme_pick.select(0 if cfg["theme"] == "dark" else 1, notify=False)
        start = os.path.dirname(cfg["theme"]) if cfg.get("theme") not in THEMES else os.path.join(HERE, "themes")
        file_picker(on_pick=picked, start_dir=start, extensions=[".json"], title="Choose a JSON theme").open()

    def theme_changed(i, _text):
        if i == 0:
            set_theme("dark")
        elif i == 1:
            set_theme("light")
        else:
            pick_json()

    theme_pick = radio_group(["Dark", "Light", "Custom JSON"], selected=sel, on_change=theme_changed,
                             horizontal=True)

    # -- font size ------------------------------------------------------------
    def font_changed(v):
        cfg["font_size"] = int(v)
        apply_theme(cfg)
        changed("font_size")

    font = slider(FONT_MIN, FONT_MAX, value=cfg.get("font_size", 22), step=1, on_change=font_changed,
                  fmt="%d px")

    def flag(key):
        def cb(on):
            cfg[key] = bool(on)
            changed(key)
        return cb

    apps_full = toggle("Open apps full screen", bool(cfg.get("apps_fullscreen")),
                       on_change=flag("apps_fullscreen"))
    usage = toggle("Usage widget on the home screen (CPU, RAM, battery)", bool(cfg.get("usage_widget")),
                   on_change=flag("usage_widget"))
    clock24 = toggle("24-hour clock", bool(cfg.get("clock_24h", True)), on_change=flag("clock_24h"))

    def head(s):
        return label(s, size=t["font_size"] + 2, bold=True)

    def note(s):
        return label(s, size=16, color=t["text_muted"], wrap=True)

    wifi, wifi_sec = wifi_widgets(shell, note)
    body = column([head("Wi-Fi")] + wifi + [
        spacer(size=6, weight=0),
        head("Wallpaper"),
        walls,
        row([button("Choose a picture…", on_click=pick_picture), spacer()], spacing=10),
        spacer(size=6, weight=0),
        head("Theme"),
        theme_pick,
        row([button("Choose JSON file…", on_click=pick_json), json_label], spacing=10, align="center"),
        note("A JSON theme can start from another one: {\"extends\": \"dark\", \"accent\": [21, 90, 182]}"),
        spacer(size=6, weight=0),
        head("Text size"),
        font,
        spacer(size=6, weight=0),
        head("Apps"),
        apps_full,
        note("On small screens apps always open full screen."),
        spacer(size=6, weight=0),
        head("Home screen"),
        usage,
        clock24,
        spacer(size=6, weight=0),
        head("About"),
        label("ODE_GUI %s, built on ODE %s" % (__version__, ODE_TAG), size=18),
        label("License: AGPL-3.0", size=18),
        note("Settings are saved in " + ui.short_path(cfg.path)),
    ], spacing=10, padding=4)
    panel = scroll_panel(body, weight=1)
    panel.controls = {"wallpaper": walls, "theme": theme_pick, "font": font, "apps_fullscreen": apps_full,
                      "usage": usage, "clock24": clock24, "wifi": wifi_sec}
    return panel
