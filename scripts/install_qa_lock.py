#!/usr/bin/env python3
"""scripts/install_qa_lock.py — Cross-platform installer for KanbanBoard physical QA isolation.

Performs 4 steps:
  1. Generates ~/.kanban/.qa_secret (32 random bytes, hex) with restricted file permissions if absent.
  2. Installs kb-qa.md with resolved absolute paths into:
       - ~/.claude/agents/kb-qa.md   (Claude Code & Claude Desktop local Code sessions)
       - ~/.gemini/config/agents/kb-qa.md (Antigravity CLI / App / IDE)
  3. Merges the Antigravity PreToolUse guard into ~/.gemini/config/hooks.json without overwriting existing hooks.
  4. Optionally installs scripts/pre_commit_verify_done.py into .git/hooks/pre-commit (--install-git-hook).
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(ROOT))
import kb_qa_otp

REPO_ROOT = ROOT
MCP_SERVER = (REPO_ROOT / "mcp_server.py").resolve()
GUARD_SCRIPT = (REPO_ROOT / "hooks" / "guard.py").resolve()
KB_QA_TEMPLATE = kb_qa_otp.AGENT_TEMPLATE


def ensure_qa_secret() -> Path:
    sec_dir = Path.home() / ".kanban"
    sec_dir.mkdir(parents=True, exist_ok=True)
    sec_file = sec_dir / ".qa_secret"
    if not sec_file.exists():
        sec_file.write_text(secrets.token_hex(32) + "\n", encoding="utf-8")
        if os.name == "nt":
            user = os.environ.get("USERNAME", "")
            if user:
                subprocess.run(
                    ["icacls", str(sec_file), "/inheritance:r", "/grant:r", f"{user}:(R,W)"],
                    capture_output=True,
                )
        else:
            os.chmod(sec_file, stat.S_IRUSR | stat.S_IWUSR)
        print(f"[OK] Generated QA signing secret: {sec_file}")
    else:
        print(f"[OK] Existing QA signing secret preserved: {sec_file}")
    return sec_file


def render_kb_qa_agent(sec_file: Path, platform: str = "claude") -> str:
    text = KB_QA_TEMPLATE.read_text(encoding="utf-8")
    mcp_posix = MCP_SERVER.as_posix()
    text = text.replace("C:/Projects/kanbanBoard/mcp_server.py", mcp_posix)
    text = text.replace("${CLAUDE_PLUGIN_ROOT}/mcp_server.py", mcp_posix)
    text = text.replace("${PLUGIN_ROOT}/mcp_server.py", mcp_posix)
    if "KANBAN_QA_SECRET_FILE" not in text:
        text = text.replace(
            '      KANBAN_REQUIRE_QA_SIGNATURE: "1"',
            f'      KANBAN_REQUIRE_QA_SIGNATURE: "1"\n      KANBAN_QA_SECRET_FILE: "{sec_file.as_posix()}"',
        )
    if platform == "antigravity" and text.startswith("---\n"):
        end_idx = text.find("\n---\n", 4)
        if end_idx != -1:
            body = text[end_idx + 5:]
            agy_fm = (
                "---\n"
                "name: kb-qa\n"
                'description: "Independent QA auditor. Run when ticket enters verify to run Ponytail diff audit, positive+negative discriminator tests, and certify done."\n'
                "subagent: true\n"
                "mainAgent: false\n"
                "model: inherit\n"
                "tools:\n"
                "  - read_file\n"
                "  - write_file\n"
                "  - edit_file\n"
                "  - run_command\n"
                "---\n"
            )
            return agy_fm + body
    return text


def install_agents(sec_file: Path):
    targets = [
        (Path.home() / ".claude" / "agents" / "kb-qa.md", "claude"),
        (Path.home() / ".gemini" / "config" / "agents" / "kb-qa.md", "antigravity"),
    ]
    for dst, plat in targets:
        rendered = render_kb_qa_agent(sec_file, platform=plat)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(rendered, encoding="utf-8", newline="\n")
        print(f"[OK] Installed kb-qa subagent ({plat}): {dst}")


CLAUDE_DENY_RULES = [
    "Read(**/.qa_secret)",
    "Read(**/.qa_passkey)",
    "Read(**/.qa_nonces/**)",
    "Read(**/agents/kb-qa.md)",
    "Read(**/.qa_passkey_arbiter)",
    "Read(**/agents/kb-qa-arbiter.md)",
    "Edit(**/kanbanBoard/board/**)",
    "Edit(**/.kanban/board/**)",
]

# Claude Code matches file-write deny rules through Edit(...); Write(...) path rules never match
# and print a startup warning, so earlier installs' copies are removed on sync.
STALE_CLAUDE_DENY_RULES = {
    "Write(**/kanbanBoard/board/**)",
    "Write(**/.kanban/board/**)",
}

# Exact tool names only, so these calls skip auto mode's safety check:
# - kanban_qa: the guard hook still limits it to kb-qa, and the server still checks the passkey.
# - kanban_doc: reads/edits project.md, epic.md and the board QA.md notebook; QA.md changes are
#   attributed (ticket + reason), logged, and shown to kb-qa, which treats a weakening edit as a finding.
CLAUDE_ALLOW_RULES = [
    "mcp__plugin_kanban-board_kanban__kanban_qa",
    "mcp__plugin_kanban-board_kanban__kanban_doc",
]


def install_antigravity_hook():
    hooks_path = Path.home() / ".gemini" / "config" / "hooks.json"
    plugin_hooks = Path.home() / ".gemini" / "config" / "plugins" / "kanban-board" / "hooks.json"
    hooks_path.parent.mkdir(parents=True, exist_ok=True)
    existing = {}
    if hooks_path.exists():
        try:
            existing = json.loads(hooks_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            backup = hooks_path.with_suffix(".json.bak")
            shutil.copy2(hooks_path, backup)
            print(f"[WARN] Backed up malformed hooks.json to {backup}")
            existing = {}

    if plugin_hooks.is_file():
        removed = existing.pop("kanban-qa-guard", None)
        if removed is not None:
            hooks_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8", newline="\n")
            print(f"[OK] Removed duplicate kanban-qa-guard from {hooks_path} (managed by {plugin_hooks})")
        else:
            print(f"[OK] Antigravity PreToolUse guard managed by plugin hook: {plugin_hooks}")
        return

    existing["kanban-qa-guard"] = {
        "enabled": True,
        "PreToolUse": [
            {
                "matcher": "write_to_file|replace_file_content|multi_replace_file_content|view_file|read_file|write_file|edit_file|run_command",
                "hooks": [
                    {
                        "type": "command",
                        "command": f'"{sys.executable}" -S "{GUARD_SCRIPT.as_posix()}" --client antigravity',
                        "timeout": 10,
                    }
                ],
            }
        ],
    }
    hooks_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"[OK] Merged Antigravity PreToolUse guard into: {hooks_path}")


def install_claude_permissions_deny():
    claude_dir = Path.home() / ".claude"
    if not claude_dir.exists():
        return
    settings_path = claude_dir / "settings.json"
    settings = {}
    if settings_path.exists():
        try:
            settings = json.loads(settings_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            backup = settings_path.with_suffix(".json.bak")
            shutil.copy2(settings_path, backup)
            print(f"[WARN] Backed up malformed Claude settings.json to {backup}")
            settings = {}

    perms = settings.get("permissions")
    if not isinstance(perms, dict):
        perms = {}
    deny = perms.get("deny")
    if not isinstance(deny, list):
        deny = []
    merged = [r for r in dict.fromkeys([*deny, *CLAUDE_DENY_RULES]) if r not in STALE_CLAUDE_DENY_RULES]
    perms["deny"] = merged
    allow = perms.get("allow")
    if not isinstance(allow, list):
        allow = []
    perms["allow"] = list(dict.fromkeys([*allow, *CLAUDE_ALLOW_RULES]))
    settings["permissions"] = perms
    settings_path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"[OK] Synced {len(CLAUDE_DENY_RULES)} native permissions.deny rules and {len(CLAUDE_ALLOW_RULES)} allow rule into: {settings_path}")


def install_git_hook(target_repo: Path):
    git_hooks = target_repo / ".git" / "hooks"
    if not git_hooks.is_dir():
        print(f"[SKIP] No .git/hooks directory found in {target_repo}")
        return
    dst = git_hooks / "pre-commit"
    hook_body = (
        "#!/usr/bin/env sh\n"
        f'"{sys.executable}" "{(REPO_ROOT / "scripts" / "pre_commit_verify_done.py").as_posix()}"\n'
    )
    dst.write_text(hook_body, encoding="utf-8", newline="\n")
    if os.name != "nt":
        os.chmod(dst, 0o755)
    print(f"[OK] Installed git pre-commit hook: {dst}")


def _sync_v27_passkey(force_rotate: bool = False):
    _, updated = kb_qa_otp.ensure_and_inject_passkey(force_rotate=force_rotate)
    print(f"[v2.7 OTP] qa_passkey synced into {len(updated)} kb-qa.md file(s) (secret redacted).")


def main():
    parser = argparse.ArgumentParser(description="Install KanbanBoard QA physical isolation lock")
    parser.add_argument(
        "--rotate-key",
        action="store_true",
        help="Force-rotate ~/.kanban/.qa_passkey and re-inject into kb-qa.md",
    )
    parser.add_argument(
        "--install-git-hook",
        default=None,
        help="Optional target git repo path to install pre-commit HMAC verification hook",
    )
    args = parser.parse_args()

    sec_file = ensure_qa_secret()
    install_agents(sec_file)
    install_antigravity_hook()
    install_claude_permissions_deny()
    if args.install_git_hook:
        install_git_hook(Path(args.install_git_hook).resolve())

    _sync_v27_passkey(force_rotate=getattr(args, "rotate_key", False))
    print("\nDone! Restart Claude Code / Claude Desktop / Antigravity to load the isolated kb-qa subagent and hooks.")


if __name__ == "__main__":
    main()
