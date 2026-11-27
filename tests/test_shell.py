import json
import os
import sys
import time

import pygame
import pytest

import ODE as M
from conftest import click, drag, key, move, typed, wheel
from ode_gui import __version__
from ode_gui.apps import AppEntry, AppRegistry, parse_desktop_file, system_apps
from ode_gui.builtin_apps import evaluate
from ode_gui.config import DEFAULTS, Config
from ode_gui.notifications import post
from ode_gui.settings import THEMES
from ode_gui.shell import main
from ode_gui.windows import AppWindow


def light_bg():
    return tuple(json.load(open(THEMES["light"]))["bg"])


def dark_bg():
    return tuple(json.load(open(THEMES["dark"]))["bg"])


# ---------------------------------------------------------------- config
def test_config_defaults_save_and_reload(tmp_path):
    c = Config.load(str(tmp_path))
    assert c["theme"] == "dark" and c["usage_widget"] is False and c["font_size"] == 22
    c["theme"] = "light"
    c["font_size"] = 26
    c.save()
    again = Config.load(str(tmp_path))
    assert again["theme"] == "light" and again["font_size"] == 26
    assert again["pinned"] == DEFAULTS["pinned"]


def test_config_ignores_wrong_types_and_survives_a_broken_file(tmp_path):
    (tmp_path / "settings.json").write_text(json.dumps({"font_size": "big", "usage_widget": True}))
    c = Config.load(str(tmp_path))
    assert c["font_size"] == 22 and c["usage_widget"] is True
    (tmp_path / "settings.json").write_text("{ not json")
    c = Config.load(str(tmp_path))
    assert c["theme"] == "dark"
    assert (tmp_path / "settings.json.broken").exists()


# ---------------------------------------------------------------- apps
def test_registry_merges_builtin_json_and_folder_apps(tmp_path, no_system_apps):
    (tmp_path / "apps.json").write_text(json.dumps({"apps": [
        {"id": "editor", "name": "Editor", "command": ["true"]},
        {"name": "No command"},
        {"id": "other-os", "name": "Other OS", "command": "x",
         "platform": "windows" if not sys.platform.startswith("win") else "linux"},
    ]}))
    (tmp_path / "apps").mkdir()
    (tmp_path / "apps" / "game.json").write_text(json.dumps({"id": "game", "name": "Game", "command": "game --full"}))
    reg = AppRegistry(str(tmp_path), shipped=None)
    ids = [a.id for a in reg.refresh()]
    for want in ("settings", "files", "notes", "calculator", "about", "editor", "game"):
        assert want in ids
    assert "other-os" not in ids and "no-command" not in ids
    assert [a.name.casefold() for a in reg.apps] == sorted(a.name.casefold() for a in reg.apps)
    assert reg.get("game").argv()[-1] == "--full"
    assert [a.id for a in reg.search("edi")] == ["editor"]


def test_system_reader_can_be_swapped(tmp_path, monkeypatch):
    monkeypatch.setattr(AppRegistry, "system_reader",
                        staticmethod(lambda: [AppEntry("sys:x", "System X", command=["x"], source="system")]))
    reg = AppRegistry(str(tmp_path), shipped=None)
    reg.refresh()
    assert reg.get("sys:x").source == "system"


def test_desktop_files(tmp_path, monkeypatch):
    apps = tmp_path / "share" / "applications"
    apps.mkdir(parents=True)
    (apps / "viewer.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=Viewer\nExec=viewer --open %F\nIcon=viewer\n"
        "Keywords=image;photo;\n[Desktop Action New]\nName=Not this\n")
    (apps / "hidden.desktop").write_text("[Desktop Entry]\nType=Application\nName=Hidden\nExec=h\nNoDisplay=true\n")
    (apps / "link.desktop").write_text("[Desktop Entry]\nType=Link\nName=Web\nURL=http://x\n")
    e = parse_desktop_file(str(apps / "viewer.desktop"))
    assert e.name == "Viewer" and e.argv() == ["viewer", "--open"] and "photo" in e.keywords
    assert parse_desktop_file(str(apps / "hidden.desktop")) is None
    assert parse_desktop_file(str(apps / "link.desktop")) is None
    if not sys.platform.startswith("win"):
        monkeypatch.setenv("XDG_DATA_DIRS", str(tmp_path / "share"))
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "nothing"))
        names = [a.name for a in system_apps()]
        assert names == ["Viewer"]


