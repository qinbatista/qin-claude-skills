"""Start the daily Codex alignment owned by this pack's source checkout.

Silent when the pack was installed without a source checkout, for example from a marketplace.
"""
import json
import os
import sys
from pathlib import Path

home = Path(os.environ.get("CLAUDE_CONFIG_DIR", "").strip() or Path.home() / ".claude").expanduser()
try:
    source = json.loads((home / "qin-skill-packs" / "qin-claude-skills.json").read_text(encoding="utf-8"))["source"]
except (OSError, ValueError, KeyError):
    sys.exit(0)
tool = Path(source) / "tools" / "codex_align.py"
if tool.is_file():
    os.execv(sys.executable, [sys.executable, "-B", str(tool), "session"])
