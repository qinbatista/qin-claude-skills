"""Update the installed pack to this checkout's version. Optionally fast-forward the checkout first."""
import argparse
import subprocess
import sys
from packlib import REPO, install, run, status

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--pull", action="store_true", help="git pull --ff-only in this checkout before updating")
arguments = parser.parse_args()
if arguments.pull:
    pulled = subprocess.run(["git", "-C", str(REPO), "pull", "--ff-only"])
    if pulled.returncode:
        sys.exit(pulled.returncode)
if not status()["installed"]:
    print('{"status": "refused", "reason": "not installed yet; run tools/install.py"}')
    sys.exit(1)
sys.exit(run(install))