# ---------------------------------------------------------------- home
def test_home_renders_clock_dock_and_folders(rig):
    sh = rig.shell
    screen = M.ODE().screen()
    assert screen.get_size() == (1280, 800)
    # the clock is drawn over the wallpaper
    cx, cy = sh.home.clock_pos()
    area = pygame.Rect(cx - 150, cy, 300, sh.home.clock_size())
    white = sum(1 for x in range(area.x, area.right, 3) for y in range(area.y, area.bottom, 3)
                if screen.get_at((x, y))[:3] == (255, 255, 255))
    assert white > 50
    assert [a.id for a, _r in sh.home.dock_rects()] == DEFAULTS["pinned"]
    assert len(sh.home.folder_rects()) == 2
    assert sh.home.usage_rect() is None       # off by default


def test_usage_widget_reads_the_system(rig_factory):
    r = rig_factory({"usage_widget": True})
    r.shell.update(1.5)
    u = r.shell.usage
    assert u is not None and u["mem"] is not None and 0 < u["mem"] <= 100
    assert r.shell.home.usage_rect() is not None
    r.frame()


def test_dock_click_opens_app_and_folder_opens(rig):
    sh = rig.shell
    app, r = sh.home.dock_rects()[2]
    rig.settle(click(r.center))
    assert sh.tasks.find(app.id) is not None
    sh.tasks.close_all()
    rig.settle(click(sh.home.folder_icon_rect(0).center))
    assert sh.folder.is_open and [a.id for a in sh.folder.grid.apps] == ["files", "notes", "calculator"]
    rig.settle([key(pygame.K_ESCAPE)])
    assert not sh.folder.is_open


# ---------------------------------------------------------------- drawer
def test_drawer_opens_by_key_and_lists_all_apps(rig):
    sh = rig.shell
    rig.settle([key(pygame.K_F2)])
    assert sh.drawer.is_open
    assert [a.id for a in sh.drawer.results()] == [a.id for a in sh.registry.apps]
    assert len(sh.drawer.results()) >= 5
    rig.settle([key(pygame.K_ESCAPE)])
    assert not sh.drawer.is_open


def test_drawer_swipe_up_and_drag_down(rig):
    sh = rig.shell
    rig.settle(drag((640, 560), (640, 150)))
    assert sh.drawer.is_open
    # a short swipe does not open it
    rig.settle(drag(sh.drawer.search_rect().center, (sh.drawer.search_rect().centerx, 790)))
    assert not sh.drawer.is_open
    rig.settle(drag((640, 560), (640, 530)))
    assert not sh.drawer.is_open


def test_drawer_search_and_new_apps_show_up(rig, home_dir):
    sh = rig.shell
    rig.settle([move((640, 400)), typed("calc")])       # typing on home opens the drawer
    assert sh.drawer.is_open and sh.drawer.query == "calc"
    assert [a.id for a in sh.drawer.results()] == ["calculator"]
    rig.settle([key(pygame.K_BACKSPACE)] * 4)
    assert len(sh.drawer.results()) == len(sh.registry.apps)
    rig.settle([key(pygame.K_ESCAPE)])
    # an app installed while the shell runs
    os.makedirs(home_dir / "apps", exist_ok=True)
    (home_dir / "apps" / "late.json").write_text(json.dumps({"id": "late", "name": "Late App", "command": ["x"]}))
    rig.settle([wheel(-1)])
    assert sh.drawer.is_open and "late" in [a.id for a in sh.drawer.results()]


def test_drawer_click_opens_app_and_closes(rig):
    sh = rig.shell
    rig.settle([key(pygame.K_F2)])
    i = [a.id for a in sh.drawer.results()].index("notes")
    rig.settle(click(sh.drawer.grid.icon_rect(i).center))
    assert not sh.drawer.is_open
    t = sh.tasks.find("notes")
    assert t is not None and t.window in M.ODE().overlays.windows


def test_drawer_context_menu_pins_and_adds_to_folder(rig):
    sh = rig.shell
    rig.settle([key(pygame.K_F2)])
    i = [a.id for a in sh.drawer.results()].index("about")
    rig.settle(click(sh.drawer.grid.icon_rect(i).center, button=3))
    pop = M.ODE().overlays.popup
    labels = [it[0] for it in pop.items if it]
    assert "Pin to dock" in labels and "Add to Tools" in labels
    sh.toggle_pin("about")
    sh.toggle_in_folder("about", 0)
    assert "about" in Config.load(sh.cfg.dir)["pinned"]
    assert "about" in Config.load(sh.cfg.dir)["folders"][0]["apps"]


