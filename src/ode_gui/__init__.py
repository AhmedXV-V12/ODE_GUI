"""ODE_GUI: a light, Android-style graphical shell built on ODE 2.0."""
import os
import sys

__version__ = "0.1.0"
ODE_TAG = "v2.0.0"          # the ODE release vendor/ODE.py was taken from

# ODE.py lives in vendor/ (copied from the ODE repository, never edited
# here). A Nuitka build carries it as a normal module instead.
try:
    import ODE  # noqa: F401
except ImportError:
    _vendor = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "vendor")
    sys.path.insert(0, os.path.abspath(_vendor))
    import ODE  # noqa: F401,E402


def main(argv=None):
    from .shell import main as _main
    return _main(argv)
