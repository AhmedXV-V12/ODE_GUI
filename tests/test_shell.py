import json
import os
import sys
import time

import pygame
import pytest

import ODE as M
from conftest import click, drag, key, move, typed, wheel
from ode_gui import __version__, packages, ui
from ode_gui.apps import AppEntry, AppRegistry, is_gui_program, parse_desktop_file, system_apps, xv4_apps
from ode_gui.home import FolderItem
from ode_gui.config import DEFAULTS, Config
from ode_gui.notifications import post
from ode_gui.settings import THEMES
from ode_gui.shell import main
from ode_gui.windows import AppWindow

FOLDER = {"folders": [{"name": "Tools", "apps": ["alpha", "beta", "gamma"]}]}


def light_bg():
    return tuple(json.load(open(THEMES["light"]))["bg"])


def dark_bg():
    return tuple(json.load(open(THEMES["dark"]))["bg"])


# ---------------------------------------------------------------- config
def test_config_defaults_save_and_reload(tmp_path):
    c = Config.load(str(tmp_path))
    assert c["theme"] == "dark" and c["usage_widget"] is False and c["font_size"] == 22
    assert c["wallpaper"] == "background.png" and c["pinned"] == ["settings"] and c["folders"] == []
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
def test_only_settings_is_built_in(tmp_path, no_system_apps):
    reg = AppRegistry(str(tmp_path))
    assert [a.id for a in reg.refresh()] == ["settings"]


def test_registry_merges_json_and_folder_apps(tmp_path, no_system_apps):
    (tmp_path / "apps.json").write_text(json.dumps({"apps": [
        {"id": "editor", "name": "Editor", "command": ["true"]},
        {"name": "No command"},
        {"id": "other-os", "name": "Other OS", "command": "x",
         "platform": "windows" if not sys.platform.startswith("win") else "linux"},
    ]}))
    (tmp_path / "apps").mkdir()
    (tmp_path / "apps" / "game.json").write_text(json.dumps({"id": "game", "name": "Game", "command": "game --full"}))
    reg = AppRegistry(str(tmp_path))
    ids = [a.id for a in reg.refresh()]
    assert sorted(ids) == ["editor", "game", "settings"]
    assert reg.get("game").argv()[-1] == "--full"
    assert [a.id for a in reg.search("edi")] == ["editor"]


def test_system_reader_can_be_swapped(tmp_path, monkeypatch):
    monkeypatch.setattr(AppRegistry, "system_reader",
                        staticmethod(lambda: [AppEntry("sys:x", "System X", command=["x"], source="system")]))
    reg = AppRegistry(str(tmp_path))
    reg.refresh()
    assert reg.get("sys:x").source == "system"


def _write(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text if isinstance(text, bytes) else text.encode("utf-8"))


def test_desktop_files(tmp_path):
    root = str(tmp_path / "sys")
    apps = os.path.join(root, "usr", "share", "applications")
    _write(os.path.join(apps, "viewer.desktop"),
           "[Desktop Entry]\nType=Application\nName=Viewer\nExec=viewer --open %F\nIcon=viewer\n"
           "Keywords=image;photo;\n[Desktop Action New]\nName=Not this\n")
    _write(os.path.join(apps, "hidden.desktop"), "[Desktop Entry]\nType=Application\nName=Hidden\nExec=h\nNoDisplay=true\n")
    _write(os.path.join(apps, "link.desktop"), "[Desktop Entry]\nType=Link\nName=Web\nURL=http://x\n")
    _write(os.path.join(apps, "gnome.desktop"), "[Desktop Entry]\nName=Gnome only\nExec=g\nOnlyShowIn=GNOME;\n")
    _write(os.path.join(root, "usr", "share", "icons", "hicolor", "64x64", "apps", "viewer.png"), b"png")
    e = parse_desktop_file(os.path.join(apps, "viewer.desktop"), root)
    assert e.name == "Viewer" and e.argv() == ["viewer", "--open"] and "photo" in e.keywords
    assert e.icon and e.icon.endswith("viewer.png")
    assert [a.name for a in system_apps(root)] == ["Viewer"]


def _elf(libs=b""):
    return b"\x7fELF" + b"\0" * 60 + libs


