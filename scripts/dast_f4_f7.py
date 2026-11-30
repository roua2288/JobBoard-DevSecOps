"""HTTP security regression checks for JobBoard."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

result = subprocess.run(
    [sys.executable, str(ROOT / "scripts/before_after.py"), "--after"],
    cwd=ROOT
)

sys.exit(result.returncode)
