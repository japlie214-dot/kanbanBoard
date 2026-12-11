"""kb_qa_otp.py – Prompt-Injected `qa_passkey` + Auto-Rotating Single-Use OTP for `kb-qa` (v2.7).

Works identically across Antigravity (agy) and Claude Code Desktop:
  - Generates a 144-bit random `qa_passkey` stored in `~/.kanban/.qa_passkey` (restricted permissions).
  - Injects `QA_PASSKEY: <key>` into installed `kb-qa.md` agent files (`~/.claude/agents/kb-qa.md`
    and `~/.gemini/config/agents/kb-qa.md`). `hooks/guard.py` blocks all agents from reading
    `kb-qa.md` or `.qa_passkey`, so ONLY the host-spawned `kb-qa` subagent has the key in its system prompt.
  - Verifies `qa_passkey` in constant time (`hmac.compare_digest`) on every `kanban_qa` call.
  - Auto-rotates `.qa_passkey` and re-injects the new key into installed `kb-qa.md` files immediately
    after every successful `approve` or `reject`, making each OTP single-use.
"""
from __future__ import annotations

import hmac
import os
import re
import secrets
import stat
import string
import subprocess
import sys
from pathlib import Path

PASSKEY_LINE_RE = re.compile(r"^(QA_PASSKEY:\s*)([^\s]+)\s*$", re.M)
PASSKEY_ALPHABET = string.ascii_letters + string.digits
PASSKEY_LENGTH = 8


def passkey_file() -> Path:
    env = os.environ.get("KANBAN_QA_PASSKEY_FILE", "").strip()
    if env:
        return Path(env)
    return Path.home() / ".kanban" / ".qa_passkey"


def default_agent_targets() -> list[Path]:
    env = os.environ.get("KANBAN_QA_AGENT_TARGETS", "").strip()
    if env:
        return [Path(p.strip()) for p in env.split(os.pathsep) if p.strip()]
    return [
        claude_user_agent(),
        Path.home() / ".gemini" / "config" / "agents" / "kb-qa.md",
    ]


# The plugin ships the agent as a template, not under agents/: Claude Code snapshots plugin
# agents when a session loads (before SessionStart hooks) and never re-reads them, so a
# rotated passkey would go stale. User-level agents are re-read on every spawn.
AGENT_TEMPLATE = Path(__file__).resolve().parent / "templates" / "kb-qa.md"


def claude_user_agent() -> Path:
    return Path.home() / ".claude" / "agents" / "kb-qa.md"


# v5.6 T009: the arbiter is a second QA role with its own key, so the server can tell
# "kb-qa approves/rejects" from "kb-qa-arbiter decides a stalled ticket" by the key alone.
ARBITER_TEMPLATE = Path(__file__).resolve().parent / "templates" / "kb-qa-arbiter.md"


def arbiter_passkey_file() -> Path:
    env = os.environ.get("KANBAN_QA_ARBITER_PASSKEY_FILE", "").strip()
    if env:
        return Path(env)
    return passkey_file().with_name(".qa_passkey_arbiter")


def claude_user_arbiter() -> Path:
    env = os.environ.get("KANBAN_QA_ARBITER_AGENT", "").strip()
    return Path(env) if env else Path.home() / ".claude" / "agents" / "kb-qa-arbiter.md"


def render_user_agent(key: str, template: Path | None = None, target: Path | None = None) -> bool:
    """Write the user-level `kb-qa` agent from the plugin template with the current passkey."""
    template = template or AGENT_TEMPLATE
    if not template.is_file():
        return False
    target = target or claude_user_agent()
    target.parent.mkdir(parents=True, exist_ok=True)
    _write_agent(target, _with_passkey(template.read_text(encoding="utf-8"), key))
    return True


def is_wellformed_passkey(key: str | None) -> bool:
    return bool(key) and len(key) == PASSKEY_LENGTH and all(c in PASSKEY_ALPHABET for c in key)


def generate_passkey() -> str:
    return "".join(secrets.choice(PASSKEY_ALPHABET) for _ in range(PASSKEY_LENGTH))


def _restrict_file_permissions(path: Path):
    try:
        if sys.platform == "win32":
            user = os.environ.get("USERNAME", "")
            if user:
                subprocess.run(
                    ["icacls", str(path), "/inheritance:r", "/grant:r", f"{user}:(R,W)"],
                    capture_output=True,
                    timeout=10,
                )
        else:
            os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    except Exception:
        pass


def load_passkey(path: Path | None = None) -> str | None:
    p = path or passkey_file()
    if not p.is_file():
        return None
    val = p.read_text(encoding="utf-8").strip()
    return val or None


def write_passkey(key: str, path: Path | None = None) -> Path:
    p = path or passkey_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(key + "\n", encoding="utf-8", newline="\n")
    tmp.replace(p)
    _restrict_file_permissions(p)
    return p


def inject_passkey_into_agent_file(agent_md: Path, key: str) -> bool:
    """Replace `QA_PASSKEY: <old>` in an installed `kb-qa.md` file atomically."""
    if not agent_md.is_file():
        return False
    _write_agent(agent_md, _with_passkey(agent_md.read_text(encoding="utf-8"), key))
    return True