def test_xv4_3_packages(tmp_path):
    root = str(tmp_path / "sys")
    # an app with its own .desktop file naming its program relatively
    _write(os.path.join(root, "dex/apps/painter/painter"), _elf(b"libSDL2-2.0.so.0"))
    _write(os.path.join(root, "dex/apps/painter/share/painter.desktop"),
           "[Desktop Entry]\nType=Application\nName=Painter\nExec=painter %f\n")
    _write(os.path.join(root, "dex/apps/painter/painter.png"), b"png")
    _write(os.path.join(root, "dex/db/painter/manifest.json"), json.dumps(
        {"name": "painter", "version": "1.0", "install_path": "/dex/apps/painter",
         "exec_path": "/dex/apps/painter/painter"}))
    # a graphical program without a .desktop file
    _write(os.path.join(root, "dex/apps/game/game"), _elf(b"libX11.so.6"))
    _write(os.path.join(root, "dex/db/game/manifest.json"), json.dumps(
        {"name": "game", "install_path": "/dex/apps/game", "exec_path": "/dex/apps/game/game"}))
    # a command-line tool is an app too: it opens in the Terminal
    _write(os.path.join(root, "dex/apps/tool/tool"), _elf(b"libc.so.6"))
    _write(os.path.join(root, "dex/db/tool/manifest.json"), json.dumps(
        {"name": "tool", "install_path": "/dex/apps/tool", "exec_path": "/dex/apps/tool/tool"}))
    # the shell's own package (it replaces /ode-gui.bin) is never on the desktop
    _write(os.path.join(root, "dex/apps/ode-gui.bin/ode-gui.bin"), _elf())
    _write(os.path.join(root, "dex/db/ode-gui.bin/manifest.json"), json.dumps(
        {"name": "ode-gui.bin", "install_path": "/dex/apps/ode-gui.bin", "system_file": "/ode-gui.bin",
         "exec_path": "/dex/apps/ode-gui.bin/ode-gui.bin"}))
    _write(os.path.join(root, "dex/db/gone/manifest.json"), json.dumps(
        {"name": "gone", "install_path": "/dex/apps/gone", "exec_path": "/dex/apps/gone/gone"}))
    _write(os.path.join(root, "dex/db/broken/manifest.json"), "{")
    apps = {a.id: a for a in xv4_apps(root)}
    assert sorted(apps) == ["xv4:game", "xv4:painter", "xv4:tool"]
    assert apps["xv4:tool"].terminal and not apps["xv4:game"].terminal and not apps["xv4:painter"].terminal
    assert apps["xv4:tool"].icon is None                # a letter tile is drawn for it
    p = apps["xv4:painter"]
    assert p.name == "Painter" and p.argv() == ["/dex/apps/painter/painter"] and p.source == "xv4"
    assert p.icon.endswith("painter.png")
    assert apps["xv4:game"].argv() == ["/dex/apps/game/game"]
    assert sorted(a.id for a in system_apps(root)) == ["xv4:game", "xv4:painter", "xv4:tool"]


def test_xv4_2_packages(tmp_path):
    root = str(tmp_path / "sys")
    _write(os.path.join(root, "usr/local/bin/joda"), _elf(b"libgtk-3.so.0"))
    _write(os.path.join(root, "usr/local/bin/joda-cli"), _elf())
    _write(os.path.join(root, "var/lib/xv4/packages/joda/manifest"),
           "PACKAGE: joda\nVERSION: 1\nINSTALL_DIR: /usr/local/bin\nFILES:\njoda-cli\njoda\n")
    _write(os.path.join(root, "usr/local/bin/xv3"), _elf())
    _write(os.path.join(root, "var/lib/xv4/packages/xv3/manifest"), "PACKAGE: xv3\nINSTALL_DIR: /usr/local/bin\nFILES:\nxv3\n")
    apps = xv4_apps(root)
    assert [(a.id, a.argv(), a.terminal) for a in apps] == [("xv4:joda", ["/usr/local/bin/joda"], False),
                                                           ("xv4:xv3", ["/usr/local/bin/xv3"], True)]


def test_command_line_apps_run_in_the_terminal(tmp_path, monkeypatch):
    from ode_gui import apps as A
    started = []

    class P:
        def __init__(self, argv, **kw):
            started.append(argv)
    monkeypatch.setattr(A.subprocess, "Popen", P)
    tool = AppEntry("xv4:tool", "tool", command=["/dex/apps/tool/tool", "-v"], terminal=True)
    monkeypatch.setattr(A, "find_terminal", lambda: ["/dex/apps/ifelx-terminal/terminal.bin", "--hold", "-e"])
    A.launch(tool)
    assert started[-1] == ["/dex/apps/ifelx-terminal/terminal.bin", "--hold", "-e", "/dex/apps/tool/tool", "-v"]
    monkeypatch.setattr(A, "find_terminal", lambda: None)
    with pytest.raises(OSError, match="ifelx-terminal"):
        A.launch(tool)
    A.launch(AppEntry("g", "g", command=["/x/g"]))
    assert started[-1] == ["/x/g"]


