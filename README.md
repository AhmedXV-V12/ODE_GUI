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
| Home screen | Clock and date, folders, a dock of pinned apps. Optional CPU / RAM / battery widget (off by default) |
| App drawer | Swipe up (or wheel, Up key, F2, Super key, or just start typing). Every installed app in a scrolling grid, with search. Apps installed later show up the next time it opens |
| Top panel | Pull down from the top (or click the status bar, F4). Quick settings, notifications with "Clear all"; pull down again for the full list. Power off and Restart, each with a confirm dialog |
| Apps | Built-in apps open as windows over the home screen: minimise, maximise, close. On small screens they open full screen. Other apps run as their own program |
| Recents | Swipe up from the bottom bar (or F3): the open apps as cards. Click one to go back, drag one up to close it, or "Clear all" |
| Settings | Theme (dark, light or your own JSON file), text size, window or fullscreen, apps full screen, usage widget, 24-hour clock. Saved to a JSON file |
| Built-in apps | Settings, Files, Notes, Calculator, About |

| | |
| --- | --- |
| ![App drawer](docs/screenshots/drawer.png) | ![Top panel](docs/screenshots/panel.png) |
| ![Apps in windows](docs/screenshots/windows.png) | ![Recents](docs/screenshots/recents.png) |
| ![Settings](docs/screenshots/settings.png) | ![Light theme with the usage widget](docs/screenshots/home-light-usage.png) |

On a phone-sized screen:

| | | |
| --- | --- | --- |
| ![Phone home](docs/screenshots/phone-home.png) | ![Phone drawer](docs/screenshots/phone-drawer.png) | ![Phone app](docs/screenshots/phone-app.png) |

## Run it

```sh
pip install pygame
git clone https://github.com/AhmedXV-V12/ODE_GUI.git
cd ODE_GUI
python run.py                      # the window size from the settings (1280x800)
python run.py --window 540x960     # a phone-sized window
python run.py --fullscreen         # the whole screen
```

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

The drawer merges, in this order (a later entry with the same `id` wins):

1. the built-in apps;
2. `src/ode_gui/data/apps.json`, then `<config>/apps.json`;
3. `<config>/apps/*.json`, one file per app: a program installed later
   only has to drop a file here;
4. the system's installed apps. On Linux these are the freedesktop
   `.desktop` files (`/usr/share/applications`, `~/.local/share/applications`,
   `$XDG_DATA_DIRS`). This reader is one function and can be swapped:
   `AppRegistry.system_reader = my_reader`.

An app file:

```json
{"id": "terminal", "name": "Terminal", "command": ["xterm"],
 "icon": "menu", "color": [21, 90, 182], "platform": "linux"}
```

`icon` is an ODE icon name (`folder`, `file`, `settings`, `search`,
`home`, `info`, `menu`, ...) or a path to a PNG. `command` is a list, or a
string split like a shell would. `platform` is `linux`, `windows` or
`any`.

## Notifications from other programs

Drop a JSON file in `<config>/notifications/`, or use the command line:

```sh
python run.py notify "Download done" "file.iso" --app Downloader
```

## Settings and files

The config folder is `$ODE_GUI_HOME`, else `%APPDATA%\ode_gui` on Windows,
else `$XDG_CONFIG_HOME/ode_gui` (`~/.config/ode_gui`). It holds
`settings.json`, the app lists above, `notifications/` and `notes.txt`.

The power commands default to `systemctl poweroff` / `systemctl reboot`
on Linux and can be changed in `settings.json`:

```json
"power": {"poweroff": ["systemctl", "poweroff"], "reboot": ["systemctl", "reboot"]}
```

On Windows the shell never turns the computer off: Power off closes the
shell and Restart restarts the shell.

## Tests

```sh
pip install pytest
python -m pytest tests -q
```

The tests run without a screen (`SDL_VIDEODRIVER=dummy`) and drive the
shell with scripted mouse and key events through ODE's `app.frame`. They
pass on Windows and on Linux.

`python tools/screenshots.py` renders `docs/screenshots` the same way,
with a throw-away config folder.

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