# ---------------------------------------------------------------- windows
def test_windows_open_minimise_restore_maximise_close(rig):
    sh = rig.shell
    ov = M.ODE().overlays
    t = sh.open_app_id("calculator")
    w = t.window
    assert isinstance(w, AppWindow) and w in ov.windows
    assert sh.work_area().contains(w.rect)
    rig.settle()
    rig.settle(click(w._max_rect().center))
    assert w.maximised and w.rect == sh.work_area()
    rig.settle(click(w._max_rect().center))
    assert not w.maximised
    rig.settle(click(w._min_rect().center))
    assert w.minimised and w not in ov.windows and t in sh.tasks.tasks
    sh.show_task(t)
    assert w in ov.windows and not w.minimised
    rig.settle(click(w._close_rect().center))
    assert t not in sh.tasks.tasks and w not in ov.windows


def test_builtin_apps_open_once_and_close_from_back(rig):
    sh = rig.shell
    a = sh.open_app_id("about")
    b = sh.open_app_id("about")
    assert a is b and len(sh.tasks.tasks) == 1
    sh.open_app_id("notes")
    rig.settle()
    nav = dict(sh.home.nav_buttons())
    rig.settle(click(nav["back"].center))
    assert sh.tasks.find("notes") is None and sh.tasks.find("about") is not None
    rig.settle(click(nav["home"].center))
    assert sh.tasks.find("about").window.minimised


def test_small_screens_open_apps_full_screen(rig_factory):
    r = rig_factory(size=(540, 960))
    t = r.shell.open_app_id("calculator")
    assert t.window.maximised and t.window.rect == r.shell.work_area()


def test_windows_hide_while_drawer_is_open(rig):
    sh = rig.shell
    ov = M.ODE().overlays
    t = sh.open_app_id("about")
    rig.settle([key(pygame.K_F2)])
    assert t.window not in ov.windows
    rig.settle([key(pygame.K_ESCAPE)])
    assert t.window in ov.windows


def test_recents_lists_switches_and_closes(rig):
    sh = rig.shell
    a = sh.open_app_id("about")
    n = sh.open_app_id("notes")
    rig.settle([key(pygame.K_F3)])
    rc = sh.recents
    assert rc.is_open and rc.order() == [n, a]
    assert a.snapshot is not None and n.snapshot is not None
    # click the second card: About comes to the front
    rig.settle([wheel(0, x=1)])
    rig.settle(click(rc.card_rect(1).center))
    assert not rc.is_open and sh.tasks.tasks[-1] is a
    # swipe a card up to close it
    rig.settle([key(pygame.K_F3)])
    rig.settle(drag(rc.card_rect(0).center, (rc.card_rect(0).centerx, 60)))
    assert a not in sh.tasks.tasks and n in sh.tasks.tasks
    # the close button
    rig.settle(click(rc.close_rect(0).center))
    assert sh.tasks.tasks == [] and not rc.is_open


def test_recents_opens_by_swiping_up_from_the_nav_bar(rig):
    sh = rig.shell
    sh.open_app_id("about")
    y = sh.home.nav_rect().centery
    rig.settle(drag((200, y), (200, y - 200)))
    assert sh.recents.is_open
    rig.settle(click(sh.recents.clear_rect().center))
    assert sh.tasks.tasks == []


def test_external_app_runs_as_a_process(rig, home_dir):
    sh = rig.shell
    e = AppEntry("sleeper", "Sleeper", command=[sys.executable, "-c", "import time; time.sleep(30)"])
    t = sh.open_app(e)
    assert t.proc is not None and t.proc.poll() is None
    rig.settle([key(pygame.K_F3)])
    assert sh.recents.order() == [t]
    sh.tasks.close_task(t)
    t.proc.wait(timeout=10)
    assert t not in sh.tasks.tasks


def test_a_missing_program_gives_a_notification(rig):
    sh = rig.shell
    before = len(sh.notes)
    assert sh.open_app(AppEntry("nope", "Nope", command=["no-such-program-ode-gui"])) is None
    assert len(sh.notes) == before + 1 and "Nope" in sh.notes.items[0].title


