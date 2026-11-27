"""Start ODE_GUI from the source tree:  python run.py  (see --help)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from ode_gui import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
