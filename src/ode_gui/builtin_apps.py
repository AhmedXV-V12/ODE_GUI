"""The shell's own apps, by the id in AppEntry.builtin. Each factory takes
the shell and returns the window content, or (content, cleanup) when
something must run when the window closes.

Only Settings: every other app on the desktop is an app installed in the
system."""


def _settings(shell):
    from .settings import settings_app
    return settings_app(shell)


BUILTINS = {
    "settings": _settings,
}
