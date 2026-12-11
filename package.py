#!/usr/bin/env python3
"""package.py — Build standard POSIX-compliant .plugin archives for KanbanBoard.

Outputs exclusively .plugin archives to dist/ (zero .zip files).
Bundles universal assets for both Antigravity and Claude Code environments,
including the comprehensive technical documentation wiki.
"""
import os
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
DIST_DIR = ROOT / "dist"

CORE_FILES = [
    "plugin.json",
    "mcp_config.json",
    "hooks.json",
    "hooks/guard.py",
    "hooks/hooks.json",
    "scripts/install_qa_lock.py",
    "scripts/pre_commit_verify_done.py",
    "scripts/wire_v26_crud.py",
    "README.md",
    "CLAUDE.md",
    "assets/logo.svg",
    "rules/AGENTS.md",
    "skills/kanban/SKILL.md",
    "skills/kanban/DAG-SYNTAX.md",
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    "commands/kanban-init.md",
    "commands/kanban-move.md",
    "commands/kanban-new.md",
    "commands/kanban-qa.md",
    "commands/kanban-status.md",
    "templates/kb-qa.md",
    "templates/kb-qa-arbiter.md",
    "kb.py",
    "kb_cases.py",
    "kb_crud.py",
    "kb_doc_constraints.py",
    "kb_doc_export.py",
    "kb_doc_queue.py",
    "kb_doc_runner.py",
    "kb_doc_show_verify.py",
    "kb_doc_store.py",
    "kb_doc_tts.py",
    "kb_doc_v401.py",
    "kb_ergonomics.py",
    "kb_epic.py",
    "kb_history.py",
    "kb_fs.py",
    "kb_qa_metrics.py",
    "kb_qa_findings.py",
    "kb_qa_rounds.py",
    "kb_qa_rules.py",
    "kb_qa_outcomes.py",
    "kb_doc_hints.py",
    "kb_identity.py",
    "kb_identity_hook.py",
    "kb_logs.py",
    "kb_qa_otp.py",
    "kb_repo_id.py",
    "kb_stack_diagram.py",
    "kb_version.py",
    "mcp_server.py",
    "viewer.py",
    "hooks/agy_hooks.json",
    "hooks/cc_hooks.json",
    "hooks/codex_hooks.json",
    "scripts/migrate_in_progress_to_build.py",
    "scripts/repair_mojibake.py",
    "scripts/wire_v27_otp.py",
    "scripts/wire_v3.py",
    "scripts/wire_v4.py",
    "scripts/wire_v401.py",
    "scripts/wire_v402.py",
    "scripts/wire_v500.py",
    "scripts/wire_v510.py",
    "scripts/wire_v520.py",
    "scripts/wire_v530.py",
    "scripts/wire_v540.py",
    "scripts/wire_v541.py",
    "apps/Board.bat",
    "resources/board.html",
    "tests/test_kanban.py",
    "tests/test_qa_lock.py",
    "tests/test_qa_e2e_isolation.py",
    "tests/test_v24_upgrades.py",
    "tests/test_v25_upgrades.py",
    "tests/test_v26_crud_and_guard.py",
    "tests/test_v27_qa_otp.py",
    "tests/test_v3_cases_history_and_build.py",
    "tests/test_v4_version_doc_and_runner.py",
    "tests/test_v401_queue_export_and_diagram.py",
    "tests/test_v402_defaults_and_ui.py",
    "tests/test_v500_identity_and_hooks.py",
    "tests/test_v510_epics.py",
    "tests/test_v520_logs_diagram_export_and_cases.py",
    "tests/test_v530_show_feedback_and_autoreload.py",
    "tests/test_v540_constraint_chain_and_tts.py",
    "tests/test_v541_preempted_constraints.py",
    "tests/test_v542_show_engine_and_verifier.py",
    "tests/test_v545_tell_architecture.py",
    "tests/test_v550_marketplace_and_qa_sync.py",
    "tests/fixtures/hook_payloads/pretooluse_main_session.json",
    "tests/fixtures/hook_payloads/pretooluse_plugin_kb_qa.json",
]

