import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb_cases
import kb_doc_store
import kb_version
import viewer


class TestV402DefaultsAndUI(unittest.TestCase):
    def test_cluster_threshold_and_timeout_defaults(self):
        self.assertEqual(kb_version.DEFAULT_CLUSTER_THRESHOLD, 5)
        self.assertEqual(kb_doc_store.DEFAULT_DOC_CONFIG["cluster_threshold"], 5)
        self.assertEqual(kb_doc_store.DEFAULT_DOC_CONFIG["timeout_seconds"], 600)

        with tempfile.TemporaryDirectory() as tmp:
            cfg = kb_doc_store.save_global_config(Path(tmp), {"timeout_seconds": 30})
            self.assertEqual(cfg["timeout_seconds"], 30)
            cfg = kb_doc_store.save_global_config(Path(tmp), {"timeout_seconds": 1800})
            self.assertEqual(cfg["timeout_seconds"], 1800)
            with self.assertRaises(ValueError):
                kb_doc_store.save_global_config(Path(tmp), {"timeout_seconds": 29})
            with self.assertRaises(ValueError):
                kb_doc_store.save_global_config(Path(tmp), {"timeout_seconds": 1801})
            with self.assertRaises(ValueError):
                kb_doc_store.save_global_config(Path(tmp), {"cluster_threshold": 1})

    def test_v402_modular_ui_assets_present_and_csp_clean(self):
        app_dir = ROOT / "resources" / "app"
        expected_modules = [
            "state.js",
            "highlight.js",
            "sidebar.js",
            "versions_drawer.js",
            "cases_view.js",
            "logs_view.js",
            "config_view.js",
            "shell.js",
        ]
        self.assertTrue((ROOT / "resources" / "v402_app.css").exists())
        for mod in expected_modules:
            p = app_dir / mod
            self.assertTrue(p.exists(), f"Missing module {p}")
            text = p.read_text(encoding="utf-8")
            self.assertNotIn("style=", text, f"Inline style= found in {mod} (strict CSP forbids inline styles)")

        board_html = (ROOT / "resources" / "board.html").read_text(encoding="utf-8")
        self.assertIn("/assets/v402_app.css", board_html)
        for mod in expected_modules:
            self.assertIn(f"/assets/app/{mod}", board_html)
        for ctrl_id in ("f-q", "f-epic", "f-swimlanes", "f-showretired", "f-hidedone", "btn-leases", "conn-pill", "btn-refresh", "btn-theme"):
            self.assertIn(f'id="{ctrl_id}"', board_html)

        cases_js = (app_dir / "cases_view.js").read_text(encoding="utf-8")
        self.assertIn("data.items", cases_js)
        shell_js = (app_dir / "shell.js").read_text(encoding="utf-8")
        self.assertIn('window.dispatchEvent(new CustomEvent("kb:select-project"', shell_js)
        self.assertIn('window.dispatchEvent(new CustomEvent("kb:open-ticket"', shell_js)
        self.assertIn('window.addEventListener("kb:board-refreshed"', shell_js)
        self.assertIn("v42-highlight-label", shell_js)
        self.assertIn("v42-highlight-clear", shell_js)
        self.assertIn("showHoverCard", shell_js)
        self.assertIn("v42-filter-bar", shell_js)
        self.assertIn("v42-identity-top-btn", shell_js)
        self.assertIn("v42-docs-top-btn", shell_js)
        self.assertNotIn("v42-nav-docs", shell_js)
        self.assertNotIn("v42-nav-identity", shell_js)
        self.assertIn("v42-nav-cases", shell_js)
        self.assertIn("v42-nav-logs", shell_js)
        self.assertIn("v42-nav-config", shell_js)
        state_js = (app_dir / "state.js").read_text(encoding="utf-8")
        self.assertIn("getBoundingClientRect", state_js)
        sidebar_js = (app_dir / "sidebar.js").read_text(encoding="utf-8")
        self.assertIn("App.showHoverCard", sidebar_js)
        id_js = (ROOT / "resources" / "v500_identity.js").read_text(encoding="utf-8")
        self.assertIn("kb-theme", id_js)

    def test_v402_viewer_routes_projects_doc_and_case_reply(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = Path(tmp) / "board"
            proj = board / "demo"
            epic = proj / "core"
            epic.mkdir(parents=True)
            (proj / "project.md").write_text("# Demo\n\nDemo charter.\n", encoding="utf-8")
            (epic / "epic.md").write_text("# Core\n\nCore epic.\n", encoding="utf-8")
            (epic / "T001.md").write_text("---\ntitle: Seed ticket\nstatus: backlog\nsince: 2026-01-01T00:00:00Z\n---\n\n## Outcome\nSeed.\n", encoding="utf-8")
            kb_cases.api_case_create(
                title="Case Reply Test",
                tickets=["demo/core/T001"],
                body="Initial details.",
                kind="discovery",
                author="QA",
                board=board,
            )

            httpd = viewer.KanbanServer(board, 0)
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            base = f"http://127.0.0.1:{port}"
            try:
                with urlopen(f"{base}/health") as r:
                    health = json.loads(r.read().decode("utf-8"))
                self.assertIn(health["version"], ("4.0.2", "5.0.0", "5.1.0", "5.2.0", "5.3.0", "5.4.0", "5.4.1", "5.5.0", "5.5.1", "5.5.2", "5.5.3", "5.5.4", "5.5.5", "5.5.6", "5.5.7", "5.5.8", "5.6.0", "5.6.1", "5.6.2", "5.6.3", "5.7.0", "5.7.4", "5.7.5", "5.7.6"))

                with urlopen(f"{base}/api/board?summary=1") as r:
                    summary = json.loads(r.read().decode("utf-8"))
                self.assertIn("projects", summary)
                self.assertEqual([p["slug"] for p in summary["projects"]], ["demo"])

                with urlopen(f"{base}/doc/demo") as r:
                    doc_html = r.read().decode("utf-8")
                self.assertEqual(r.status, 200)
                self.assertIn('data-project="demo"', doc_html)
                self.assertIn("/favicon.svg", doc_html)
                self.assertIn("/doc-shared/shell.js", doc_html)
                doc_shell = (ROOT / "doc_shared" / "shell.js").read_text(encoding="utf-8")
                self.assertIn("/assets/logo.svg", doc_shell)
                self.assertIn("wip-running", doc_shell)
                self.assertIn("kb-show-wip-stage", doc_shell)
                self.assertNotIn("style=", doc_shell)

                with self.assertRaises(HTTPError) as ctx_trav:
                    urlopen(f"{base}/doc/..%2Fescape")
                self.assertEqual(ctx_trav.exception.code, 400)

                with urlopen(f"{base}/assets/v402_app.css") as r:
                    self.assertEqual(r.status, 200)
                with urlopen(f"{base}/assets/app/shell.js") as r:
                    self.assertEqual(r.status, 200)
                with urlopen(f"{base}/assets/app/logs_view.js") as r:
                    self.assertEqual(r.status, 200)

                csrf = httpd.csrf_token
                req_ok = Request(
                    f"{base}/api/case/reply",
                    data=json.dumps({"id": "C001", "author": "Boss", "body": "Approved for shipping."}).encode("utf-8"),
                    headers={"Content-Type": "application/json", "Origin": base, "X-Kanban-CSRF": csrf},
                    method="POST",
                )
                with urlopen(req_ok) as r:
                    res_ok = json.loads(r.read().decode("utf-8"))
                self.assertTrue(res_ok["ok"])

                with urlopen(f"{base}/api/case?id=C001") as r:
                    case_detail = json.loads(r.read().decode("utf-8"))
                self.assertTrue(any(rep["body"] == "Approved for shipping." for rep in case_detail["replies"]))

                req_empty = Request(
                    f"{base}/api/case/reply",
                    data=json.dumps({"id": "C001", "author": "Boss", "body": "   "}).encode("utf-8"),
                    headers={"Content-Type": "application/json", "Origin": base, "X-Kanban-CSRF": csrf},
                    method="POST",
                )
                with self.assertRaises(HTTPError) as ctx_empty:
                    urlopen(req_empty)
                self.assertEqual(ctx_empty.exception.code, 400)
            finally:
                httpd.shutdown()
                httpd.server_close()


if __name__ == "__main__":
    unittest.main()
