"""Settings: theme (dark / light / a JSON file), font size, window or
fullscreen, and a few home screen options. Every change is applied at
once and saved to <config>/settings.json."""
import os

from ODE import (ODE, button, column, file_picker, label, radio_group, row, scroll_panel, slider,
                 spacer, toast, toggle)

from . import ui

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


def apply_display(cfg):
    """Window or fullscreen for the shell itself (when the screen is open)."""
    ode = ODE()
    if ode._screen is None:
        return
    if cfg.get("fullscreen"):
        ode.configure(fullscreen=True)
    else:
        ode.configure(size=tuple(cfg.get("window_size", (1280, 800))), fullscreen=False, resizable=True)


def settings_app(shell):
    cfg = shell.cfg
    t = ui.th()

    def changed(key):
        cfg.save()
        shell.settings_changed(key)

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

    # -- display --------------------------------------------------------------
    def display_changed(i, _text):
        cfg["fullscreen"] = (i == 1)
        changed("fullscreen")

    display = radio_group(["Window", "Fullscreen"], selected=1 if cfg.get("fullscreen") else 0,
                          on_change=display_changed, horizontal=True)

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

    body = column([
        head("Theme"),
        theme_pick,
        row([button("Choose JSON file…", on_click=pick_json), json_label], spacing=10, align="center"),
        note("A JSON theme can start from another one: {\"extends\": \"dark\", \"accent\": [21, 90, 182]}"),
        spacer(size=6, weight=0),
        head("Text size"),
        font,
        spacer(size=6, weight=0),
        head("Display"),
        display,
        apps_full,
        note("On small screens apps always open full screen."),
        spacer(size=6, weight=0),
        head("Home screen"),
        usage,
        clock24,
        spacer(size=6, weight=0),
        note("Saved in " + ui.short_path(cfg.path)),
    ], spacing=10, padding=4)
    panel = scroll_panel(body, weight=1)
    panel.controls = {"theme": theme_pick, "font": font, "display": display, "apps_fullscreen": apps_full,
                      "usage": usage, "clock24": clock24}
    return panel
