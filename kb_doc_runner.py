#!/usr/bin/env python3
"""kb_doc_runner.py — Sterilized Antigravity (agy) & Codex CLI runner for kb-doc.

Mirrors memberBerries's exact CLI sterilization (crates/memb/src/curate.rs,
crates/memb-curator/src/backend.rs, crates/memb/src/config.rs):
  - Empty `cwd` at `<board>/_doc_sandbox` (no repo files contaminate the session).
  - `KANBAN_INTERNAL=1` in child env.
  - For `agy`: empty `USERPROFILE` & `HOME` at `<board>/_doc_home` so user plugins,
    MCP servers, rules, and skills never leak in (saved sign-in stays outside);
    prompt piped via `stdin` as `{"event": "user", "message": {"content": prompt}}\n`.
  - For `codex`: `--ignore-user-config --ignore-rules -s read-only --ephemeral
    --skip-git-repo-check -c project_doc_max_bytes=0` + full `--disable ...` list;
    raw UTF-8 prompt piped via `stdin`.
  - Windows Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`) on win32 so child
    processes die cleanly on timeout/exit.
  - Read-only CLI: Python passes a structured context bundle on `stdin` and validates
    + writes the returned JSON section CRUD ops via `kb_doc_store`.
  - Automatic fallback from primary backend to fallback backend on failure/timeout.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

import kb_doc_constraints
import kb_doc_show_verify
import kb_doc_store
import kb_doc_tts
import kb_doc_v401
import kb_version
import kb_identity

REPO_ROOT = Path(__file__).resolve().parent

CODEX_DISABLED_FEATURES = (
    "apps",
    "plugins",
    "hooks",
    "goals",
    "multi_agent",
    "in_app_browser",
    "browser_use",
    "computer_use",
    "tool_suggest",
    "skill_search",
    "skill_mcp_dependency_install",
    "view_image",
    "sleep_tool",
    "remote_plugin",
    "plugin_sharing",
    "memories",
)


def build_cli_invocation(
    backend: str,
    model: str,
    timeout_seconds: int,
    board: Path,
    prompt: str,
    reasoning_effort: str = "medium",
) -> dict[str, Any]:
    """Construct exact sterilized argv, env, cwd, and stdin_bytes for `agy` or `codex`."""
    b = backend.strip().lower()
    sandbox_dir = board / "_doc_sandbox"
    sandbox_dir.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ)
    env["KANBAN_INTERNAL"] = "1"

    if b == "agy":
        home_dir = board / "_doc_home"
        home_dir.mkdir(parents=True, exist_ok=True)
        env["USERPROFILE"] = str(home_dir)
        env["HOME"] = str(home_dir)
        argv = [
            "agy",
            "--model",
            model,
            "--disable-slash-commands",
            "--input-format",
            "stream-json",
            "--output-format",
            "stream-json",
            "--print-timeout",
            f"{int(timeout_seconds)}s",
        ]
        stdin_bytes = (json.dumps({"event": "user", "message": {"content": prompt}}, ensure_ascii=False) + "\n").encode("utf-8")
        return {"backend": "agy", "argv": argv, "env": env, "cwd": str(sandbox_dir), "stdin_bytes": stdin_bytes}

    if b == "codex":
        argv = [
            "codex",
            "exec",
            "-m",
            model,
            "-c",
            f"model_reasoning_effort={reasoning_effort}",
            "-s",
            "read-only",
            "--skip-git-repo-check",
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
            "-c",
            "project_doc_max_bytes=0",
        ]
        for feat in CODEX_DISABLED_FEATURES:
            argv.extend(["--disable", feat])
        stdin_bytes = prompt.encode("utf-8")
        return {"backend": "codex", "argv": argv, "env": env, "cwd": str(sandbox_dir), "stdin_bytes": stdin_bytes}

    raise ValueError(f"Unsupported kb-doc backend: {backend}")


def _attach_windows_kill_job(proc: subprocess.Popen) -> Optional[int]:
    """Bind a child process to a Windows KillOnClose Job Object so timeouts kill the whole tree."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return None

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in (
                "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
            )]

        class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
                ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        kernel32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
        kernel32.AssignProcessToJobObject(job, int(proc._handle))
        return job
    except Exception:
        return None


def _close_windows_job(job: Optional[int]) -> None:
    if job and sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.kernel32.CloseHandle(job)
        except Exception:
            pass


class KbDocRunnerError(RuntimeError):
    """Raised when primary and fallback kb-doc backends fail; retains per-attempt diagnostics."""

    def __init__(self, message: str, attempts: Optional[list[dict[str, Any]]] = None):
        super().__init__(message)
        self.attempts = list(attempts or [])


