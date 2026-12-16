"""kb_doc_hints.py - When to write project.md, epic.md and QA.md (v5.6 T011).

Agents rarely load a skill at the moment a board document should change, so the tools say it at that
moment instead, and lint catches what was skipped:
  move to verify      -> Builder note in the epic's `## QA notes` (deliberate trade-offs, so kb-qa does not flag them)
  repeated rejection  -> Reviewer note in the epic's `## QA notes` (same category rejected 3+ times in a project)
  epic_complete       -> update project.md (feature index, gotchas)
  lint                -> project.md without verify commands; completed epic whose epic.md is only its summary
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Optional

REVIEWER_NOTE_AT = 3
NOTES_HEADING = "## QA notes"
_VERIFY_HEADING = re.compile(
    r"^#{1,4}\s*(?:verify|verification|testing|tests?|commands|prove|checks?"
    r"|(?:how to|running|run(?:ning)? the) (?:verify|tests?|checks?)"
    r"|(?:test|build|dev|developer) commands|build (?:and|&) test|test (?:and|&) build)\b[^\n]*$",
    re.I | re.M)


def _notes_call(project: str, epic: str, prefix: str) -> str:
    return (f"kanban_doc(action='edit', project='{project}', epic='{epic}', edits=[{{old_str: '{NOTES_HEADING}\\n', "
            f"new_str: '{NOTES_HEADING}\\n- {prefix}<area>: <choice or pattern, and why>\\n'}}]) "
            f"(if epic.md has no '{NOTES_HEADING}' section yet, first add it at the end of the file)")


def builder_note_hint(ref: str) -> str:
    project, epic = ref.split("/")[:2]
    return ("Deliberate trade-off or style choice in this change that a reviewer might flag? Record it as a "
            f"Builder note in this epic's QA notes so kb-qa reads it first: {_notes_call(project, epic, '')}.")


def reviewer_note_hint(project: str, epic: str, category_counts: dict, categories: Iterable[str], notes_text: str) -> Optional[str]:
    """kb-qa keeps rejecting the same kind of problem in this epic: write it down once for every builder."""
    repeated = sorted(c for c in set(categories)
                      if c and c != "unstructured" and category_counts.get(c, 0) >= REVIEWER_NOTE_AT
                      and c.lower() not in (notes_text or "").lower())
    if not repeated:
        return None
    counts = ", ".join(f"{c} x{category_counts[c]}" for c in repeated)
    return (f"Project '{project}' keeps failing QA on the same kind of problem ({counts}). Add a Reviewer note to "
            f"epic '{epic}' naming the pattern and how to avoid it: {_notes_call(project, epic, 'Reviewer: ')}.")


def epic_complete_hint(project: str, epic: str) -> str:
    return (f"Epic '{epic}' is complete. Update project.md now while the context is fresh: add the feature to the "
            "feature index and record any gotcha that cost a QA round: "
            f"kanban_doc(action='edit', project='{project}', edits=[...]).")


def verify_block(project_md: str) -> Optional[str]:
    """The commands inside the first fenced block of the project's Verify section, or None."""
    for m in _VERIFY_HEADING.finditer(project_md or ""):
        rest = project_md[m.end():]
        nxt = re.search(r"^#{1,4}\s", rest, re.M)
        section = rest[: nxt.start()] if nxt else rest
        fence = re.search(r"```[^\n]*\n(.*?)```", section, re.S)
        if fence and fence.group(1).strip():
            return fence.group(1).strip("\n")
    return None


def has_verify_commands(project_md: str) -> bool:
    """A 'Verify' / 'Testing' / 'Commands' heading whose section holds a command in code formatting."""
    for m in _VERIFY_HEADING.finditer(project_md or ""):
        rest = project_md[m.end():]
        nxt = re.search(r"^#{1,4}\s", rest, re.M)
        section = rest[: nxt.start()] if nxt else rest
        if "```" in section or re.search(r"`[^`\n]{2,}`", section):
            return True
    return False


def epic_is_summary_only(epic_body: str, summary: str) -> bool:
    """epic.md holds nothing beyond its title and one-line summary."""
    lines = [ln.strip() for ln in (epic_body or "").splitlines()
             if ln.strip() and not ln.strip().startswith("#")]
    text = " ".join(lines)
    extra = text.replace((summary or "").strip(), "", 1).strip() if summary else text
    return len(extra) < 40  # nothing written beyond the summary (a real contract or outcome line is longer)


def lint_docs(board: Path, split_frontmatter) -> list[str]:
    """Warnings for board documents that were never written past their skeleton."""
    warnings: list[str] = []
    for p_dir in sorted(Path(board).iterdir()):
        if not p_dir.is_dir() or p_dir.name.startswith((".", "_")):
            continue
        proj_md = p_dir / "project.md"
        if proj_md.is_file():
            try:
                _, body = split_frontmatter(proj_md.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, ValueError) as e:  # one bad file must not abort lint (C218 F4)
                warnings.append(f"{p_dir.name}/project.md: unreadable ({type(e).__name__}); fix its encoding.")
                body = None
            if body is not None and not has_verify_commands(body):
                # Works from the CLI too: edit the file in place (kb.py doc -w would overwrite the whole charter).
                warnings.append(f"{p_dir.name}/project.md: no verify commands. Add a section '## Verify' with a fenced "
                                f"bash block of the commands that prove the project works, by editing "
                                f"{(p_dir / 'project.md').as_posix()} directly or with kanban_doc action='edit'.")
        for e_dir in sorted(p_dir.iterdir()):
            epic_md = e_dir / "epic.md"
            if not e_dir.is_dir() or not epic_md.is_file():
                continue
            try:
                meta, body = split_frontmatter(epic_md.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, ValueError) as e:
                warnings.append(f"{p_dir.name}/{e_dir.name}/epic.md: unreadable ({type(e).__name__}); fix its encoding.")
                continue
            if str(meta.get("state") or "").strip().lower() == "completed" and epic_is_summary_only(body, str(meta.get("summary") or "")):
                warnings.append(f"{p_dir.name}/{e_dir.name}/epic.md: completed epic holds only its summary; record the "
                                "outcome, shared contracts and scope edges (kanban_doc action='edit').")
    return warnings
