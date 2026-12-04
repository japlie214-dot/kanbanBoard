"""Unit and Pluto negative tests for v545 TELL code-grounded 2-stage architecture."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import kb_doc_constraints  # noqa: E402
import kb_doc_runner  # noqa: E402
import kb_doc_store  # noqa: E402
import kb_version  # noqa: E402


def _write_done_ticket(board: Path, project: str, epic: str, tid: str, title: str, files: list[str], body: str = "") -> Path:
    ep_dir = board / project / epic
    ep_dir.mkdir(parents=True, exist_ok=True)
    p = ep_dir / f"{tid}.md"
    f_yaml = json.dumps(files)
    p.write_text(
        f"---\nid: {tid}\ntitle: {title}\nstatus: done\nfiles: {f_yaml}\n---\n\n{body or '## Outcome\nDone.'}\n",
        encoding="utf-8",
    )
    return p


class TestV545TellArchitecture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.board = self.base / "board"
        self.repo = self.base / "chicken-demo"
        self.repo.mkdir(parents=True)
        (self.board / "chicken-demo").mkdir(parents=True)
        (self.board / "chicken-demo" / "project.md").write_text(
            f"---\nproject: chicken-demo\nversion: V1.1.0\nrepo_path: {self.repo.as_posix()}\n---\n# Demo\n",
            encoding="utf-8",
        )
        kb_version.load_version_state(self.board, "chicken-demo")
        kb_doc_store.save_project_config(self.board, "chicken-demo", {"primary_backend": "codex"})

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_confined_source_collector_and_pluto_security_guards(self):
        (self.repo / "build.mjs").write_text("export const MARKER = '/*__JS__*/';\n", encoding="utf-8")
        (self.repo / "verify.mjs").write_text("const EXPECTED_IDS = ['btn-feed', 'weather'];\n", encoding="utf-8")
        (self.repo / ".env").write_text("API_SECRET=supersecret\n", encoding="utf-8")
        (self.repo / "secrets.json").write_text('{"token":"leak"}\n', encoding="utf-8")
        (self.repo / "farm.html").write_text("<html>" + ("x" * 35000) + "</html>", encoding="utf-8")
        outside = self.base / "outside.py"
        outside.write_text("TOP_SECRET = 1\n", encoding="utf-8")

        res = kb_doc_constraints.collect_repo_source_context(
            self.board,
            "chicken-demo",
            ["build.mjs", "verify.mjs", ".env", "secrets.json", "../outside.py", "/etc/passwd", "C:\\Windows\\win.ini"],
        )
        src_paths = [f["path"] for f in res["source_files"]]
        self.assertIn("build.mjs", src_paths)
        self.assertIn("verify.mjs", src_paths)
        # Pluto negative: secrets, outside paths, and >28KB built bundle are never in source_files content
        self.assertNotIn(".env", src_paths)
        self.assertNotIn("secrets.json", src_paths)
        self.assertNotIn("../outside.py", src_paths)
        self.assertNotIn("farm.html", src_paths)
        idx_map = {x["path"]: x for x in res["file_index"]}
        self.assertEqual(idx_map["farm.html"]["kind"], "large_artifact_omitted")
        self.assertNotIn("supersecret", json.dumps(res))
        self.assertNotIn("TOP_SECRET", json.dumps(res))

    def test_02_two_stage_tell_splits_sections_and_feeds_assigned_files_and_existing_html(self):
        (self.repo / "build.mjs").write_text("const SPLICE = '/*__STYLE__*/';\n", encoding="utf-8")
        (self.repo / "verify.mjs").write_text("const REQUIRED_DOM_IDS = 22;\n", encoding="utf-8")
        _write_done_ticket(self.board, "chicken-demo", "relay-build", "T001", "Relay build & check", ["build.mjs", "verify.mjs"])

        # Pre-seed an overloaded mixed section so TELL sees existing tell_html and splits it
        kb_doc_store.upsert_section(
            self.board,
            "chicken-demo",
            "relay-build",
            title="Old Mixed Bucket",
            summary="Mixed build and test",
            tell_html="<article><p>Old thin road-sign note.</p></article>",
            version="V1.0.0",
            source_tickets=["chicken-demo/relay-build/T001"],
            parent_section="Build",
        )

        # Single-stage build_tell_prompt includes code, existing_sections, and required contract text
        single_prompt = kb_doc_runner.build_tell_prompt(
            self.board, "chicken-demo", "V1.1.0", ["chicken-demo/relay-build/T001"]
        )
        self.assertIn("TELL Authoring Guide", single_prompt)
        self.assertIn("Do NOT call any tools", single_prompt)
        self.assertIn("REQUIRED_DOM_IDS", single_prompt)
        self.assertIn("Old thin road-sign note.", single_prompt)

        prompts_seen: list[str] = []

        def staged_exec(inv, timeout):
            prompt_text = inv["stdin_bytes"].decode("utf-8")
            prompts_seen.append(prompt_text)
            if len(prompts_seen) == 1:
                self.assertIn("Stage 1 of 2", prompt_text)
                self.assertIn("file_index", prompt_text)
                return 0, json.dumps({
                    "architecture_rationale": "Separate bundling from verification harness.",
                    "delete_sections": ["relay-build"],
                    "resolve_feedback": [],
                    "sections": [
                        {
                            "slug": "build-pipeline",
                            "parent_section": "Build",
                            "title": "Build Pipeline",
                            "summary": "Splices assets into farm.html via build.mjs",
                            "order": 0,
                            "source_tickets": ["chicken-demo/relay-build/T001"],
                            "assigned_files": ["build.mjs"],
                            "scope_notes": "Document splice tokens in build.mjs",
                        },
                        {
                            "slug": "verification-harness",
                            "parent_section": "Quality",
                            "title": "Verification Harness",
                            "summary": "Validates 22 DOM IDs in verify.mjs",
                            "order": 1,
                            "source_tickets": ["chicken-demo/relay-build/T001"],
                            "assigned_files": ["verify.mjs"],
                            "scope_notes": "Document REQUIRED_DOM_IDS",
                        },
                    ],
                }), ""
            if len(prompts_seen) == 2:
                self.assertIn("Stage 2 of 2", prompt_text)
                self.assertIn("SPLICE", prompt_text)
                return 0, json.dumps({
                    "slug": "build-pipeline",
                    "parent_section": "Build",
                    "title": "Build Pipeline",
                    "summary": "Splices assets via /*__STYLE__*/",
                    "order": 0,
                    "source_tickets": ["chicken-demo/relay-build/T001"],
                    "tell_html": "<article><h2>Build</h2><p>Uses <code>/*__STYLE__*/</code>.</p></article>",
                }), ""
            self.assertIn("Stage 2 of 2", prompt_text)
            self.assertIn("REQUIRED_DOM_IDS", prompt_text)
            return 0, json.dumps({
                "slug": "verification-harness",
                "parent_section": "Quality",
                "title": "Verification Harness",
                "summary": "Asserts 22 DOM IDs",
                "order": 1,
                "source_tickets": ["chicken-demo/relay-build/T001"],
                "tell_html": "<article><h2>Verify</h2><p>Checks 22 DOM IDs.</p></article>",
            }), ""

        res = kb_doc_runner.run_tell_update(
            self.board, "chicken-demo", "V1.1.0", ["chicken-demo/relay-build/T001"],
            executor=staged_exec, two_stage=True,
        )
        self.assertTrue(res["ok"], res)
        self.assertEqual(len(prompts_seen), 3)
        self.assertEqual(set(res["upserted"]), {"build-pipeline", "verification-harness"})
        self.assertEqual(res["deleted"], ["relay-build"])
        manifest = kb_doc_store.load_manifest(self.board, "chicken-demo")
        slugs = [s["slug"] for s in manifest["sections"]]
        self.assertEqual(slugs, ["build-pipeline", "verification-harness"])

    def test_03_pluto_stage2_failure_leaves_existing_manifest_unmutated(self):
        (self.repo / "build.mjs").write_text("export const A = 1;\n", encoding="utf-8")
        _write_done_ticket(self.board, "chicken-demo", "relay-build", "T001", "Relay build", ["build.mjs"])
        kb_doc_store.upsert_section(
            self.board,
            "chicken-demo",
            "existing-sec",
            title="Existing",
            summary="Must remain intact",
            tell_html="<article><p>Intact.</p></article>",
            version="V1.0.0",
            source_tickets=["chicken-demo/relay-build/T001"],
        )

        call_num = 0

        def failing_stage2(inv, timeout):
            nonlocal call_num
            call_num += 1
            if call_num == 1:
                return 0, json.dumps({
                    "delete_sections": ["existing-sec"],
                    "sections": [
                        {"slug": "new-a", "title": "New A", "assigned_files": ["build.mjs"]},
                        {"slug": "new-b", "title": "New B", "assigned_files": ["build.mjs"]},
                    ],
                }), ""
            if call_num == 2:
                return 0, json.dumps({"slug": "new-a", "title": "New A", "tell_html": "<article>ok</article>"}), ""
            # Stage 2 returns empty tell_html for second section
            return 0, json.dumps({"slug": "new-b", "title": "New B", "tell_html": ""}), ""

        res = kb_doc_runner.run_tell_update(
            self.board, "chicken-demo", "V1.1.0", ["chicken-demo/relay-build/T001"],
            executor=failing_stage2, two_stage=True,
        )
        self.assertFalse(res["ok"])
        manifest = kb_doc_store.load_manifest(self.board, "chicken-demo")
        self.assertEqual([s["slug"] for s in manifest["sections"]], ["existing-sec"])
        sec = kb_doc_store.read_section(self.board, "chicken-demo", "existing-sec")
        self.assertIn("Intact.", sec["tell_html"])


if __name__ == "__main__":
    unittest.main()