def _extract_agy_stream_text(stdout: str) -> str:
    """Extract assistant text from Antigravity `--output-format stream-json` NDJSON."""
    result_chunks: list[str] = []
    assistant_chunks: list[str] = []
    delta_chunks: list[str] = []
    plain_chunks: list[str] = []
    saw_json_event = False
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            plain_chunks.append(line)
            continue
        if isinstance(ev, dict):
            saw_json_event = True
            ev_name = str(ev.get("event") or ev.get("type") or "").lower()
            if ev_name == "result":
                res_obj = ev.get("result")
                if isinstance(res_obj, dict):
                    fin_reason = str(res_obj.get("finished_reason") or "").strip().lower()
                    res_status = str(res_obj.get("status") or "").strip().upper()
                    if fin_reason == "print_timeout":
                        raise TimeoutError("agy hit --print-timeout with turn still in progress (partial output discarded).")
                    if res_status and res_status not in ("SUCCESS", "OK"):
                        raise RuntimeError(f"agy result status={res_status} reason={fin_reason or 'unknown'}")
                    if isinstance(res_obj.get("response"), str) and res_obj["response"]:
                        result_chunks.append(res_obj["response"])
                        continue

            if ev_name == "step_update":
                step = ev.get("step_update")
                if isinstance(step, dict):
                    stype = str(step.get("step_type") or "").lower()
                    delta = step.get("text_delta")
                    if stype in ("agent_response", "") and isinstance(delta, str) and delta:
                        delta_chunks.append(delta)
                    continue

            msg = ev.get("message")
            txt = ""
            if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                txt = msg["content"]
            elif isinstance(ev.get("content"), str):
                txt = ev["content"]
            elif isinstance(ev.get("text"), str):
                txt = ev["text"]
            if not txt:
                continue
            if ev_name == "result":
                result_chunks.append(txt)
            elif ev_name in ("assistant", "message", ""):
                assistant_chunks.append(txt)
            else:
                delta_chunks.append(txt)
    if result_chunks:
        return result_chunks[-1].strip()
    if assistant_chunks:
        return "\n".join(assistant_chunks).strip()
    if delta_chunks:
        return "".join(delta_chunks).strip()
    if plain_chunks:
        return "\n".join(plain_chunks).strip()
    return "" if saw_json_event else (stdout or "").strip()


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Parse a JSON object from CLI stdout (tolerates ```json fences)."""
    text = (raw_text or "").strip()
    if not text:
        raise ValueError("Empty response from kb-doc CLI.")
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S | re.I)
    if fence:
        text = fence.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start:end + 1]
    obj = json.loads(text)
    if not isinstance(obj, dict):
        raise ValueError("kb-doc response must be a JSON object.")
    return obj


_ACTIVE_PROCS_LOCK = threading.Lock()
_ACTIVE_PROCS: set[subprocess.Popen] = set()


def terminate_active_processes() -> int:
    """Terminate any in-flight kb-doc CLI subprocesses cleanly on server shutdown."""
    with _ACTIVE_PROCS_LOCK:
        procs = list(_ACTIVE_PROCS)
    killed = 0
    for proc in procs:
        if proc.poll() is None:
            try:
                proc.kill()
                killed += 1
            except Exception:
                pass
    return killed


def _default_subprocess_executor(inv: dict[str, Any], timeout_seconds: int) -> tuple[int, str, str]:
    argv = list(inv["argv"])
    resolved = shutil.which(argv[0])
    if resolved:
        argv[0] = resolved
    proc = subprocess.Popen(
        argv,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=inv["cwd"],
        env=inv["env"],
        shell=False,
    )
    job = _attach_windows_kill_job(proc)
    with _ACTIVE_PROCS_LOCK:
        _ACTIVE_PROCS.add(proc)
    try:
        out_b, err_b = proc.communicate(input=inv["stdin_bytes"], timeout=timeout_seconds + 15)
        return proc.returncode, out_b.decode("utf-8", errors="replace"), err_b.decode("utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        return 124, "", f"Timed out after {timeout_seconds}s"
    finally:
        with _ACTIVE_PROCS_LOCK:
            _ACTIVE_PROCS.discard(proc)
        _close_windows_job(job)


def _summarize_failure_tail(stderr: str, stdout: str, max_chars: int = 700) -> str:
    err_txt = (stderr or "").strip()
    if err_txt:
        return err_txt[-max_chars:] if len(err_txt) > max_chars else err_txt
    out_txt = (stdout or "").strip()
    if out_txt:
        return out_txt[-400:] if len(out_txt) > 400 else out_txt
    return "no stderr/stdout captured"


def _run_with_fallback_detailed(
    board: Path,
    cfg: dict[str, Any],
    prompt: str,
    executor: Optional[Callable[[dict[str, Any], int], tuple[int, str, str]]] = None,
) -> tuple[dict[str, Any], str, bool, list[dict[str, Any]]]:
    """Execute sterilized primary backend; retry once on fallback, retaining full attempt logs."""
    exec_fn = executor or _default_subprocess_executor
    timeout = int(cfg.get("timeout_seconds", 150))
    attempts_cfg = [
        (cfg["primary_backend"], cfg["primary_model"], False),
        (cfg["fallback_backend"], cfg["fallback_model"], True),
    ]
    attempt_logs: list[dict[str, Any]] = []
    for backend, model, is_fallback in attempts_cfg:
        t0 = time.monotonic()
        inv = build_cli_invocation(
            backend=backend,
            model=model,
            timeout_seconds=timeout,
            board=board,
            prompt=prompt,
            reasoning_effort=str(cfg.get("fallback_reasoning_effort", "medium")),
        )
        raw_text = ""
        try:
            rc, stdout, stderr = exec_fn(inv, timeout)
            dur_ms = int((time.monotonic() - t0) * 1000)
            if rc != 0:
                detail = _summarize_failure_tail(stderr, stdout)
                err_msg = f"{backend} ({model}) exited {rc}: {detail}"
                attempt_logs.append({
                    "backend": backend,
                    "model": model,
                    "is_fallback": is_fallback,
                    "rc": rc,
                    "duration_ms": dur_ms,
                    "error": err_msg,
                })
                continue
            raw_text = _extract_agy_stream_text(stdout) if backend == "agy" else stdout
            parsed = extract_json_object(raw_text)
            attempt_logs.append({
                "backend": backend,
                "model": model,
                "is_fallback": is_fallback,
                "rc": 0,
                "duration_ms": dur_ms,
                "error": None,
            })
            return parsed, backend, is_fallback, attempt_logs
        except FileNotFoundError as exc:
            err_msg = f"{backend} binary not found: {exc}"
            attempt_logs.append({
                "backend": backend,
                "model": model,
                "is_fallback": is_fallback,
                "rc": None,
                "duration_ms": int((time.monotonic() - t0) * 1000),
                "error": err_msg,
            })
        except Exception as exc:
            tail = f" | raw={raw_text[:200]!r}" if raw_text else ""
            err_msg = f"{backend} ({model}) failed: {exc}{tail}"
            attempt_logs.append({
                "backend": backend,
                "model": model,
                "is_fallback": is_fallback,
                "rc": None,
                "duration_ms": int((time.monotonic() - t0) * 1000),
                "error": err_msg,
            })
    summary = " | ".join(a["error"] for a in attempt_logs if a.get("error")) or "unknown error"
    raise KbDocRunnerError(f"Both kb-doc backends failed: {summary}", attempts=attempt_logs)


def _run_with_fallback(
    board: Path,
    cfg: dict[str, Any],
    prompt: str,
    executor: Optional[Callable[[dict[str, Any], int], tuple[int, str, str]]] = None,
) -> tuple[dict[str, Any], str, bool]:
    """Execute sterilized primary backend; on error/timeout/invalid JSON, retry once on fallback."""
    parsed, backend, is_fallback, _ = _run_with_fallback_detailed(board, cfg, prompt, executor=executor)
    return parsed, backend, is_fallback



def _append_identity_context(board: Path, project: str, prompt: str) -> str:
    # [v5.0.0] inject optional project SOUL + VOICE identity context
    block = kb_identity.build_kb_doc_identity_block(board, project)
    return f"{prompt}\n\n{block}" if block else prompt

def _read_ticket_excerpt(board: Path, ref: str, max_chars: int = 2400) -> str:
    parts = [x for x in (ref or "").strip("/").split("/") if x]
    if len(parts) != 3:
        return ""
    ep_dir = board / parts[0] / parts[1]
    if not ep_dir.is_dir():
        return ""
    tid = parts[2]
    for p in ep_dir.glob(f"{tid}*.md"):
        try:
            txt = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
            if txt.startswith("---\n"):
                end = txt.find("\n---\n", 4)
                if end != -1:
                    txt = txt[end + 5:].strip()
            return txt[:max_chars]
        except OSError:
            return ""
    return ""


def _read_epic_summaries(board: Path, project: str, epics: set[str], max_chars: int = 1500) -> dict[str, str]:
    out: dict[str, str] = {}
    for ep in sorted(epics):
        ep_md = board / project / ep / "epic.md"
        if ep_md.is_file():
            try:
                out[ep] = ep_md.read_text(encoding="utf-8", errors="replace")[:max_chars]
            except OSError:
                pass
    return out


def _collect_tell_bundle(board: Path, project: str, version: str, shipped_tickets: list[str]) -> dict[str, Any]:
    """Build shared TELL evidence bundle: shipped tickets, all-done index, existing tell_html, constraints, and repo source files."""
    manifest = kb_doc_store.load_manifest(board, project)
    open_fb = kb_doc_store.list_feedback(board, project, status="open", target="tell")
    done_list = kb_version.scan_project_done_tickets(board, project)
    done_tickets = {t["ref"]: t for t in done_list}
    touched_epics: set[str] = set()
    ticket_summaries: list[dict[str, Any]] = []
    ref_files: list[str] = []

    for ref in shipped_tickets:
        if ref not in done_tickets:
            continue
        t = done_tickets[ref]
        touched_epics.add(t["epic"])
        for fp in (t.get("files") or []):
            if fp not in ref_files:
                ref_files.append(fp)
        entry: dict[str, Any] = {
            "ref": ref,
            "epic": t["epic"],
            "title": t["title"],
            "files": t["files"],
            "cases": t["cases"],
        }
        excerpt = _read_ticket_excerpt(board, ref)
        if excerpt:
            entry["details"] = excerpt
        ticket_summaries.append(entry)

    # Also gather file paths across all done tickets so refreshes / holistic splits can inspect full repo files
    all_done_index: list[dict[str, Any]] = []
    for t in done_list:
        touched_epics.add(t["epic"])
        for fp in (t.get("files") or []):
            if fp not in ref_files:
                ref_files.append(fp)
        all_done_index.append({
            "ref": t["ref"],
            "epic": t["epic"],
            "title": t["title"],
            "files": t.get("files") or [],
        })

    existing_sections: dict[str, dict[str, Any]] = {}
    for entry in (manifest.get("sections") or []):
        slug = entry.get("slug")
        if not slug:
            continue
        try:
            sec = kb_doc_store.read_section(board, project, slug)
            existing_sections[slug] = {
                "slug": slug,
                "parent_section": entry.get("parent_section") or sec["meta"].get("parent_section"),
                "title": entry.get("title") or sec["meta"].get("title"),
                "summary": entry.get("summary") or sec["meta"].get("summary"),
                "source_tickets": sec["meta"].get("source_tickets") or entry.get("source_tickets") or [],
                "tell_html": (sec.get("tell_html") or "")[:6000],
            }
        except Exception:
            continue

    evidence_refs = list(dict.fromkeys(list(shipped_tickets) + [t["ref"] for t in done_list]))
    repo_context = kb_doc_constraints.collect_repo_source_context(board, project, ref_files)

    return {
        "mode": "TELL",
        "project": project,
        "version": version,
        "epic_docs": _read_epic_summaries(board, project, touched_epics),
        "shipped_tickets": ticket_summaries,
        "all_done_tickets": all_done_index,
        "current_manifest": manifest,
        "existing_sections": existing_sections,
        "open_boss_feedback": open_fb,
        "constraint_evidence": kb_doc_constraints.build_constraint_evidence(board, project, evidence_refs),
        "repo_context": repo_context,
    }


def build_tell_architect_prompt(
    board: Path,
    project: str,
    version: str,
    shipped_tickets: list[str],
    *,
    bundle: Optional[dict[str, Any]] = None,
) -> str:
    """Stage 1 of 2 (Information Architect): design cohesive subsystem sections and file assignments."""
    data = bundle or _collect_tell_bundle(board, project, version, shipped_tickets)
    repo_ctx = data.get("repo_context") or {}
    file_previews = [
        {
            "path": f["path"],
            "bytes": f["bytes"],
            "preview": f["content"][:1400],
        }
        for f in (repo_ctx.get("source_files") or [])
    ]
    existing_overviews = {
        slug: {k: v for k, v in info.items() if k != "tell_html"} | {"tell_preview": (info.get("tell_html") or "")[:800]}
        for slug, info in (data.get("existing_sections") or {}).items()
    }
    arch_bundle = {
        "mode": "TELL_ARCHITECT",
        "project": data["project"],
        "version": data["version"],
        "epic_docs": data["epic_docs"],
        "shipped_tickets": data["shipped_tickets"],
        "all_done_tickets": data["all_done_tickets"],
        "current_manifest": data["current_manifest"],
        "existing_sections": existing_overviews,
        "open_boss_feedback": data["open_boss_feedback"],
        "constraint_evidence": data["constraint_evidence"],
        "repo_root": repo_ctx.get("repo_root"),
        "file_index": repo_ctx.get("file_index") or [],
        "source_previews": file_previews,
    }
    guide = kb_doc_v401.load_internal_prompt(REPO_ROOT, "tell")
    header = f"{guide}\n\n---\n\n" if guide else ""
    return _append_identity_context(
        board,
        project,
        header
        + "You are the Information Architect for kb-doc TELL (Stage 1 of 2 — Section Taxonomy & File Assignment ONLY, NO tell_html yet).\n"
        "IMPORTANT: Respond in a single turn with STRICT JSON ONLY. Do NOT call any tools (run_command, read_file, view_file, grep_search, browser_*); the sandbox directory is empty by design.\n"
        "Review `source_previews`, `file_index`, `all_done_tickets`, `current_manifest`, and `open_boss_feedback` to organize documentation by durable technical subsystems and reader workflows rather than 1:1 epic/ticket buckets.\n"
        "- Split any existing section that mixes distinct runtime responsibilities (e.g., build assembly vs verification/determinism testing), and include the retired/split old slug in `delete_sections`.\n"
        "- Assign exact source file paths from `file_index` to each planned section's `assigned_files` (up to 6 focused sections).\n"
        "Return STRICT JSON ONLY:\n"
        '{"architecture_rationale": "...", '
        '"delete_sections": ["old-or-split-slug"], '
        '"resolve_feedback": [{"id": "fb-xxxx", "resolution_note": "..."}], '
        '"overrides_css": null, '
        '"sections": [{"slug": "kebab-case", "parent_section": "Subsystem", "title": "...", "summary": "1-sentence contract summary", '
        '"order": 0, "source_tickets": ["proj/epic/T001"], "assigned_files": ["file.js"], '
        '"scope_notes": "Exact invariants, functions, DOM IDs, configs, and failure modes this page must document"}]}\n\n'
        f"CONTEXT_BUNDLE:\n{json.dumps(arch_bundle, indent=2, ensure_ascii=False)}\n",
    )


def build_tell_section_prompt(
    board: Path,
    project: str,
    version: str,
    section_plan: dict[str, Any],
    sibling_sections: list[dict[str, Any]],
    *,
    bundle: Optional[dict[str, Any]] = None,
) -> str:
    """Stage 2 of 2 (Deep Author): write full code-grounded tell_html for one planned subsystem section."""
    data = bundle or _collect_tell_bundle(board, project, version, section_plan.get("source_tickets") or [])
    slug = str(section_plan.get("slug") or "").strip().lower()
    assigned_files = [str(f) for f in (section_plan.get("assigned_files") or []) if str(f).strip()]
    source_files = kb_doc_constraints.extract_source_files_for_paths(
        board, project, assigned_files, data.get("repo_context")
    )
    existing = (data.get("existing_sections") or {}).get(slug) or {}

    sec_bundle = {
        "mode": "TELL_SECTION",
        "project": project,
        "version": version,
        "section_plan": section_plan,
        "sibling_sections": [
            {"slug": s.get("slug"), "title": s.get("title"), "summary": s.get("summary")}
            for s in sibling_sections if s.get("slug") != slug
        ],
        "existing_tell_html": existing.get("tell_html") or "",
        "assigned_source_files": source_files,
        "tickets": [
            t for t in (data.get("shipped_tickets") or [])
            if not section_plan.get("source_tickets") or t.get("ref") in section_plan.get("source_tickets", [])
        ] or data.get("shipped_tickets") or [],
        "open_boss_feedback": data.get("open_boss_feedback") or [],
        "constraint_evidence": data.get("constraint_evidence") or {},
    }
    guide = kb_doc_v401.load_internal_prompt(REPO_ROOT, "tell")
    header = f"{guide}\n\n---\n\n" if guide else ""
    return _append_identity_context(
        board,
        project,
        header
        + "You are the Deep Technical Author for kb-doc TELL (Stage 2 of 2 — Single Subsystem Page).\n"
        "IMPORTANT: Respond in a single turn with STRICT JSON ONLY. Do NOT call any tools.\n"
        "Author complete, self-contained engineering documentation for `section_plan` grounded strictly in `assigned_source_files` and `constraint_evidence`:\n"
        "- Document real function/constant names, exact DOM IDs/CSS classes, formula/threshold numbers, splice markers, CLI flags, exit behavior, and failure bounds verified in `assigned_source_files`.\n"
        "- Focus strictly on this subsystem's scope (`sibling_sections` cover other subsystems).\n"
        "Return STRICT JSON ONLY:\n"
        '{"slug": "...", "parent_section": "...", "title": "...", "summary": "...", '
        '"order": 0, "source_tickets": ["proj/epic/T001"], "stack_diagram": null, "tell_html": "<article>...</article>"}\n\n'
        f"SECTION_CONTEXT:\n{json.dumps(sec_bundle, indent=2, ensure_ascii=False)}\n",
    )


def build_tell_prompt(
    board: Path,
    project: str,
    version: str,
    shipped_tickets: list[str],
) -> str:
    """Build a self-contained read-only context bundle for kb-doc TELL mode (single-stage compatibility)."""
    data = _collect_tell_bundle(board, project, version, shipped_tickets)
    repo_ctx = data.get("repo_context") or {}
    bundle: dict[str, Any] = {
        "mode": "TELL",
        "project": project,
        "version": version,
        "epic_docs": data["epic_docs"],
        "shipped_tickets": data["shipped_tickets"],
        "all_done_tickets": data["all_done_tickets"],
        "current_manifest": data["current_manifest"],
        "existing_sections": data["existing_sections"],
        "open_boss_feedback": data["open_boss_feedback"],
        "constraint_evidence": data["constraint_evidence"],
        "repo_root": repo_ctx.get("repo_root"),
        "file_index": repo_ctx.get("file_index") or [],
        "source_files": repo_ctx.get("source_files") or [],
    }
    guide = kb_doc_v401.load_internal_prompt(REPO_ROOT, "tell")
    header = f"{guide}\n\n---\n\n" if guide else ""
    return _append_identity_context(
        board,
        project,
        header
        + "You are kb-doc running in TELL mode for a containerized living documentation site.\n"
        "IMPORTANT: Respond in a single turn with STRICT JSON ONLY. Do NOT call any tools (run_command, read_file, view_file, grep_search, browser_*); the sandbox directory is empty by design.\n"
        "Organize by durable technical subsystems (split sections that mix separate runtimes), document exact contracts verified in `source_files`, and address open Boss feedback.\n"
        "Return STRICT JSON ONLY with schema:\n"
        '{"upsert_sections": [{"slug": "kebab-case", "parent_section": "Subsystem", "title": "...", "summary": "...", '
        '"order": 0, "source_tickets": ["proj/epic/T001"], "stack_diagram": null, "tell_html": "<article>...</article>"}], '
        '"delete_sections": ["old-slug"], '
        '"resolve_feedback": [{"id": "fb-xxxx", "resolution_note": "..."}], '
        '"overrides_css": null}\n'
        f"\nCONTEXT_BUNDLE:\n{json.dumps(bundle, indent=2, ensure_ascii=False)}\n"
        ,
    )


def _build_show_bundle(board: Path, project: str, slug: str) -> dict[str, Any]:
    bundle = kb_doc_v401.build_show_context_v401(board, project, slug)
    src_tickets = (
        bundle.get("source_tickets")
        or (bundle.get("meta") or {}).get("source_tickets")
        or [t["ref"] for t in (bundle.get("tickets") or []) if isinstance(t, dict) and t.get("ref")]
    )
    bundle["constraint_evidence"] = kb_doc_constraints.build_constraint_evidence(
        board, project, src_tickets, tell_html=bundle.get("tell_html") or ""
    )
    return bundle


def build_show_director_prompt(board: Path, project: str, slug: str) -> str:
    """Stage 1 prompt: choose one everyday real-world parallel and choreograph coherent micro-beats."""
    bundle = _build_show_bundle(board, project, slug)
    # Strip legacy show.js from director step so it invents a fresh real-world story
    clean_bundle = {k: v for k, v in bundle.items() if k != "existing_show_js"}
    return _append_identity_context(
        board,
        project,
        "You are the Story Director for kb-doc SHOW (Stage 1 of 2 — Story & Narration ONLY, NO JavaScript yet).\n"
        "IMPORTANT: Respond in a single turn with STRICT JSON ONLY. Do NOT call any tools.\n"
        "Deliver a coherent, kid-clear story script using ONE everyday real-world scene whose physical cause-and-effect matches the software truth in `CONTEXT_BUNDLE`:\n"
        "1. `software_core`: in plain words, what breaks, why the obvious shortcut still leaks, and what mechanism enforces correctness.\n"
        "2. `real_world_theme`, `setting`, `cast`: one cohesive everyday place and cast of physical props/characters, each paired cleanly via `represents` to a short, spoken-friendly software concept name (e.g. `farm.html`, `build.mjs`, `verify.mjs`, `VM realms`, `JSON snapshots`).\n"
        "3. `beats`: rapid `~1.5-3s` visual shifts opening inside stakes -> showing the shortcut failing -> showing the real safeguard working. Keep spoken `narration` natural (`~8-14` words per beat) and bridge key props directly inside `narration` with plain `'that's <concept>'` / `'those are <concept>'` phrases so the viewer hears and sees the mapping together.\n"
        "Return STRICT JSON ONLY:\n"
        '{"software_core": "...", "real_world_theme": "...", "setting": "...", '
        '"cast": [{"actor": "...", "represents": "short readable concept"}], '
        '"show_subtitle": "Short punchy subtitle", '
        '"show_companion_html": "<p>Short companion takeaway.</p>", '
        '"resolve_feedback": [{"id": "fb-xxxx", "resolution_note": "..."}], '
        '"beats": [{"label": "...", "start": 0, "end": 2.4, "visual_action": "...", "camera": "...", "caption": "...", "narration": "..."}]}\n\n'
        f"CONTEXT_BUNDLE:\n{json.dumps(clean_bundle, indent=2, ensure_ascii=False)}\n"
        ,
    )