# ---------------------------------------------------------------- panel
def test_panel_pull_down_and_pull_again_for_all(rig):
    sh = rig.shell
    for i in range(5):
        sh.notes.add("Note %d" % i, "text")
    rig.settle(drag((640, 10), (640, 300)))
    assert sh.panel.stage == 1
    assert len(sh.panel.visible_cards()) == 2
    rig.settle(drag((640, 60), (640, 400)))
    assert sh.panel.stage == 2
    assert len(sh.panel.visible_cards()) == len(sh.notes) == 6
    rig.settle(drag((640, 600), (640, 100)))
    assert sh.panel.stage == 1
    rig.settle(click((640, 780)))           # outside the panel
    assert sh.panel.stage == 0


def test_panel_clear_all_and_dismiss(rig):
    sh = rig.shell
    sh.notes.add("One")
    sh.notes.add("Two")
    rig.settle([key(pygame.K_F4)])
    first = sh.panel.visible_cards()[0]
    rig.settle(click(sh.panel.card_close_rect(0).center))
    assert first not in sh.notes.items and len(sh.notes) == 2
    rig.settle(click(sh.panel.clear_rect().center))
    assert len(sh.notes) == 0


def test_panel_quick_settings(rig):
    sh = rig.shell
    rig.settle(click((640, 10)))            # a click on the status bar opens it too
    assert sh.panel.stage == 1
    tiles = {tl[0]: r for tl, r in sh.panel.tile_rects()}
    rig.settle(click(tiles["theme"].center))
    assert sh.cfg["theme"] == "light" and M.ODE().theme["bg"] == light_bg()
    rig.settle(click(tiles["usage"].center))
    assert Config.load(sh.cfg.dir)["usage_widget"] is True
    rig.settle(click(tiles["settings"].center))
    assert not sh.panel.is_open and sh.tasks.find("settings") is not None


@pytest.mark.parametrize("action,label", [("poweroff", "Power off"), ("reboot", "Restart")])
def test_power_menu_asks_first(rig_factory, action, label):
    r = rig_factory({"power": {"poweroff": ["fake-poweroff"], "reboot": ["fake-reboot"]}})
    sh = r.shell
    ov = M.ODE().overlays
    r.settle([key(pygame.K_F4)])
    gear, power = sh.panel.header_buttons()
    r.settle(click(power.center))
    pop = ov.popup
    assert pop is not None
    row = [rr for i, it, rr in pop._rows() if it and it[0] == label][0]
    r.settle(click(row.center))
    # a dialog is open and nothing ran yet
    assert ov.modals and r.power_calls == []
    dlg = ov.modals[-1]
    cancel = [b for b in dlg.buttons if b.text == "Cancel"][0]
    r.settle(click(cancel.rect.center))
    assert not ov.modals and r.power_calls == []
    # again, and confirm
    sh.panel.ask_power(action)
    r.settle()
    yes = [b for b in ov.modals[-1].buttons if b.text == label][0]
    r.settle(click(yes.rect.center))
    assert r.power_calls == [["fake-" + action]]


def test_power_in_review_mode_leaves_the_machine_alone(rig, monkeypatch):
    import ode_gui.shell as shell_mod
    monkeypatch.setattr(shell_mod, "default_power_command", lambda action: None)
    sh = rig.shell
    sh.open_app_id("about")
    assert sh.power("poweroff") is None
    assert rig.power_calls == [] and rig.app.running is False and sh.tasks.tasks == []


# ---------------------------------------------------------------- settings
def test_settings_save_and_reload(rig_factory, home_dir):
    r = rig_factory()
    sh = r.shell
    t = sh.open_settings()
    c = t.window.content.controls
    c["theme"].select(1)                     # Light
    c["font"].set(26)
    c["usage"].set(True)
    c["clock24"].set(False)
    saved = Config.load(str(home_dir))
    assert saved["theme"] == "light" and saved["font_size"] == 26
    assert saved["usage_widget"] is True and saved["clock_24h"] is False
    assert M.ODE().theme["bg"] == light_bg() and M.ODE().theme["font_size"] == 26
    # a new shell starts with what was saved
    M.ODE().set_theme("dark")
    r2 = rig_factory(saved)
    assert M.ODE().theme["bg"] == light_bg() and M.ODE().theme["font_size"] == 26
    assert r2.shell.home.usage_rect() is not None


