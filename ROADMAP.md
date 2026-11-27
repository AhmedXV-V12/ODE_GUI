# ODE_GUI - roadmap

A light, complete graphical shell built on ODE 2.0 (`ODE.py`). Status:
**0.2.0 (2026-11-27): milestones 1-8 done (the start-on-boot entry is
IFelxmOS's ode-gui.service, running `ode-gui session`), 9 waits for the
owner's go-ahead.**

## Decisions so far

- Name: ODE_GUI. Separate public repository on GitHub, AGPL-3.0, takes
  `ODE.py` from the ODE repo (same model as ODE installer).
- Targets: Windows (to review and test) and Linux: the screen of
  IFelxmOS 1.0 (IFelxOS2.5 without IFelxUi). The IFelxOS1.1 project is a
  separate project and is not touched by this roadmap.
- 2026-11-27, the owner: no app drawer like Android; the apps are on the
  desktop, and deleting one there removes it from the system for real.
- Build: Nuitka single file, same as ODE (`tools/build-elf.sh`).
- Look: similar to Android on phones and tablets (not desktop Android):
  an app grid, a pull-down panel and a home screen. The IFelx identity,
  not Google's look.

## Screens

1. **Home screen**
   - Clock and date.
   - Optional usage widget (CPU / RAM / battery), off by default.
   - Folders and a row of pinned apps.
2. **Desktop** (replaced the app drawer in 0.2)
   - Every installed app as an icon on the home screen, folders first.
   - Apps added or removed later appear or go by themselves.
   - Right-click: open, pin, folders, uninstall (removes it from the system).
3. **Pull-down panel (top)**
   - Notifications list, and a "clear all" button.
   - Power actions: Power off and Restart (with a confirm dialog).
   - Quick settings row at the top of the panel (Settings shortcut).
   - Pull down again to see the full notification list.
4. **Settings**
   - Theme (dark / light / custom JSON), font size, window or fullscreen.
   - Reachable from the panel, the dock and the desktop. Wi-Fi (0.2).
5. **Windows for apps**
   - Apps open as windows (`window` widget) on top of the home screen.
   - Optional: full-screen apps on small screens.
   - Overview of open windows (scroll up, like Android recents).

## Milestones (roadmap, in order)

1. Shell skeleton: scene switching, home screen, clock, folders.
2. App drawer fed from a `.desktop`-style list of apps (own format, JSON).
3. App windows: open, close, minimise, overview.
4. Top panel: notifications, quick settings, power menu.
5. Settings screen and theme switch.
6. Optional usage widget.
7. Linux build with Nuitka and a start-on-boot entry for the IFelxOS image.
8. Windows build for review, and a headless test suite (ODE's `app.frame`
   with scripted events, like `tests/test_ode.py`).
9. Public repo, README, screenshots, CHANGELOG, tag v0.1.

## Open questions (for later)

What 0.1.0 does for now is in brackets.

- Where app entries come from: a folder of JSON files, or the system's
  own menu files (for xv4.sh-style apps this needs a closer look first).
  [Answered 2026-11-27: xv4 3.x (IFelxOS2.5) keeps
  /dex/db/<package>/manifest.json with name, install_path, exec_path;
  xv4 2.x keeps /var/lib/xv4/packages/<package>/manifest. ODE_GUI reads
  both with IFelxUi's rule (a .desktop file in the package, or a
  graphical program), plus the system's .desktop files. Only real apps
  are listed; Settings is the shell's only own app.]
- How a "minimise" works for an app that is a separate process.
  [Built-in apps minimise; a separate program keeps its own window and
  is listed in recents, where closing its card stops it.]
- Whether the notification list is fed by the system or only by apps.
  [Both: the shell posts its own, and any program can drop a JSON file
  in `<config>/notifications/` or run `ode-gui notify`.]