def build_show_animator_prompt(board: Path, project: str, slug: str, director_plan: dict[str, Any]) -> str:
    """Stage 2 prompt: translate DIRECTOR_PLAN into crisp 480x270 HiDPI Canvas 2D JS."""
    guide = kb_doc_v401.load_internal_prompt(REPO_ROOT, "show")
    header = f"{guide}\n\n---\n\n" if guide else ""
    return _append_identity_context(
        board,
        project,
        header
        + "You are the Canvas 2D Animator for kb-doc SHOW (Stage 2 of 2).\n"
        "IMPORTANT: Respond in a single turn with STRICT JSON ONLY. Do NOT call any tools.\n"
        "Translate `DIRECTOR_PLAN` faithfully into `export function mountShow(container, engine, meta)` following the SHOW Specification above.\n"
        "Stage alignment checks:\n"
        "- Preserve every beat's exact `{ label, start, end, caption, narration }` inside `const beats = [...]` and call `engine.drawSafeHud(ctx, t, beats)`.\n"
        "- Use `{ x: 240, y: 135, zoom: 1 }` as the neutral `engine.withCamera(ctx, { x, y, zoom }, fn)` center and paint your full `480x270` background outside `withCamera`.\n"
        "- Label visible props concisely using their `DIRECTOR_PLAN.cast` pairing (`actor · represents`). On beats where `narration` lands a `\"that's ...\"` / `\"those are ...\"` bridge, highlight that single target object and point one clean `\"that's <short concept>\"` callout straight at it (avoiding redundant stacked labels on the same prop).\n"
        "Return STRICT JSON ONLY:\n"
        '{"storyboard": {"software_core": "...", "real_world_scenario": "...", "cast": ["..."], "beats": [{"label": "...", "start": 0, "end": 2.4, "caption": "...", "narration": "..."}]}, '
        '"show_js": "export function mountShow(container, engine, meta) { ... return engine.mount(container, { duration, beats, meta, render(ctx, { t, liveT }) { ... } }); }", '
        '"show_subtitle": "...", '
        '"show_companion_html": "...", '
        '"resolve_feedback": []}\n\n'
        f"TARGET: {project}/{slug}\n"
        f"DIRECTOR_PLAN:\n{json.dumps(director_plan, indent=2, ensure_ascii=False)}\n"
        ,
    )


