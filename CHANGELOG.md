# Changelog

## 0.1.0 - 2026-11-27

First version.

Added
- Home screen: clock and date, folders (open, add/remove apps, new,
  rename, delete), a dock of pinned apps, an optional CPU / RAM / battery
  widget (off by default), status bar and Back / Home / Recents bar.
- App drawer: swipe up, mouse wheel, Up key, F2, Super key, or typing on
  the home screen. Scrolling grid of every app, search, pin to dock and
  add to folder from the right-click menu. The list is read again each
  time it opens.
- App sources: built-in apps, a JSON list, a folder with one JSON file
  per app, and the Linux `.desktop` files (a reader that can be swapped).
- Top panel: pull down from the status bar for quick settings and the
  latest notifications, again for all of them; "Clear all", dismiss one,
  Power off and Restart with a confirm dialog.
- Notifications from other programs through a folder, and
  `run.py notify`.
- Apps: built-in apps open as windows (minimise, maximise, close,
  full screen on small screens); other apps run as their own process.
- Recents: cards of the open apps; switch, drag up to close, Clear all.
- Settings: theme (IFelx dark, IFelx light, a JSON file), text size,
  window or fullscreen, apps full screen, usage widget, 24-hour clock;
  saved to `settings.json`.
- Built-in apps: Settings, Files, Notes, Calculator, About.
- Tests (39, no screen needed) on Windows and Linux; screenshots tool;
  Nuitka single-file Linux build (`tools/build-elf.sh`).
- ODE v2.0.0 in `vendor/`, unchanged.
