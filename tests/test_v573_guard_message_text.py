"""v5.7.3: text that is only stored (commit messages, files written from a quoted heredoc) is not read as paths."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hooks"))

import guard  # noqa: E402

PROSE = "we find the split a / b and ~ in text"

ALLOWED = [
    f"git commit -m '{PROSE}'",
    f'git add x.py && git commit -q -m "{PROSE}"',
    f"git tag -a v1 -m '{PROSE}'",
    f'gh pr create --title "t" --body "{PROSE}"',
    f"cat > notes.md <<'EOF'\n{PROSE}\nEOF",
    f"cat >> notes.md <<'EOF'\n{PROSE}\nEOF\ngit status",
    f"git commit -F - <<'EOF'\n{PROSE}\nEOF",
    f"git commit -m \"$(cat <<'EOF'\n{PROSE}\nEOF\n)\"",
]

BLOCKED = [
    "grep -r x /",
    'find "/" -name x',
    "bash -c 'grep -r x /'",
    "echo / | xargs grep -r x",
    "bash <<'EOF'\ngrep -r x /\nEOF",
    "cat <<'EOF' | bash\ngrep -r x /\nEOF",
    "cat > notes.md <<'EOF' && grep -r x /\ntext\nEOF",
    "cat > notes.md <<'EOF'\ntext\nEOF\ngrep -r x /",
    "cat > notes.md <<EOF\n$(grep -r x /)\nEOF",
    'git commit -m "$(grep -r x /)"',
    "git commit -m 'ok'; grep -r x ~",
    'bash -c "$(cat <<\'EOF\'\ngrep -r x /\nEOF\n)"',
    "cat > ~/.kanban/.qa_secret <<'EOF'\nx\nEOF",
]


@pytest.mark.parametrize("cmd", ALLOWED)
def test_stored_text_is_allowed(cmd):
    assert guard.check_command(cmd, str(ROOT)) is None


@pytest.mark.parametrize("cmd", BLOCKED)
def test_real_access_stays_blocked(cmd):
    assert guard.check_command(cmd, str(ROOT)) is not None