def test_desktop_files_that_ask_for_a_terminal(tmp_path):
    p = tmp_path / "top.desktop"
    p.write_text("[Desktop Entry]\nType=Application\nName=top\nExec=top\nTerminal=true\n")
    e = parse_desktop_file(str(p))
    assert e.terminal and e.argv() == ["top"]


def test_gui_program_detection(tmp_path):
    p = tmp_path / "x.AppImage"
    p.write_bytes(b"anything")
    assert is_gui_program(str(p))
    p = tmp_path / "script.sh"
    p.write_bytes(b"#!/bin/sh\nlibX11.so\n")
    assert not is_gui_program(str(p))


# ---------------------------------------------------------------- home and wallpaper
def test_home_renders_clock_and_dock(rig):
    sh = rig.shell
    screen = M.ODE().screen()
    assert screen.get_size() == (1280, 800)
    cx, cy = sh.home.clock_pos()
    area = pygame.Rect(cx - 150, cy, 300, sh.home.clock_size())
    white = sum(1 for x in range(area.x, area.right, 3) for y in range(area.y, area.bottom, 3)
                if screen.get_at((x, y))[:3] == (255, 255, 255))
    assert white > 50
    assert [a.id for a, _r in sh.home.dock_rects()] == ["settings"]
    assert sh.home.usage_rect() is None       # off by default


def test_wallpaper_is_an_ifelxos_picture(rig):
    sh = rig.shell
    path = ui.wallpaper_path(sh.cfg["wallpaper"])
    assert os.path.basename(path) == "background.png" and os.path.isfile(path)
    names = [n for n, _p in ui.wallpaper_choices()]
    assert names[0] == "background.png" and "ifelx-glow.png" in names
    # the wallpaper itself is on screen (a corner pixel matches the picture)
    pic = ui.wallpaper(M.ODE().screen().get_size(), sh.cfg["wallpaper"])
    assert M.ODE().screen().get_at((640, 320)) == pic.get_at((640, 320))


def test_home_text_follows_the_wallpaper_not_the_theme(rig_factory):
    r = rig_factory({"theme": "light"})
    assert M.ODE().theme["bg"] == light_bg()
    assert ui.wall_is_dark("background.png")
    assert r.shell.home.on_wall()[0] == (255, 255, 255)


def test_usage_widget_reads_the_system(rig_factory):
    r = rig_factory({"usage_widget": True})
    r.shell.update(1.5)
    u = r.shell.usage
    assert u is not None and u["mem"] is not None and 0 < u["mem"] <= 100
    assert r.shell.home.usage_rect() is not None
    r.frame()


def test_dock_click_opens_app_and_folder_opens(rig_factory):
    r = rig_factory(dict(FOLDER, pinned=["alpha", "settings"]))
    sh = r.shell
    app, rect = sh.home.dock_rects()[0]
    r.settle(click(rect.center))
    assert app.id == "alpha" and sh.tasks.find("alpha") is not None
    sh.tasks.close_all()
    r.settle(click(sh.home.item_rect(("folder", 0)).center))
    assert sh.folder.is_open and [a.id for a in sh.folder.grid.apps] == ["alpha", "beta", "gamma"]
    r.settle([key(pygame.K_ESCAPE)])
    assert not sh.folder.is_open


def test_pinned_apps_that_are_not_installed_are_not_shown(rig_factory):
    r = rig_factory({"pinned": ["gone", "settings"]})
    assert [a.id for a, _r in r.shell.home.dock_rects()] == ["settings"]


# ---------------------------------------------------------------- desktop
def _desktop(sh):
    return [i.id for i in sh.home.grid.apps]


def test_desktop_shows_every_installed_app(rig):
    sh = rig.shell
    assert _desktop(sh) == ["alpha", "beta", "gamma", "settings"]
    for app_id in _desktop(sh):
        assert sh.home.desktop_rect().contains(sh.home.item_rect(("app", app_id)))
    assert not hasattr(sh, "drawer")


