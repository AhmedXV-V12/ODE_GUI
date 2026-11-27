<p align="center"><img src="src/ode_gui/assets/logo.png" alt="IFelx" width="120"></p>

# ODE_GUI

ODE_GUI is a light graphical shell in the style of a phone or tablet: a
home screen, an app drawer, a pull-down panel, apps in windows and a
recents overview. It is built on [ODE](https://github.com/AhmedXV-V12/ODE)
2.0 (one Python file on top of pygame) and uses the IFelx look.

It runs on Windows (to review and test it) and on Linux (as the shell of
a light system image).

![Home screen](docs/screenshots/home-dark.png)

## What is in 0.1

| Part | What it does |
| --- | --- |
| Home screen | IFelxOS wallpaper, clock and date, folders, a dock of pinned apps. Optional CPU / RAM / battery widget (off by default) |
| App drawer | Swipe up (or wheel, Up key, F2, Super key, or just start typing). The apps installed in the system (`.desktop` files and xv4 packages) in a scrolling grid, with search. Apps installed later show up the next time it opens |
| Top panel | Pull down from the top (or click the status bar, F4). Quick settings (Settings, dark theme, usage widget), notifications with "Clear all"; pull down again for the full list. The power button opens the power sheet |
| Power sheet | Power off, Restart, Sleep and Log out as big round buttons. Power off, Restart and Log out ask first |
| Apps | Installed apps run as their own program and are listed in recents. The shell's own Settings opens as a window over the home screen (minimise, maximise, close; full screen on small screens) |
| Recents | Swipe up from the bottom bar (or F3): the open apps as cards. Click one to go back, drag one up to close it, or "Clear all" |
| Settings | Wallpaper (the IFelxOS wallpapers or any picture), theme (dark, light or your own JSON file), text size, apps full screen, usage widget, 24-hour clock, About. Saved to a JSON file |

The drawer shows only apps that exist in the system, plus Settings. The
pictures below were taken with the apps of an IFelxOS2.5 root filesystem
(which has Chromium installed).

| | |
| --- | --- |
| ![App drawer](docs/screenshots/drawer.png) | ![Top panel](docs/screenshots/panel.png) |
| ![Power sheet](docs/screenshots/power-sheet.png) | ![Asks before powering off](docs/screenshots/power-confirm.png) |
| ![Settings](docs/screenshots/settings.png) | ![Recents](docs/screenshots/recents.png) |
| ![Another IFelxOS wallpaper](docs/screenshots/home-glow.png) | ![Light theme with the usage widget](docs/screenshots/home-light-usage.png) |

On a phone-sized screen:

| | | |
| --- | --- | --- |
| ![Phone home](docs/screenshots/phone-home.png) | ![Phone drawer](docs/screenshots/phone-drawer.png) | ![Phone settings](docs/screenshots/phone-settings.png) |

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

`python -m ode_gui` works too when `src/` is on `PYTHONPATH`.

### Keys

| Key | Does |
| --- | --- |
| F2 or Super | app drawer |
| F3 | recents |
| F4 | top panel |
| F5 | settings |
| Escape | back (closes the drawer, panel, folder, or the app in front) |
| Ctrl+Escape | home |
| typing on the home screen | opens the drawer with that search |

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
     `/var/lib/xv4/packages/<package>/manifest`. A package is listed when
     it carries a `.desktop` file, or when its program is an AppImage or
     uses a display library; command-line tools stay out. This is the
     same rule IFelxUi (IFelxOS2.5) uses.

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
`settings.json`, the app lists above, `notifications/` and `notes.txt`.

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

The tests run without a screen (`SDL_VIDEODRIVER=dummy`) and drive the
shell with scripted mouse and key events through ODE's `app.frame`. They
pass on Windows and on Linux.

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
ODE_GUI. It needs only the C library and a graphical session.

## ODE

`vendor/` holds `ODE.py` and its `fonts/`, `mouse/` and `themes/` exactly
as released in ODE **v2.0.0** (see `vendor/README.md`). ODE_GUI does not
change them; changes to ODE are made in the ODE repository.

## License

AGPL-3.0, see [LICENSE](LICENSE). The bundled fonts keep their own
licenses (`vendor/fonts/LICENSE-*.txt`).
