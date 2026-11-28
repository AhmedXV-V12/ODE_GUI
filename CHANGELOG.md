# Changelog

## 0.3.0 - 2026-11-28

Changed
- Every xv4 package is now an app on the desktop, not only the ones with
  a `.desktop` file or a graphical program. A package without an icon
  gets a tile with its first letter.
- A command-line program (not an AppImage, no display library) opens in
  the Terminal (`ifelx-terminal`, else `x-terminal-emulator` or `xterm`),
  which stays open after it ends so its output can be read; its tile
  carries a `>_` mark. `.desktop` files with `Terminal=true` do the same.
  Without any terminal it says which package to install.
- A package that replaces a system file (the shell's own `ode-gui.bin`
  package, `"system_file"` in its xv4 record) is not shown and cannot be
  removed from the desktop; it is updated with `xv4.sh upgrade`.
- Tests: 88.

## 0.2.0 - 2026-11-27

The shell becomes the whole screen of a light Linux system.

Changed
- No app drawer: every installed app is on the desktop (the home screen),
  in a grid under the clock, folders first; apps inside a folder are not
  shown twice. The list is read again when the app folders change
  (`.desktop` folders, `/dex/db`, `/var/lib/xv4/packages`, the JSON
  lists), so new apps appear and removed ones go without a restart.
- F2 / Super now show the desktop.

Added
- Uninstall from the desktop, the dock or a folder (right-click, then a
  question). It really removes the app from the system: xv4 3.x packages
  the way `xv4 remove` does (link, install folder, record), xv4 2.x
  packages (their files and record), and apps that came with the system
  image through a record `/dex/db/<name>/manifest.json` with
  `"kind": "system"` and the list of its files. Paths are checked first:
  system folders (`/usr/lib`, `/etc`, ...) are never removed, links are
  never followed. Apps without a record are not offered for removal.
- `ode-gui session`: the shell as the system's screen. Starts the X
  server on its own console with a fresh access cookie, runs the shell
  full screen, and stops the server when the shell ends.
- Programs' windows without a window manager (X11): a program's window is
  put between the status bar and the navigation bar, brought to the front
  when it opens or is chosen in recents; Home, Back, recents, the panel
  and Settings bring the shell back, and closing a card asks the window to
  close (then stops the program after 4 s).
- A shell running as root starts apps as the person's account (the first
  ordinary account, or `ODE_GUI_USER`), never as root, with its own
  runtime folder, a copy of the X cookie and a log of what it prints.
- Wi-Fi in Settings through iwd (`iwctl`): state and address, Scan, the
  networks around; click one to join (asks the password) or to leave.
  Every command is an argument list, never a shell line.
- Tests: 86 (desktop, uninstall and its safety checks, Wi-Fi parsing,
  the X cookie, program windows with a stand-in X, the account).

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
  text size, apps full screen, usage widget,
  24-hour clock, About; saved to `settings.json`.
- Tests (53, no screen needed) on Windows and Linux; screenshots tool;
  Nuitka single-file Linux build (`tools/build-elf.sh`).
- ODE v2.0.0 in `vendor/`, unchanged.