def test_apps_in_a_folder_are_not_repeated_on_the_desktop(rig_factory):
    r = rig_factory(FOLDER)
    sh = r.shell
    assert _desktop(sh) == ["folder:0", "settings"]
    assert isinstance(sh.home.grid.apps[0], FolderItem)
    sh.toggle_in_folder("beta", 0)          # out of the folder: back on the desktop
    assert _desktop(sh) == ["folder:0", "beta", "settings"]


def test_desktop_click_opens_the_app(rig):
    sh = rig.shell
    rig.settle(click(sh.home.item_rect(("app", "beta")).center))
    t = sh.tasks.find("beta")
    assert t is not None and t.window in M.ODE().overlays.windows


def test_new_apps_show_up_and_removed_ones_go(rig, home_dir):
    sh = rig.shell
    os.makedirs(home_dir / "apps", exist_ok=True)       # installed while the shell runs
    late = home_dir / "apps" / "late.json"
    late.write_text(json.dumps({"id": "late", "name": "Late App", "command": ["x"]}))
    sh.update(2.1)
    assert "late" in _desktop(sh)
    late.unlink()
    sh.update(2.1)
    assert "late" not in _desktop(sh)


def test_desktop_context_menu_pins_and_adds_to_folder(rig_factory):
    r = rig_factory(FOLDER)
    sh = r.shell
    r.settle(click(sh.home.item_rect(("app", "settings")).center, button=3))
    labels = [it[0] for it in M.ODE().overlays.popup.items if it]
    assert "Unpin from dock" in labels and "Add to Tools" in labels
    assert "Uninstall…" not in labels               # Settings is part of the shell
    sh.toggle_pin("beta")
    sh.toggle_in_folder("settings", 0)
    saved = Config.load(sh.cfg.dir)
    assert "beta" in saved["pinned"] and "settings" in saved["folders"][0]["apps"]


def test_f2_shows_the_desktop(rig):
    sh = rig.shell
    t = sh.open_app_id("alpha")
    rig.settle([key(pygame.K_F2)])
    assert t.window.minimised


def test_desktop_scrolls_when_full(rig_factory, home_dir):
    many = [{"id": "app%02d" % i, "name": "App %02d" % i, "command": ["x"]} for i in range(60)]
    (home_dir / "apps.json").write_text(json.dumps({"apps": many}))
    r = rig_factory()
    sh = r.shell
    assert sh.home.grid.max_scroll() > 0
    r.settle([move(sh.home.desktop_rect().center), wheel(-3)])
    assert sh.home.grid.scroll > 0


# ---------------------------------------------------------------- uninstall
def _system(root):
    """A small system tree: Chromium from the image (a system record) and
    an xv4 3.x package, plus files that belong to neither."""
    _write(os.path.join(root, "usr/lib/chromium/chromium"), _elf(b"libX11.so.6"))
    _write(os.path.join(root, "usr/lib/chromium/locales/en.pak"), b"x")
    _write(os.path.join(root, "usr/bin/chromium"), "#!/bin/sh\nexec /usr/lib/chromium/chromium\n")
    _write(os.path.join(root, "usr/share/applications/chromium.desktop"),
           "[Desktop Entry]\nType=Application\nName=Chromium\nExec=chromium %U\n")
    _write(os.path.join(root, "dex/db/chromium/manifest.json"), json.dumps(
        {"name": "chromium", "kind": "system",
         "files": ["/usr/lib/chromium", "/usr/bin/chromium", "/usr/share/applications/chromium.desktop"]}))
    _write(os.path.join(root, "dex/apps/painter/painter"), _elf(b"libSDL2-2.0.so.0"))
    _write(os.path.join(root, "dex/db/painter/manifest.json"), json.dumps(
        {"name": "painter", "install_path": "/dex/apps/painter", "exec_path": "/dex/apps/painter/painter",
         "symlink_path": "/usr/local/bin/painter"}))
    os.makedirs(os.path.join(root, "usr/local/bin"), exist_ok=True)
    try:
        os.symlink("/dex/apps/painter/painter", os.path.join(root, "usr/local/bin/painter"))
    except (OSError, NotImplementedError):
        pass                    # Windows without the right to make links
    _write(os.path.join(root, "usr/lib/libkeep.so"), b"keep")
    _write(os.path.join(root, "usr/share/applications/plain.desktop"),
           "[Desktop Entry]\nType=Application\nName=Plain\nExec=plain\n")


