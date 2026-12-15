"""Install or update this pack from this checkout (backs up the previous install)."""
import argparse
import sys
from packlib import install, run

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--force", action="store_true", help="install even when duplicate installations are detected")
parser.add_argument("--adopt", action="store_true", help="replace an existing target directory not created by this tool (it is backed up first)")
arguments = parser.parse_args()
sys.exit(run(install, force=arguments.force, adopt=arguments.adopt))
