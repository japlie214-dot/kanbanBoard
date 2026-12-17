import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_guard_hook_does_not_block_on_timeout():
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    for group in hooks["PreToolUse"]:
        for hook in group["hooks"]:
            assert "onFailure" not in hook


def test_guard_crash_still_denies():
    # A JSON list is valid JSON but not a payload, so the guard raises.
    proc = subprocess.run(
        [sys.executable, "-S", str(ROOT / "hooks" / "guard.py"), "--client", "claude"],
        input="[1]", capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 2
    assert "guard crashed" in proc.stderr