@pytest.fixture
def sys_rig(rig_factory, tmp_path, monkeypatch):
    root = str(tmp_path / "sys")
    _system(root)
    monkeypatch.setattr(AppRegistry, "system_reader", staticmethod(lambda: system_apps(root)))
    r = rig_factory({"pinned": ["desktop:chromium", "settings"],
                     "folders": [{"name": "Web", "apps": ["desktop:chromium"]}]})
    r.shell.system_root = root
    r.root = root
    return r


def test_only_apps_with_a_package_record_can_be_uninstalled(sys_rig):
    reg = sys_rig.shell.registry
    assert packages.can_uninstall(reg.get("desktop:chromium"))
    assert packages.can_uninstall(reg.get("xv4:painter"))
    assert not packages.can_uninstall(reg.get("desktop:plain"))      # a .desktop file nobody recorded
    assert not packages.can_uninstall(reg.get("settings"))
    labels = [it[0] for it in sys_rig.shell.app_menu(reg.get("xv4:painter")) if it]
    assert "Uninstall…" in labels
    assert "Uninstall…" not in [it[0] for it in sys_rig.shell.app_menu(reg.get("desktop:plain")) if it]


def test_uninstall_asks_then_removes_the_app_from_the_system(sys_rig):
    r, sh, root = sys_rig, sys_rig.shell, sys_rig.root
    ov = M.ODE().overlays
    sh.toggle_in_folder("desktop:chromium", 0)      # on the desktop, not in the folder
    r.settle(click(sh.home.item_rect(("app", "desktop:chromium")).center, button=3))
    item = [it for it in ov.popup.items if it and it[0] == "Uninstall…"][0]
    ov.popup = None
    item[1]()
    r.settle()
    assert ov.modals and os.path.exists(os.path.join(root, "usr/lib/chromium"))    # asked, nothing gone yet
    cancel = [b for b in ov.modals[-1].buttons if b.text == "Cancel"][0]
    r.settle(click(cancel.rect.center))
    assert os.path.exists(os.path.join(root, "usr/bin/chromium"))
    sh.ask_uninstall(sh.registry.get("desktop:chromium"))
    r.settle()
    yes = [b for b in ov.modals[-1].buttons if b.text == "Uninstall"][0]
    r.settle(click(yes.rect.center))
    for gone in ("usr/lib/chromium", "usr/bin/chromium", "usr/share/applications/chromium.desktop",
                 "dex/db/chromium"):
        assert not os.path.exists(os.path.join(root, gone)), gone
    assert os.path.exists(os.path.join(root, "usr/lib/libkeep.so"))
    assert sh.registry.get("desktop:chromium") is None and "desktop:chromium" not in _desktop(sh)
    saved = Config.load(sh.cfg.dir)
    assert saved["pinned"] == ["settings"] and saved["folders"][0]["apps"] == []


def test_uninstall_an_xv4_package_like_xv4_remove(sys_rig):
    sh, root = sys_rig.shell, sys_rig.root
    assert sh.uninstall("xv4:painter")
    assert not os.path.exists(os.path.join(root, "dex/apps/painter"))
    assert not os.path.exists(os.path.join(root, "dex/db/painter"))
    assert not os.path.lexists(os.path.join(root, "usr/local/bin/painter"))
    assert os.path.isdir(os.path.join(root, "usr/local/bin")) and os.path.isdir(os.path.join(root, "dex/apps"))
    assert "xv4:painter" not in _desktop(sh)


def test_uninstall_closes_the_running_app(sys_rig, monkeypatch):
    sh = sys_rig.shell
    app = sh.registry.get("xv4:painter")
    app.command = [sys.executable, "-c", "import time; time.sleep(30)"]
    t = sh.open_app(app)
    assert t is not None and t.proc.poll() is None
    assert sh.uninstall("xv4:painter")
    t.proc.wait(10)
    assert sh.tasks.find("xv4:painter") is None


def test_a_failed_uninstall_says_why_and_keeps_the_app(sys_rig, monkeypatch):
    sh = sys_rig.shell

    def denied(app, root="/"):
        raise PermissionError("Permission denied: '/usr/lib/chromium'")
    monkeypatch.setattr(packages, "uninstall", denied)
    assert not sh.uninstall("desktop:chromium")
    assert sh.registry.get("desktop:chromium") is not None
    assert sh.notes.items[0].title == "Could not uninstall Chromium" and "Permission" in sh.notes.items[0].text


