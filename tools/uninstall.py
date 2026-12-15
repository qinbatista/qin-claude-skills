"""Uninstall this pack. The removed copy is kept as a backup unless --purge-backups is given."""
import argparse
import sys
from packlib import run, uninstall

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--purge-backups", action="store_true", help="also delete every backup of this pack")
arguments = parser.parse_args()
sys.exit(run(uninstall, purge_backups=arguments.purge_backups))
