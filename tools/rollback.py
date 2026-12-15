"""Restore the most recent backup of this pack."""
import sys
from packlib import rollback, run

sys.exit(run(rollback))
