<p align="center"><img src="src/ode_gui/assets/logo.png" alt="IFelx" width="120"></p>

# ODE_GUI

ODE_GUI is a light graphical shell in the style of a phone or tablet: a
desktop with every installed app, a pull-down panel, apps in windows and a
recents overview. It is built on [ODE](https://github.com/AhmedXV-V12/ODE)
2.0 (one Python file on top of pygame) and uses the IFelx look.

It runs on Windows (to review and test it) and on Linux, where it is the
whole screen of a light system (`ode-gui session`).

![Home screen](docs/screenshots/home-dark.png)

## What is in 0.3

| Part | What it does |
| --- | --- |
| Desktop | IFelxOS wallpaper, clock and date, and every app installed in the system (`.desktop` files and xv4 packages) as icons, folders first. Apps installed or removed later appear or go by themselves. A dock of pinned apps. Optional CPU / RAM / battery widget (off by default) |
| Uninstall | Right-click an app, Uninstall, and it is removed from the system, files and all, after a question. Only apps whose installation is recorded (xv4 packages, apps of the system image) are offered |
| Top panel | Pull down from the top (or click the status bar, F4). Quick settings (Settings, dark theme, usage widget), notifications with "Clear all"; pull down again for the full list. The power button opens the power sheet |
| Power sheet | Power off, Restart, Sleep and Log out as big round buttons. Power off, Restart and Log out ask first |
| Apps | Installed apps run as their own program, as the person's account, and are listed in recents. On the system's screen their windows sit between the status bar and the bottom bar. The shell's own Settings opens as a window over the desktop (minimise, maximise, close; full screen on small screens) |
| Recents | Swipe up from the bottom bar (or F3): the open apps as cards. Click one to go back, drag one up to close it, or "Clear all" |
| Settings | Wi-Fi (through iwd: scan, join with a password, leave), wallpaper (the IFelxOS wallpapers or any picture), theme (dark, light or your own JSON file), text size, apps full screen, usage widget, 24-hour clock, About. Saved to a JSON file |

The desktop shows only apps that exist in the system, plus Settings. The
pictures below were taken with the apps of a test system tree
(Chromium and Settings).

| | |
| --- | --- |
| ![Right-click an app](docs/screenshots/desktop-menu.png) | ![Uninstall asks first](docs/screenshots/uninstall-question.png) |
| ![A folder on the desktop](docs/screenshots/home-folder.png) | ![Top panel](docs/screenshots/panel.png) |
| ![Power sheet](docs/screenshots/power-sheet.png) | ![Asks before powering off](docs/screenshots/power-confirm.png) |
| ![Settings](docs/screenshots/settings.png) | ![Recents](docs/screenshots/recents.png) |
| ![Another IFelxOS wallpaper](docs/screenshots/home-glow.png) | ![Light theme with the usage widget](docs/screenshots/home-light-usage.png) |

On a phone-sized screen:

| | | |
| --- | --- | --- |
| ![Phone home](docs/screenshots/phone-home.png) | ![Folder](docs/screenshots/folder.png) | ![Phone settings](docs/screenshots/phone-settings.png) |

## Run it

```sh
pip install pygame
git clone https://github.com/AhmedXV-V12/ODE_GUI.git
cd ODE_GUI
python run.py                      # Linux: the whole screen; Windows: a 1280x800 window
python run.py --window 540x960     # a phone-sized window (for review and tests)
python run.py --fullscreen         # the whole screen
```

The shell is the system's screen, so it has no window mode of its own
in Settings; `--window` is only there to review and test it.

### As the system's screen

```sh
ode-gui.bin session        # run by the system as root (e.g. from a systemd service)
```

starts the X server on its own console (`ODE_GUI_VT`, default 2) with a
new access cookie, runs the shell full screen on it, and stops the server
when the shell ends. There is no window manager: the shell puts the
windows of the programs it starts between its status bar and bottom bar,
brings them to the front and asks them to close. Programs run as the
first ordinary account (`ODE_GUI_USER` to choose another), never as root;
what they print goes to `/run/user/<uid>/app-<name>.log`.

`python -m ode_gui` works too when `src/` is on `PYTHONPATH`.

### Keys

| Key | Does |
| --- | --- |
| F2 or Super | desktop |
| F3 | recents |
| F4 | top panel |
| F5 | settings |
| Escape | back (closes the panel, a folder, or the app in front) |
| Ctrl+Escape | desktop |

The bottom bar has Back, Home and Recents buttons as well.

## Where apps come from

Only apps that are really installed, merged in this order (a later entry
with the same `id` wins):

1. Settings, the shell's own app;
2. `<config>/apps.json`, then `<config>/apps/*.json`, one file per app,
   for programs that have no `.desktop` file;
3. the system's installed apps:
   - freedesktop `.desktop` files (`/usr/share/applications`,
     `/usr/local/share/applications`, flatpak, `~/.local/share/applications`,
     `$XDG_DATA_DIRS`). Entries with `NoDisplay`, `Hidden`, a missing
     `TryExec` or `OnlyShowIn` another desktop are left out;
   - xv4 packages: xv4 3.x writes `/dex/db/<package>/manifest.json`
     (`name`, `install_path`, `exec_path`), xv4 2.x writes
     `/var/lib/xv4/packages/<package>/manifest`. Every package is listed:
     with its own `.desktop` file when it carries one, else its program,
     with its icon or a tile with its first letter. A program that is
     not an AppImage and uses no display library is a command-line tool:
     it opens in the Terminal (`ifelx-terminal`, else
     `x-terminal-emulator` or `xterm`), which stays open after it ends,
     and its tile carries a `>_` mark. A package that replaces a system
     file (`"system_file"`, the shell's own package) is not listed.

   This reader is one function and can be swapped:
   `AppRegistry.system_reader = my_reader`.

Icons are PNG files from IFelxUi's icon set (`/dex/IFelxUi/icons`), the
icon themes or `/usr/share/pixmaps`; an app with no icon gets its first
letter on a coloured tile. On Windows (review only) no system apps are
read.

An app file:

```json
{"id": "terminal", "name": "Terminal", "command": ["xterm"],
 "icon": "/usr/share/pixmaps/xterm.png", "platform": "linux"}
```

`icon` is a path to a PNG or an ODE icon name. `command` is a list, or a
string split like a shell would. `platform` is `linux`, `windows` or
`any`.

## Uninstalling

An app can be removed from the desktop when the shell knows what
installed it:

- **xv4 3.x** (`/dex/db/<name>/manifest.json`): the same steps as
  `xv4 remove` - the link in `symlink_path`, the folder in
  `install_path`, then the record;
- **xv4 2.x** (`/var/lib/xv4/packages/<name>/manifest`): the files it
  lists in `INSTALL_DIR`, then the record;
- **apps of the system image** (the image has no package manager): a
  record `/dex/db/<name>/manifest.json` with `"kind": "system"` and the
  `files` that belong to the app (folders are removed whole), e.g.
  a browser that came with the image.

Every path is checked before anything is deleted: absolute, plain, never
a system folder itself (`/`, `/usr/lib`, `/etc`, `/dex/apps`, ...).
Symbolic links are removed, never followed. The app also leaves the dock
and the folders.

## Wallpapers

`src/ode_gui/backgrounds/` holds the IFelxOS wallpapers, the same files
IFelxUi ships; `background.png` is the default, as in IFelxOS2.5. Any
wallpapers in `/dex/IFelxUi/backgrounds` are offered as well, and
Settings can use any PNG or JPEG. The text on the home screen is white
or black depending on how dark the wallpaper is.

## Notifications from other programs

Drop a JSON file in `<config>/notifications/`, or use the command line:

```sh
python run.py notify "Download done" "file.iso" --app Downloader
```

## Settings and files

The config folder is `$ODE_GUI_HOME`, else `%APPDATA%\ode_gui` on Windows,
else `$XDG_CONFIG_HOME/ode_gui` (`~/.config/ode_gui`). It holds
`settings.json`, the app lists above and `notifications/`.

The power sheet runs `systemctl poweroff`, `systemctl reboot` and
`systemctl suspend` on Linux; Log out ends the shell, which ends the
session. Each can be changed in `settings.json`:

```json
"power": {"poweroff": ["systemctl", "poweroff"], "reboot": ["systemctl", "reboot"],
          "suspend": ["systemctl", "suspend"], "logout": null}
```

On Windows the shell never touches the computer: Power off and Log out
close the shell, Restart restarts the shell, Sleep does nothing.

## Tests

```sh
pip install pytest
python -m pytest tests -q
```

The tests (88) run without a screen (`SDL_VIDEODRIVER=dummy`) and drive
the shell with scripted mouse and key events through ODE's `app.frame`;
uninstalling is tested in a throw-away system tree, and program windows
with a stand-in for X. They pass on Windows and on Linux.

`python tools/screenshots.py --system-root /path/to/rootfs` renders
`docs/screenshots` the same way, with a throw-away config folder and the
apps installed in that system tree.

## Linux build (one file)

```sh
pip install -r requirements-build.txt     # pygame, nuitka, zstandard
sudo apt install gcc patchelf
bash tools/build-elf.sh                   # -> build/ode-gui.bin
SDL_VIDEODRIVER=dummy build/ode-gui.bin --frames 60 --window 1280x800
```

The binary carries Python, pygame, ODE with its fonts and themes, and
ODE_GUI. It needs only the C library and a graphical session (or, for
`session`, an X server: `Xorg` with the modesetting driver and libinput).

## ODE

`vendor/` holds `ODE.py` and its `fonts/`, `mouse/` and `themes/` exactly
as released in ODE **v2.0.0** (see `vendor/README.md`). ODE_GUI does not
change them; changes to ODE are made in the ODE repository.

## License

AGPL-3.0, see [LICENSE](LICENSE). The bundled fonts keep their own
licenses (`vendor/fonts/LICENSE-*.txt`).
