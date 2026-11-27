# Changelog

## 0.1.0 - 2026-11-27

First version.

Added
- Home screen: an IFelxOS wallpaper (the six IFelxUi ones, any picture
  from Settings), clock and date, folders (open, add/remove apps, new,
  rename, delete), a dock of pinned apps, an optional CPU / RAM / battery
  widget (off by default), status bar and Back / Home / Recents bar.
- App drawer: swipe up, mouse wheel, Up key, F2, Super key, or typing on
  the home screen. Scrolling grid of every app, search, pin to dock and
  add to folder from the right-click menu. The list is read again each
  time it opens.
- Only real apps: `.desktop` files and xv4 packages (3.x `/dex/db`,
  2.x `/var/lib/xv4`), plus a JSON list / folder for other programs;
  Settings is the shell's only own app. The system reader can be swapped.
- Top panel: pull down from the status bar for quick settings
  (Settings, dark theme, usage widget) and the latest notifications,
  again for all of them; "Clear all", dismiss one.
- Power sheet: Power off, Restart, Sleep and Log out; Power off, Restart
  and Log out ask first.
- Notifications from other programs through a folder, and
  `run.py notify`.
- Apps run as their own process; Settings opens as a window (minimise,
  maximise, close, full screen on small screens).
- Recents: cards of the open apps; switch, drag up to close, Clear all.
- Settings: wallpaper, theme (IFelx dark, IFelx light, a JSON file),
  text size, window or fullscreen, apps full screen, usage widget,
  24-hour clock, About; saved to `settings.json`.
- Tests (52, no screen needed) on Windows and Linux; screenshots tool;
  Nuitka single-file Linux build (`tools/build-elf.sh`).
- ODE v2.0.0 in `vendor/`, unchanged.