@pytest.mark.parametrize("bad", ["/", "/usr", "/usr/lib", "/etc", "/dex/apps", "/dex/db", "/usr/share/applications",
                                 "relative/path", "/usr/lib/../bin", "/usr//lib/x", "/proc/1", "/opt"])
def test_uninstall_never_touches_system_folders(bad, tmp_path):
    with pytest.raises(packages.UninstallError):
        packages.check_path(bad)
    root = str(tmp_path / "sys")
    _write(os.path.join(root, "usr/lib/libkeep.so"), b"keep")
    _write(os.path.join(root, "dex/db/evil/manifest.json"), json.dumps({"name": "evil", "kind": "system",
                                                                         "files": [bad]}))
    app = AppEntry("x", "Evil", command=["x"], package={"kind": "system", "name": "evil",
                                                        "manifest": "/dex/db/evil/manifest.json"})
    with pytest.raises(packages.UninstallError):
        packages.uninstall(app, root)
    assert os.path.exists(os.path.join(root, "usr/lib/libkeep.so"))
    assert os.path.exists(os.path.join(root, "dex/db/evil/manifest.json"))     # nothing was removed


def test_uninstall_an_xv4_2_package(tmp_path):
    root = str(tmp_path / "sys")
    _write(os.path.join(root, "usr/local/bin/joda"), _elf(b"libgtk-3.so.0"))
    _write(os.path.join(root, "usr/local/bin/joda-cli"), _elf())
    _write(os.path.join(root, "usr/local/bin/other"), _elf())
    _write(os.path.join(root, "var/lib/xv4/packages/joda/manifest"),
           "PACKAGE: joda\nINSTALL_DIR: /usr/local/bin\nFILES:\njoda-cli\njoda\n")
    app = xv4_apps(root)[0]
    removed = packages.uninstall(app, root)
    assert removed == ["/usr/local/bin/joda-cli", "/usr/local/bin/joda", "/var/lib/xv4/packages/joda"]
    assert os.listdir(os.path.join(root, "usr/local/bin")) == ["other"]


# ---------------------------------------------------------------- windows
def test_windows_open_minimise_restore_maximise_close(rig):
    sh = rig.shell
    ov = M.ODE().overlays
    t = sh.open_app_id("alpha")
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


def test_window_apps_open_once_and_close_from_back(rig):
    sh = rig.shell
    a = sh.open_app_id("alpha")
    assert sh.open_app_id("alpha") is a and len(sh.tasks.tasks) == 1
    sh.open_app_id("beta")
    rig.settle()
    nav = dict(sh.home.nav_buttons())
    rig.settle(click(nav["back"].center))
    assert sh.tasks.find("beta") is None and sh.tasks.find("alpha") is not None
    rig.settle(click(nav["home"].center))
    assert sh.tasks.find("alpha").window.minimised


def test_small_screens_open_apps_full_screen(rig_factory):
    r = rig_factory(size=(540, 960))
    t = r.shell.open_app_id("settings")
    assert t.window.maximised and t.window.rect == r.shell.work_area()


def test_windows_hide_while_the_panel_is_open(rig):
    sh = rig.shell
    ov = M.ODE().overlays
    t = sh.open_app_id("alpha")
    rig.settle([key(pygame.K_F4)])
    assert t.window not in ov.windows
    rig.settle([key(pygame.K_ESCAPE)])
    assert t.window in ov.windows


def test_recents_lists_switches_and_closes(rig):
    sh = rig.shell
    a = sh.open_app_id("alpha")
    b = sh.open_app_id("beta")
    rig.settle([key(pygame.K_F3)])
    rc = sh.recents
    assert rc.is_open and rc.order() == [b, a]
    assert a.snapshot is not None and b.snapshot is not None
    rig.settle([wheel(0, x=1)])
    rig.settle(click(rc.card_rect(1).center))
    assert not rc.is_open and sh.tasks.tasks[-1] is a
    rig.settle([key(pygame.K_F3)])
    rig.settle(drag(rc.card_rect(0).center, (rc.card_rect(0).centerx, 60)))     # swipe up closes
    assert a not in sh.tasks.tasks and b in sh.tasks.tasks
    rig.settle(click(rc.close_rect(0).center))
    assert sh.tasks.tasks == [] and not rc.is_open