def build_show_prompt(board: Path, project: str, slug: str) -> str:
    """Build a read-only context bundle for on-demand Boss SHOW generation (480x270 2D retro Canvas)."""
    bundle = _build_show_bundle(board, project, slug)
    guide = kb_doc_v401.load_internal_prompt(REPO_ROOT, "show")
    header = f"{guide}\n\n---\n\n" if guide else ""
    return _append_identity_context(
        board,
        project,
        header
        + "You are kb-doc running in SHOW mode (Boss on-demand).\n"
        "IMPORTANT: Respond in a single turn with STRICT JSON ONLY. Do NOT call any tools (run_command, read_file, view_file, grep_search, browser_*); the sandbox directory is empty by design.\n"
        "Deliver the complete `SHOW Authoring Guide` above as a single JSON payload.\n"
        "Return STRICT JSON ONLY with schema:\n"
        '{"storyboard": {"software_core": "...", "real_world_scenario": "...", "cast": ["real-world actor = software concept"], "beats": [{"label": "...", "start": 0, "end": 2.5, "caption": "...", "narration": "..."}]}, '
        '"show_js": "export function mountShow(container, engine, meta) { ... return engine.mount(container, { duration, beats, meta, render(ctx, { t, liveT }) { ... } }); }", '
        '"show_subtitle": "Short punchy subtitle", '
        '"show_companion_html": "<p>Short companion takeaway.</p>", '
        '"resolve_feedback": [{"id": "fb-xxxx", "resolution_note": "..."}]}\n\n'
        f"CONTEXT_BUNDLE:\n{json.dumps(bundle, indent=2, ensure_ascii=False)}\n"
        ,
    )