def _with_passkey(text: str, key: str) -> str:
    if PASSKEY_LINE_RE.search(text):
        return PASSKEY_LINE_RE.sub(rf"\g<1>{key}", text, count=1)
    if "__QA_PASSKEY__" in text:
        return text.replace("__QA_PASSKEY__", key)
    return text.rstrip() + f"\n\n## QA Capability OTP (Confidential — Never Echo)\nQA_PASSKEY: {key}\n"


def _write_agent(agent_md: Path, text: str):
    tmp = agent_md.with_suffix(".md.tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    tmp.replace(agent_md)
    _restrict_file_permissions(agent_md)


def ensure_and_inject_passkey(agent_targets: list[Path] | None = None, force_rotate: bool = False) -> tuple[str, list[str]]:
    """Ensure a passkey exists (or rotate if requested) and inject it into all installed kb-qa.md files."""
    key = None if force_rotate else load_passkey()
    if not key:
        key = generate_passkey()
        write_passkey(key)

    updated: list[str] = []
    for target in (agent_targets if agent_targets is not None else default_agent_targets()):
        if inject_passkey_into_agent_file(target, key):
            updated.append(str(target))
    return key, updated


def rotate_passkey(agent_targets: list[Path] | None = None) -> tuple[str, list[str]]:
    """Rotate `.qa_passkey` and update all installed `kb-qa.md` files (single-use OTP)."""
    return ensure_and_inject_passkey(agent_targets=agent_targets, force_rotate=True)


def verify_passkey(provided: str | None) -> tuple[bool, str]:
    """Constant-time verification of `qa_passkey`."""
    expected = load_passkey()
    if expected and not is_wellformed_passkey(expected):
        return False, (
            "FORBIDDEN: ~/.kanban/.qa_passkey is malformed (not written by kb_qa_otp). "
            "A human must run `python scripts/install_qa_lock.py --rotate-key`."
        )
    if not expected:
        return False, (
            "FORBIDDEN: QA passkey is not initialized. Run `python scripts/install_qa_lock.py` "
            "to generate ~/.kanban/.qa_passkey and inject it into kb-qa.md."
        )
    cand = str(provided or "").strip()
    if not cand:
        return False, "FORBIDDEN: missing 'qa_passkey'. Only the kb-qa subagent holds the QA capability OTP."
    if not hmac.compare_digest(cand, expected):
        return False, "FORBIDDEN: invalid or already-rotated 'qa_passkey'. Spawn a fresh kb-qa subagent."
    return True, ""


def ensure_arbiter_passkey(force_rotate: bool = False) -> str:
    """The arbiter's own key (never the same file as kb-qa's)."""
    p = arbiter_passkey_file()
    key = None if force_rotate else load_passkey(p)
    if not key or not is_wellformed_passkey(key):
        key = generate_passkey()
        while key == load_passkey():
            key = generate_passkey()
        write_passkey(key, p)
    return key


def passkey_role(provided: str | None) -> tuple[str | None, str]:
    """Which QA role a qa_passkey belongs to: 'qa' (kb-qa), 'arbiter' (kb-qa-arbiter) or None with the reason."""
    ok, err = verify_passkey(provided)
    if ok:
        return "qa", ""
    cand = str(provided or "").strip()
    arb = load_passkey(arbiter_passkey_file())
    if cand and arb and is_wellformed_passkey(arb) and hmac.compare_digest(cand, arb):
        return "arbiter", ""
    return None, err


def contains_passkey_leak(text: str | None, passkey: str | None = None) -> bool:
    """Return True if the secret passkey appears inside a note or evidence file."""
    key = passkey or load_passkey()
    if not key or not text:
        return False
    return key in text


def main(argv: list[str] | None = None) -> int:
    """`python kb_qa_otp.py --sync`: (re)write ~/.claude/agents/kb-qa.md from the plugin template
    with the current passkey, and inject the key into the other installed kb-qa.md files.

    Run by the plugin's SessionStart hook, so a marketplace install sets up `kb-qa` by itself and
    plugin updates carry template changes to the agent. Never prints the key.
    """
    argv = sys.argv[1:] if argv is None else argv
    if argv != ["--sync"]:
        sys.stderr.write("Usage: kb_qa_otp.py --sync\n")
        return 2
    try:
        key, updated = ensure_and_inject_passkey()
        rendered = render_user_agent(key)
        arbiter_rendered = False
        if ARBITER_TEMPLATE.is_file():
            arbiter_rendered = render_user_agent(ensure_arbiter_passkey(), ARBITER_TEMPLATE, claude_user_arbiter())
    except Exception as exc:  # a hook must never break session start
        sys.stderr.write(f"kb_qa_otp sync failed: {type(exc).__name__}: {exc}\n")
        return 0
    if not rendered:
        sys.stderr.write(f"kb_qa_otp: template missing, kb-qa agent not rendered: {AGENT_TEMPLATE}\n")
    if not arbiter_rendered:
        sys.stderr.write(f"kb_qa_otp: arbiter template missing, kb-qa-arbiter not rendered: {ARBITER_TEMPLATE}\n")
    sys.stderr.write(f"kb_qa_otp: passkey synced into {len(updated)} kb-qa.md file(s)\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