def test_recents_opens_by_swiping_up_from_the_nav_bar(rig):
    sh = rig.shell
    sh.open_app_id("alpha")
    y = sh.home.nav_rect().centery
    rig.settle(drag((200, y), (200, y - 200)))
    assert sh.recents.is_open
    rig.settle(click(sh.recents.clear_rect().center))
    assert sh.tasks.tasks == []


def test_external_app_runs_as_a_process(rig):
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


POWER = {"power": {"poweroff": ["fake-poweroff"], "reboot": ["fake-reboot"], "suspend": ["fake-suspend"]}}


def test_quick_settings_have_no_full_screen_tile(rig):
    keys = [tl[0] for tl, _r in rig.shell.panel.tile_rects()]
    assert keys == ["settings", "theme", "usage"]


def test_power_button_opens_the_power_sheet(rig_factory):
    r = rig_factory(POWER)
    sh = r.shell
    r.settle([key(pygame.K_F4)])
    _gear, power = sh.panel.header_buttons()
    r.settle(click(power.center))
    assert sh.power_sheet.is_open and not sh.panel.is_open
    assert [k for k, _r in sh.power_sheet.button_rects()] == ["poweroff", "reboot", "suspend", "logout"]
    r.settle(click(sh.power_sheet.cancel_rect().center))
    assert not sh.power_sheet.is_open and r.power_calls == []


@pytest.mark.parametrize("action,label", [("poweroff", "Power off"), ("reboot", "Restart")])
def test_power_off_and_restart_ask_first(rig_factory, action, label):
    r = rig_factory(POWER)
    sh = r.shell
    ov = M.ODE().overlays
    sh.power_sheet.open()
    r.settle()
    r.settle(click(dict(sh.power_sheet.button_rects())[action].center))
    assert ov.modals and r.power_calls == []            # a question, and nothing ran
    cancel = [b for b in ov.modals[-1].buttons if b.text == "Cancel"][0]
    r.settle(click(cancel.rect.center))
    assert not ov.modals and r.power_calls == []
    sh.power_sheet.open()
    r.settle()
    r.settle(click(dict(sh.power_sheet.button_rects())[action].center))
    yes = [b for b in ov.modals[-1].buttons if b.text == label][0]
    r.settle(click(yes.rect.center))
    assert r.power_calls == [["fake-" + action]]


def test_sleep_runs_at_once(rig_factory):
    r = rig_factory(POWER)
    sh = r.shell
    sh.power_sheet.open()
    r.settle()
    r.settle(click(dict(sh.power_sheet.button_rects())["suspend"].center))
    assert not M.ODE().overlays.modals and r.power_calls == [["fake-suspend"]]


def test_log_out_asks_then_ends_the_shell(rig):
    sh = rig.shell
    ov = M.ODE().overlays
    sh.open_app_id("alpha")
    sh.power_sheet.open()
    rig.settle()
    rig.settle(click(dict(sh.power_sheet.button_rects())["logout"].center))
    assert ov.modals and rig.app.running
    yes = [b for b in ov.modals[-1].buttons if b.text == "Log out"][0]
    rig.settle(click(yes.rect.center))
    assert rig.power_calls == [] and not rig.app.running and sh.tasks.tasks == []


def test_power_sheet_closes_by_escape_and_outside_click(rig):
    sh = rig.shell
    sh.power_sheet.open()
    rig.settle([key(pygame.K_ESCAPE)])
    assert not sh.power_sheet.is_open
    sh.power_sheet.open()
    rig.settle(click((10, 60)))
    assert not sh.power_sheet.is_open


def test_power_in_review_mode_leaves_the_machine_alone(rig, monkeypatch):
    import ode_gui.shell as shell_mod
    monkeypatch.setattr(shell_mod, "default_power_command", lambda action: None)
    sh = rig.shell
    sh.open_app_id("alpha")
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
    c["wallpaper"].select("ifelx-glow.png")
    saved = Config.load(str(home_dir))
    assert saved["theme"] == "light" and saved["font_size"] == 26 and saved["wallpaper"] == "ifelx-glow.png"
    assert saved["usage_widget"] is True and saved["clock_24h"] is False
    assert M.ODE().theme["bg"] == light_bg() and M.ODE().theme["font_size"] == 26
    M.ODE().set_theme("dark")
    r2 = rig_factory(saved)                  # a new shell starts with what was saved
    assert M.ODE().theme["bg"] == light_bg() and M.ODE().theme["font_size"] == 26
    assert r2.shell.home.usage_rect() is not None
    assert os.path.basename(ui.wallpaper_path(r2.shell.cfg["wallpaper"])) == "ifelx-glow.png"