def run_tell_update(
    board: Path,
    project: str,
    version: str,
    shipped_tickets: list[str],
    executor: Optional[Callable[[dict[str, Any], int], tuple[int, str, str]]] = None,
    two_stage: Optional[bool] = None,
) -> dict[str, Any]:
    """Run sterilized kb-doc TELL update (2-stage Architect + Per-Section Deep Author when enabled) and apply atomically."""
    cfg = kb_doc_store.load_effective_config(board, project)
    kb_doc_store.purge_expired_feedback(board, project, retention_days=int(cfg.get("feedback_retention_days", 120)))
    run_id = "run-" + uuid.uuid4().hex[:8]
    t0 = time.monotonic()
    use_two_stage = (executor is None) if two_stage is None else bool(two_stage)

    try:
        if use_two_stage:
            bundle = _collect_tell_bundle(board, project, version, shipped_tickets)
            arch_prompt = build_tell_architect_prompt(board, project, version, shipped_tickets, bundle=bundle)
            arch_plan, backend_used, fallback_used, attempts = _run_with_fallback_detailed(
                board, cfg, arch_prompt, executor=executor
            )
            planned = [s for s in (arch_plan.get("sections") or []) if isinstance(s, dict) and s.get("slug")][:6]
            if planned:
                upserts: list[dict[str, Any]] = []
                for sec_plan in planned:
                    sec_prompt = build_tell_section_prompt(
                        board, project, version, sec_plan, planned, bundle=bundle
                    )
                    sec_out, b2, fb2, sec_attempts = _run_with_fallback_detailed(
                        board, cfg, sec_prompt, executor=executor
                    )
                    attempts.extend(sec_attempts)
                    backend_used = b2 or backend_used
                    fallback_used = bool(fallback_used or fb2)
                    html_val = str(sec_out.get("tell_html") or "").strip()
                    if not html_val:
                        raise ValueError(f"kb-doc TELL Stage 2 returned empty tell_html for '{sec_plan.get('slug')}'.")
                    upserts.append({
                        "slug": sec_out.get("slug") or sec_plan["slug"],
                        "parent_section": sec_out.get("parent_section") or sec_plan.get("parent_section") or "General",
                        "title": sec_out.get("title") or sec_plan.get("title") or sec_plan["slug"],
                        "summary": sec_out.get("summary") or sec_plan.get("summary") or "",
                        "order": sec_out.get("order") if sec_out.get("order") is not None else sec_plan.get("order", 0),
                        "source_tickets": sec_out.get("source_tickets") or sec_plan.get("source_tickets") or shipped_tickets,
                        "stack_diagram": sec_out.get("stack_diagram"),
                        "tell_html": html_val,
                    })
                payload = {
                    "upsert_sections": upserts,
                    "delete_sections": arch_plan.get("delete_sections") or [],
                    "resolve_feedback": arch_plan.get("resolve_feedback") or [],
                    "overrides_css": arch_plan.get("overrides_css"),
                }
            elif arch_plan.get("upsert_sections") is not None:
                payload = arch_plan
            else:
                raise ValueError("kb-doc TELL Stage 1 returned neither sections nor upsert_sections.")
        else:
            prompt = build_tell_prompt(board, project, version, shipped_tickets)
            payload, backend_used, fallback_used, attempts = _run_with_fallback_detailed(
                board, cfg, prompt, executor=executor
            )

        upserted: list[str] = []
        upserted_set: set[str] = set()
        for sec in payload.get("upsert_sections") or []:
            kb_doc_v401.snapshot_section(board, project, sec["slug"])
            meta = kb_doc_store.upsert_section(
                board,
                project,
                sec["slug"],
                title=sec.get("title", sec["slug"]),
                summary=sec.get("summary", ""),
                tell_html=sec.get("tell_html", ""),
                version=version,
                source_tickets=sec.get("source_tickets", shipped_tickets),
                order=sec.get("order"),
                parent_section=sec.get("parent_section"),
            )
            kb_doc_v401.apply_stack_diagram_if_present(board, project, meta["slug"], sec.get("stack_diagram"))
            upserted.append(meta["slug"])
            upserted_set.add(meta["slug"])

        deleted: list[str] = []
        for slug in payload.get("delete_sections") or []:
            norm_del = str(slug or "").strip().lower()
            if not norm_del or norm_del in upserted_set:
                continue
            try:
                kb_doc_v401.snapshot_section(board, project, norm_del)
            except Exception:
                pass
            if kb_doc_store.delete_section(board, project, norm_del):
                deleted.append(norm_del)

        resolved_fb: list[str] = []
        for fb in payload.get("resolve_feedback") or []:
            if isinstance(fb, dict) and fb.get("id"):
                res = kb_doc_store.resolve_feedback(
                    board, project, str(fb["id"]), version, str(fb.get("resolution_note", ""))
                )
                if res:
                    resolved_fb.append(res["id"])

        if isinstance(payload.get("overrides_css"), str) and payload["overrides_css"].strip():
            kb_doc_store.write_overrides_css(board, project, payload["overrides_css"])

        dur_ms = int((time.monotonic() - t0) * 1000)
        rec = {
            "run_id": run_id,
            "mode": "tell",
            "project": project,
            "version": version,
            "backend_used": backend_used,
            "fallback_used": fallback_used,
            "status": "ok",
            "upserted": upserted,
            "deleted": deleted,
            "resolved_feedback": resolved_fb,
            "attempts": attempts,
            "duration_ms": dur_ms,
        }
        kb_doc_store.append_run_log(board, project, rec)
        return {"ok": True, **rec}
    except Exception as exc:
        dur_ms = int((time.monotonic() - t0) * 1000)
        rec = {
            "run_id": run_id,
            "mode": "tell",
            "project": project,
            "version": version,
            "status": "error",
            "error": str(exc),
            "attempts": getattr(exc, "attempts", []),
            "duration_ms": dur_ms,
        }
        kb_doc_store.append_run_log(board, project, rec)
        return {"ok": False, **rec}


