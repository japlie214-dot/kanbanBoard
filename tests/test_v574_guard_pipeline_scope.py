"""v5.7.4: a recursive flag in one command does not turn a slash in another into a drive-root search."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hooks"))

import guard  # noqa: E402

ALLOWED = [
    "sed -i 's/a / b/' x.py && grep -r foo src",
    "grep -r foo src; echo a / b",
    "rm -rf build && sed -n '/^def /p' x.py",
    "node -e \"const s = a / 2; // find -r\"",
    "python - <<'EOF'\n# find the -r flag\nx = a / b\nEOF\ngrep -r x src",
    "Get-Item a -ErrorAction Stop; echo ' / '",
    "Get-ChildItem build -Force; echo ' / '",
    "SP=build; grep -r foo \"$SP\" && echo ' / '",
]

BLOCKED = [
    "d=/; grep -r x $d",
    "cd /; grep -r x .",
    "for d in /; do grep -r x $d; done",
    "{ echo /; } | xargs grep -r x",
    "echo /\n| xargs grep -r x",
    "python -c \"import os; list(os.walk('/'))\"",
    "python - <<'EOF'\nimport os\nlist(os.walk('/'))\nEOF",
    "python - <<'EOF'\nimport subprocess\nsubprocess.run('grep -r x /', shell=True)\nEOF",
    "bash <<'EOF'\ncd /\ngrep -r x .\nEOF",
    "grep -r foo src && grep -r x /",
    "Get-ChildItem / -Recurse -ErrorAction SilentlyContinue",
    "grep -rniIwh x /",
    "for d in /; do grep -r x \\\"$d\\\"; done",
]


@pytest.mark.parametrize("cmd", ALLOWED)
def test_other_commands_slash_is_allowed(cmd):
    assert guard.check_command(cmd, str(ROOT)) is None


@pytest.mark.parametrize("cmd", BLOCKED)
def test_root_walk_stays_blocked(cmd):
    assert guard.check_command(cmd, str(ROOT)) is not None
