"""Show the installed version, source version, drift and conflicts of this pack."""
import sys
from packlib import run, status

sys.exit(run(status))