def test_wallpaper_picker_click(rig):
    sh = rig.shell
    t = sh.open_settings()
    rig.settle()
    walls = t.window.content.controls["wallpaper"]
    i = [n for n, _p in walls.choices].index("ifelx-band.png")
    rig.settle(click(walls.thumb_rect(i).center))
    assert sh.cfg["wallpaper"] == "ifelx-band.png"


def test_custom_json_theme_and_fallback(rig_factory, tmp_path):
    p = tmp_path / "mine.json"
    p.write_text(json.dumps({"extends": "dark", "name": "mine", "accent": [200, 20, 20]}))
    rig_factory({"theme": str(p)})
    assert M.ODE().theme["accent"] == (200, 20, 20)
    rig_factory({"theme": str(tmp_path / "missing.json")})
    assert M.ODE().theme["bg"] == dark_bg()


def test_settings_has_no_window_or_fullscreen_choice(rig):
    t = rig.shell.open_settings()
    c = t.window.content.controls
    assert "display" not in c and "fullscreen" not in Config.load(rig.shell.cfg.dir)
    assert all("Fullscreen" not in o for g in t.window.content.walk() if isinstance(g, M.radio_group) for o in g.options)


def test_shell_fills_the_screen_on_linux(monkeypatch):
    import ode_gui.shell as shell_mod
    seen = {}

    class FakeApp:
        def __init__(self, title, size, fullscreen, **kw):
            seen["fullscreen"] = fullscreen

        def add(self, *a):
            pass

        def switch(self, *a):
            pass

    monkeypatch.setattr(shell_mod, "ShellApp", FakeApp)
    monkeypatch.setattr(shell_mod, "Shell", lambda cfg, **kw: None)
    monkeypatch.setattr(shell_mod.sys, "platform", "linux")
    shell_mod.make_app(Config({}, "unused"))
    assert seen["fullscreen"] is True
    monkeypatch.setattr(shell_mod.sys, "platform", "win32")
    shell_mod.make_app(Config({}, "unused"))
    assert seen["fullscreen"] is False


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


def test_new_folder_dialog(rig):
    sh = rig.shell
    d = sh.home.new_folder()
    d.field.value = ""
    rig.settle([typed("Games"), key(pygame.K_RETURN)])
    assert sh.cfg["folders"][-1]["name"] == "Games"
    assert sh.home.item_rect(("folder", 0)) is not None and _desktop(sh)[0] == "folder:0"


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
    rig.settle([key(pygame.K_F4)])
    assert not sh.panel.is_open
    rig.settle([key(pygame.K_ESCAPE)])
    rig.settle([key(pygame.K_F4)])
    assert sh.panel.is_open


def test_resize_keeps_maximised_windows_fitting(rig):
    sh = rig.shell
    t = sh.open_app_id("alpha")
    t.window.maximise()
    M.ODE().configure(size=(1000, 700), fullscreen=False)
    rig.settle()
    assert t.window.rect == sh.work_area() and sh.work_area().w == 1000
    time.sleep(0)


# ---------------------------------------------------------------- nav bar over layers
def _nav(sh, name):
    return dict(sh.home.nav_buttons())[name].center


def test_nav_bar_works_over_recents_and_folders(rig_factory):
    r = rig_factory(FOLDER)
    sh = r.shell
    t = sh.open_app_id("alpha")
    r.settle([key(pygame.K_F3)])
    r.settle(click(_nav(sh, "recents")))
    assert not sh.recents.is_open
    r.settle([key(pygame.K_F3)])
    r.settle(click(_nav(sh, "back")))
    assert not sh.recents.is_open and t.window in M.ODE().overlays.windows
    r.settle([key(pygame.K_F3)])
    r.settle(click(_nav(sh, "home")))
    assert not sh.recents.is_open and t.window.minimised
    r.settle(click(sh.home.item_rect(("folder", 0)).center))
    assert sh.folder.is_open
    r.settle(click(_nav(sh, "back")))
    assert not sh.folder.is_open


def test_nav_bar_does_not_open_apps_under_it(rig):
    sh = rig.shell
    rig.settle(click(_nav(sh, "home")))
    assert sh.tasks.tasks == []