def run_show_generate(
    board: Path,
    project: str,
    slug: str,
    executor: Optional[Callable[[dict[str, Any], int], tuple[int, str, str]]] = None,
) -> dict[str, Any]:
    """Run on-demand Boss SHOW generation for a single section."""
    cfg = kb_doc_store.load_effective_config(board, project)
    sec = kb_doc_store.read_section(board, project, slug)
    version = sec["meta"].get("tell_version") or kb_version.load_version_state(board, project)["version"]
    run_id = "run-" + uuid.uuid4().hex[:8]
    t0 = time.monotonic()
    prompt = build_show_prompt(board, project, slug)

    try:
        director_plan: Optional[dict[str, Any]] = None
        if executor is None:
            dir_prompt = build_show_director_prompt(board, project, slug)
            director_plan, backend_used, fallback_used, attempts = _run_with_fallback_detailed(
                board, cfg, dir_prompt, executor=None
            )
            prompt = build_show_animator_prompt(board, project, slug, director_plan)
            payload, backend_used, fb_anim, anim_attempts = _run_with_fallback_detailed(
                board, cfg, prompt, executor=None
            )
            fallback_used = bool(fallback_used or fb_anim)
            attempts.extend(anim_attempts)
            if isinstance(director_plan, dict):
                if not payload.get("show_subtitle") and director_plan.get("show_subtitle"):
                    payload["show_subtitle"] = director_plan["show_subtitle"]
                if not payload.get("show_companion_html") and director_plan.get("show_companion_html"):
                    payload["show_companion_html"] = director_plan["show_companion_html"]
                if not payload.get("resolve_feedback") and director_plan.get("resolve_feedback"):
                    payload["resolve_feedback"] = director_plan["resolve_feedback"]
        else:
            payload, backend_used, fallback_used, attempts = _run_with_fallback_detailed(
                board, cfg, prompt, executor=executor
            )
        show_js = str(payload.get("show_js") or "").strip()
        if not show_js:
            raise ValueError("kb-doc returned empty show_js.")
        strict_verify = executor is None
        ver = kb_doc_show_verify.verify_show_js(show_js, strict=strict_verify)
        if not ver["ok"]:
            issues = "; ".join((ver.get("fatal") or []) + (ver.get("warnings") or []))
            repair_prompt = (
                prompt
                + "\n\n[PREVIOUS SHOW_JS FAILED RUNTIME VERIFICATION — FIX EVERY ISSUE BELOW AND RETURN VALID STRICT JSON ONLY]\n"
                + f"Verification issues: {issues}\n"
                + "Checklist: `boilOffset` returns a scalar number (never `.x`/`.y`), use `engine.easeSpring(u)` for 0..1 progress, "
                + "`engine.withCamera(ctx, { x, y, zoom }, fn)` uses `{ x: 240, y: 135, zoom: 1 }` as neutral center (never `{ x: 0, y: 0 }`), "
                + "keep text inside x=[34..446] y=[38..224], ensure animations visibly move across beats.\n"
                + f"Broken show_js:\n{show_js[:3500]}\n"
            )
            payload2, b2, fb2, rep_attempts = _run_with_fallback_detailed(board, cfg, repair_prompt, executor=executor)
            attempts.extend(rep_attempts)
            cand2 = str((payload2 or {}).get("show_js") or "").strip()
            if cand2:
                payload, backend_used, fallback_used, show_js = payload2, b2, fb2, cand2
                ver = kb_doc_show_verify.verify_show_js(show_js, strict=strict_verify)
            if ver.get("fatal"):
                raise ValueError("SHOW JS failed runtime verification: " + "; ".join(ver["fatal"]))
        kb_doc_v401.snapshot_section(board, project, slug)
        kb_doc_store.upsert_section(
            board,
            project,
            slug,
            title=sec["meta"]["title"],
            summary=sec["meta"].get("summary", ""),
            show_js=show_js,
            version=version,
            show_subtitle=payload.get("show_subtitle"),
            show_companion_html=payload.get("show_companion_html"),
        )
        sb_beats = (
            (payload.get("storyboard") or {}).get("beats")
            if isinstance(payload.get("storyboard"), dict)
            else None
        ) or kb_doc_tts.extract_beats_from_show_js(show_js)
        tts_res = kb_doc_tts.synthesize_show_audio(
            board,
            project,
            slug,
            sb_beats,
            enabled=bool(cfg.get("tts_enabled", True)),
            auto_install=bool(cfg.get("tts_auto_install", False)),
            voice=str(cfg.get("tts_voice", "alba")),
        )
        resolved_fb: list[str] = []
        for fb in payload.get("resolve_feedback") or []:
            if isinstance(fb, dict) and fb.get("id"):
                res = kb_doc_store.resolve_feedback(
                    board, project, str(fb["id"]), version, str(fb.get("resolution_note", ""))
                )
                if res:
                    resolved_fb.append(res["id"])
        dur_ms = int((time.monotonic() - t0) * 1000)
        rec = {
            "run_id": run_id,
            "mode": "show",
            "project": project,
            "section": slug,
            "version": version,
            "backend_used": backend_used,
            "fallback_used": fallback_used,
            "tts_engine": tts_res.get("engine"),
            "director_plan": director_plan,
            "status": "ok",
            "resolved_feedback": resolved_fb,
            "attempts": attempts,
            "duration_ms": dur_ms,
        }
        kb_doc_store.append_run_log(board, project, rec)
        return {"ok": True, **rec}
    except Exception as exc:
        dur_ms = int((time.monotonic() - t0) * 1000)
        rec = {
            "run_id": run_id,
            "mode": "show",
            "project": project,
            "section": slug,
            "version": version,
            "status": "error",
            "error": str(exc),
            "attempts": getattr(exc, "attempts", []),
            "duration_ms": dur_ms,
        }
        kb_doc_store.append_run_log(board, project, rec)
        return {"ok": False, **rec}


def run_queued_job(
    board: Path,
    job: dict[str, Any],
    executor: Optional[Callable[[dict[str, Any], int], tuple[int, str, str]]] = None,
) -> dict[str, Any]:
    """Execute a queued TELL or SHOW job from kb_doc_queue."""
    mode = str(job.get("mode") or "").strip().lower()
    project = str(job.get("project") or "").strip()
    if mode == "tell":
        version = str(job.get("version") or kb_version.load_version_state(board, project).get("version") or "V0.0.0")
        shipped = list(job.get("shipped_tickets") or [])
        return run_tell_update(board, project, version, shipped, executor=executor)
    if mode == "show":
        slug = str(job.get("slug") or "").strip()
        return run_show_generate(board, project, slug, executor=executor)
    return {"ok": False, "error": f"Unknown kb-doc job mode: {mode}"}