def collect_all_files():
    """Collect core files plus all wiki technical docs and templates."""
    files = list(CORE_FILES)
    
    # Include all wiki markdown files
    wiki_dir = ROOT / "wiki"
    if wiki_dir.exists():
        for p in sorted(wiki_dir.glob("*.md")):
            rel = p.relative_to(ROOT).as_posix()
            if rel not in files:
                files.append(rel)
                
    # Include doc_prompts internal files
    doc_prompts_dir = ROOT / "doc_prompts"
    if doc_prompts_dir.exists():
        for p in sorted(doc_prompts_dir.glob("*")):
            if p.is_file():
                rel = p.relative_to(ROOT).as_posix()
                if rel not in files:
                    files.append(rel)

    # Include doc_shared runtime files
    doc_shared_dir = ROOT / "doc_shared"
    if doc_shared_dir.exists():
        for p in sorted(doc_shared_dir.glob("*")):
            if p.is_file():
                rel = p.relative_to(ROOT).as_posix()
                if rel not in files:
                    files.append(rel)

    # Include resources if any (including resources/app/ modular frontend scripts)
    res_dir = ROOT / "resources"
    if res_dir.exists():
        for p in sorted(res_dir.rglob("*")):
            if p.is_file():
                rel = p.relative_to(ROOT).as_posix()
                if rel not in files:
                    files.append(rel)

    # Include skills (e.g. skills/kanban/* and skills/project-identity/*)
    skills_dir = ROOT / "skills"
    if skills_dir.exists():
        for p in sorted(skills_dir.rglob("*")):
            if p.is_file():
                rel = p.relative_to(ROOT).as_posix()
                if rel not in files:
                    files.append(rel)

    return sorted(files)

def clean_zip_archives():
    """Delete any stray .zip files in root or dist directory."""
    for z in ROOT.glob("*.zip"):
        print(f"Removing stray zip: {z}")
        z.unlink()
    if DIST_DIR.exists():
        for z in DIST_DIR.glob("*.zip"):
            print(f"Removing stray zip from dist: {z}")
            z.unlink()

def make_plugin_archive(dest_path: Path, files_to_include):
    """Build a standard POSIX-compliant .plugin archive (zip container)."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if dest_path.exists():
            dest_path.unlink()
    except OSError:
        pass

    with zipfile.ZipFile(dest_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel_str in files_to_include:
            file_path = ROOT / rel_str
            if not file_path.exists():
                print(f"  [SKIP] Missing: {rel_str}")
                continue

            # Ensure pure POSIX path with forward slashes only
            arcname = rel_str.replace("\\", "/")

            data = file_path.read_bytes()
            zinfo = zipfile.ZipInfo(arcname)
            zinfo.create_system = 3  # Unix
            # 0o755 for scripts/executables, 0o644 for regular files
            if arcname.endswith(".py") or arcname.endswith(".bat"):
                zinfo.external_attr = 0o755 << 16
            else:
                zinfo.external_attr = 0o644 << 16
            zinfo.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zinfo, data)
            print(f"  + {arcname}")

    print(f"--> Built: {dest_path.name} ({dest_path.stat().st_size:,} bytes)")

def main():
    print("=" * 60)
    print("KanbanBoard Universal Package Builder")
    print("=" * 60)
    
    clean_zip_archives()
    
    files = collect_all_files()
    print(f"Collected {len(files)} files to bundle.")

    DIST_DIR.mkdir(parents=True, exist_ok=True)

    # Output kanbanBoard.plugin only
    make_plugin_archive(DIST_DIR / "kanbanBoard.plugin", files)
    
    print("\nPackage build complete. Only .plugin archives generated in dist/.")

if __name__ == "__main__":
    main()