def test_custom_json_theme_and_fallback(rig_factory, tmp_path):
    p = tmp_path / "mine.json"
    p.write_text(json.dumps({"extends": "dark", "name": "mine", "accent": [200, 20, 20]}))
    rig_factory({"theme": str(p)})
    assert M.ODE().theme["accent"] == (200, 20, 20)
    rig_factory({"theme": str(tmp_path / "missing.json")})
    assert M.ODE().theme["bg"] == dark_bg()


def test_settings_display_mode_is_saved(rig, monkeypatch):
    sh = rig.shell
    calls = []
    monkeypatch.setattr(M.ODE(), "configure", lambda **kw: calls.append(kw))
    t = sh.open_settings()
    t.window.content.controls["display"].select(1)
    assert Config.load(sh.cfg.dir)["fullscreen"] is True
    assert calls and calls[-1].get("fullscreen") is True


# ---------------------------------------------------------------- notifications
def test_programs_can_post_notifications(rig, home_dir):
    sh = rig.shell
    path = post(str(home_dir / "notifications"), "Hello", "from a script", "Script")
    sh.update(1.1)
    assert sh.notes.items[0].title == "Hello" and sh.notes.items[0].app == "Script"
    assert not os.path.exists(path)
    assert main(["notify", "From CLI", "body", "--config", str(home_dir)]) == 0
    sh.update(1.1)
    assert sh.notes.items[0].title == "From CLI"


def test_welcome_notification_only_once(rig_factory):
    r = rig_factory()
    assert r.shell.notes.items[-1].title.startswith("Welcome")
    r2 = rig_factory(dict(r.shell.cfg))
    assert not any(n.title.startswith("Welcome") for n in r2.shell.notes.items)


# ---------------------------------------------------------------- small apps
def test_calculator():
    assert evaluate("12×7") == "84"
    assert evaluate("1+2×3") == "7"
    assert evaluate("10÷4") == "2.5"
    assert evaluate("−5+2") == "−3"
    assert evaluate("50%") == "0.5"
    assert evaluate("1÷0") == "Error"
    assert evaluate("2+") == "Error"


def test_calculator_buttons(rig):
    t = rig.shell.open_app_id("calculator")
    rig.settle()
    calc = t.window.content.calc
    buttons = {b.text: b for b in t.window.content.walk() if isinstance(b, M.button)}
    for k in ("9", "×", "8", "="):
        rig.settle(click(buttons[k].rect.center))
    assert calc.display.text == "72"


def test_notes_are_saved(rig, home_dir):
    sh = rig.shell
    t = sh.open_app_id("notes")
    rig.settle()
    area = t.window.content.items[0]
    rig.settle(click(area.rect.center) + [typed("hello")])
    sh.tasks.close_task(t)
    assert (home_dir / "notes.txt").read_text(encoding="utf-8") == "hello"


def test_new_folder_dialog(rig):
    sh = rig.shell
    d = sh.home.new_folder()
    d.field.value = ""
    rig.settle([typed("Games"), key(pygame.K_RETURN)])
    assert sh.cfg["folders"][-1]["name"] == "Games"
    assert len(sh.home.folder_rects()) == 3


# ---------------------------------------------------------------- command line
def test_frames_command_line(home_dir, no_system_apps, tmp_path, capsys):
    M.ODE()._overlays = None
    shot = tmp_path / "shot.png"
    assert main(["--frames", "3", "--window", "800x600", "--config", str(home_dir),
                 "--screenshot", str(shot)]) == 0
    out = capsys.readouterr().out
    assert "ran 3 frames at 800x600" in out and __version__ in out
    assert shot.exists() and shot.stat().st_size > 1000
    M.ODE()._overlays = None
    M.ODE()._focus = None


def test_hotkeys_do_not_fire_under_a_dialog(rig):
    sh = rig.shell
    M.confirm("Q", "?")
    rig.settle([key(pygame.K_F2)])
    assert not sh.drawer.is_open
    rig.settle([key(pygame.K_ESCAPE)])
    rig.settle([key(pygame.K_F2)])
    assert sh.drawer.is_open


def test_resize_keeps_maximised_windows_fitting(rig):
    sh = rig.shell
    t = sh.open_app_id("about")
    t.window.maximise()
    M.ODE().configure(size=(1000, 700), fullscreen=False)
    rig.settle()
    assert t.window.rect == sh.work_area() and sh.work_area().w == 1000
    time.sleep(0)
