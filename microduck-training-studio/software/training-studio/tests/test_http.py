import http.client
import base64
import hashlib
import json
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from training_studio.colab import ColabBridge, ColabPool, parse_usage
from training_studio.config import StudioError
from training_studio.server import create_server, safe_file
from training_studio.service import StudioService


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.web = self.root / "web"
        self.web.mkdir()
        (self.web / "index.html").write_text("training studio", encoding="utf-8")
        self.shared = self.root / "shared"
        self.shared.mkdir()
        (self.shared / "duck3d.js").write_text("export{}", encoding="utf-8")
        (self.shared / "app.js").write_text("secret", encoding="utf-8")
        self.service = StudioService(self.root / "state", self.root / "engine", demo=True)
        self.server = create_server(self.service, "127.0.0.1", 0, web_root=self.web, shared_root=self.shared, token="secret-token")
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.service.shutdown()
        self.thread.join()
        self.tmp.cleanup()

    def request(self, method, path, payload=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        head = {"X-Studio-Token": "secret-token", **(headers or {})}
        if payload is not None:
            head["Content-Type"] = "application/json"
        conn.request(method, path, body=json.dumps(payload) if payload is not None else None, headers=head)
        res = conn.getresponse()
        body = res.read()
        conn.close()
        return res.status, body, dict(res.headers)

    def test_state_and_static_assets(self):
        status, body, headers = self.request("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["mode"], "demo")
        self.assertIn("nosniff", headers.get("X-Content-Type-Options", ""))
        self.assertEqual(self.request("GET", "/")[1], b"training studio")

    def test_csp_allows_only_exact_repository_importmap_hash(self):
        html = (Path(__file__).resolve().parents[1] / "web/index.html").read_text(encoding="utf-8")
        source = re.search(r'<script type="importmap">(.*?)</script>', html, re.S).group(1)
        digest = base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()
        self.assertEqual(digest, "iPcDvAuliaRrhvDxfMXLBSsTjj9Ltu/Gnz87vbMIGjE=")
        csp = self.request("GET", "/")[2]["Content-Security-Policy"]
        scripts = next(part.strip() for part in csp.split(";") if part.strip().startswith("script-src "))
        self.assertIn("'sha256-" + digest + "'", scripts)
        self.assertNotIn("'unsafe-inline'", scripts)

    def test_authentication_and_host_origin_enforcement(self):
        self.assertEqual(self.request("GET", "/api/state", headers={"X-Studio-Token": "wrong"})[0], 401)
        self.assertEqual(self.request("GET", "/api/state", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.request("POST", "/api/runs", {}, headers={"Origin": "http://evil.example"})[0], 403)
        self.assertEqual(self.request("GET", "/api/state", headers={"Origin": f"http://127.0.0.1:{self.port}"})[0], 200)

    def test_create_and_errors_are_json(self):
        status, body, _ = self.request("POST", "/api/runs", {"recipe_id": "hd1910-flat", "kind": "smoke"})
        self.assertEqual(status, 201)
        run_id = json.loads(body)["run"]["id"]
        self.assertEqual(json.loads(self.request("GET", "/api/runs/" + run_id)[1])["id"], run_id)
        for path, expected in (("/api/runs/missing", 404), ("/api/nope", 404)):
            status, body, _ = self.request("GET", path)
            self.assertEqual(status, expected)
            self.assertIn("error", json.loads(body))
        self.assertEqual(self.request("POST", "/api/runs", {"kind": "shell"})[0], 400)

    def test_shared_and_static_routes_contained(self):
        self.assertEqual(self.request("GET", "/shared/duck3d.js")[0], 200)
        for path in ("/shared/app.js", "/shared/../app.js", "/%2e%2e/run.py", "/shared/vendor/%2e%2e/app.js", "/api/artifacts/missing/../run.json"):
            self.assertIn(self.request("GET", path)[0], (403, 404))

    def test_range_and_missing_auth_on_artifact(self):
        status, body, headers = self.request("GET", "/", headers={"Range": "bytes=0-7"})
        self.assertEqual((status, body), (206, b"training"))
        self.assertEqual(headers["Content-Range"], "bytes 0-7/15")
        self.assertEqual(self.request("GET", "/api/artifacts/missing/foo.zip", headers={"X-Studio-Token": ""})[0], 401)

    def test_colab_routes_to_selected_backend_and_preserves_request_checks(self):
        bridge = ColabBridge(self.root)
        with self.assertRaises(StudioError):
            create_server(self.service, "0.0.0.0", 0, token="secret-token", colab=bridge)

        original_port = self.port

        @contextmanager
        def forward(method, path, payload=None, byte_range=None):
            connection = http.client.HTTPConnection("127.0.0.1", original_port, timeout=3)
            headers = {"X-Studio-Token": "secret-token"}
            if byte_range:
                headers["Range"] = byte_range
            if payload is not None:
                headers["Content-Type"] = "application/json"
            try:
                connection.request(method, path, json.dumps(payload) if payload is not None else None, headers)
                yield connection.getresponse()
            finally:
                connection.close()

        bridge.forward = forward
        proxy = create_server(self.service, port=0, web_root=self.web, shared_root=self.shared,
                              token="secret-token", colab=bridge)
        thread = threading.Thread(target=proxy.serve_forever, daemon=True)
        thread.start()
        self.port = proxy.server_address[1]
        try:
            self.assertEqual(json.loads(self.request("GET", "/api/colab")[1])["phase"], "idle")
            bridge.selected = True
            state = json.loads(self.request("GET", "/api/state")[1])
            self.assertEqual(state["execution_backend"], "colab")
            self.assertEqual(self.request("POST", "/api/runs", {}, {"X-Studio-Backend": "local"})[0], 409)
            self.assertEqual(self.request("POST", "/api/colab", {"gpu": "G4"}, {"Origin": "https://elsewhere.example"})[0], 403)
            self.assertEqual(self.request("POST", "/api/colab", {"gpu": "invalid"})[0], 400)
            result, _, _ = self.request("POST", "/api/runs", {"kind": "smoke"}, {"X-Studio-Backend": "colab"})
            self.assertEqual(result, 201)
        finally:
            proxy.shutdown()
            proxy.server_close()
            bridge.shutdown()
            thread.join()

    def test_colab_workers_accept_concurrent_tasks_and_isolate_results(self):
        def start(service, cleanup, **kwargs):
            server = create_server(service, port=0, token="secret-token", **kwargs)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            cleanup.callback(thread.join)
            cleanup.callback(server.server_close)
            cleanup.callback(server.shutdown)
            return server.server_address[1]

        def forward_to(port):
            @contextmanager
            def forward(method, path, payload=None, byte_range=None):
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
                headers = {"X-Studio-Token": "secret-token"}
                if payload is not None:
                    headers["Content-Type"] = "application/json"
                try:
                    connection.request(method, path, json.dumps(payload) if payload is not None else None, headers)
                    yield connection.getresponse()
                finally:
                    connection.close()
            return forward

        with ExitStack() as cleanup:
            workers = {}
            for number in (1, 2):
                bridge = ColabBridge(self.root, worker=number)
                cleanup.callback(bridge.shutdown)
                service = StudioService(self.root / f"state-{number}", self.root / f"engine-{number}",
                                        demo=True, demo_interval=1)
                cleanup.callback(service.shutdown)
                bridge.forward = forward_to(start(service, cleanup))
                bridge.selected = True
                workers[str(number)] = bridge
            self.assertEqual(workers["1"].session, "microduck-studio")
            self.assertEqual(workers["2"].session, "microduck-studio-2")
            self.assertNotEqual(workers["1"].directory, workers["2"].directory)
            self.port = start(self.service, cleanup, colab_workers=workers, web_root=self.web)
            self.assertEqual(self.request("GET", "/?worker=2")[0], 200)
            self.assertEqual(self.request("GET", "/?worker=9")[0], 400)
            self.assertEqual(self.request("GET", "/api/state", headers={"X-Studio-Colab-Worker": "9"})[0], 404)
            pool = json.loads(self.request("GET", "/api/colab/workers")[1])
            self.assertEqual([worker["id"] for worker in pool["workers"]], ["1", "2"])

            def submit(worker, recipe):
                headers = {"X-Studio-Colab-Worker": worker, "X-Studio-Backend": "colab"}
                code, body, _ = self.request("POST", "/api/runs", {"recipe_id": recipe, "kind": "smoke"}, headers)
                self.assertEqual(code, 201, body)
                return headers, json.loads(body)["run"]["id"]

            with ThreadPoolExecutor(max_workers=2) as executor:
                flat = executor.submit(submit, "1", "hd1910-flat")
                rough = executor.submit(submit, "2", "hd1910-rough")
                flat_headers, flat_id = flat.result()
                rough_headers, rough_id = rough.result()

            for headers, own, other in ((flat_headers, flat_id, rough_id), (rough_headers, rough_id, flat_id)):
                state = json.loads(self.request("GET", "/api/state", headers=headers)[1])
                self.assertEqual(state["active_run_id"], own)
                self.assertEqual([run["id"] for run in state["runs"]], [own])
                self.assertEqual(self.request("GET", "/api/runs/" + other, headers=headers)[0], 404)
                self.assertEqual(self.request("POST", "/api/runs", {}, headers)[0], 409)

    def test_colab_add_worker_persists_and_usage_is_account_wide_cached(self):
        workers = ColabPool(self.root, initial_workers=2)
        self.addCleanup(workers.shutdown)
        proxy = create_server(self.service, port=0, web_root=self.web, token="secret-token",
                              colab_workers=workers)
        thread = threading.Thread(target=proxy.serve_forever, daemon=True)
        thread.start()
        self.port = proxy.server_address[1]
        try:
            self.assertEqual(self.request("POST", "/api/colab/workers", {"gpu":"T4"})[0], 400)
            self.assertEqual(self.request("POST", "/api/colab/workers", {}, {"X-Studio-Token": ""})[0], 401)
            status, data, _ = self.request("POST", "/api/colab/workers", {})
            self.assertEqual(status, 201)
            self.assertEqual(json.loads(data), {"id":"3"})
            listing = json.loads(self.request("GET", "/api/colab/workers")[1])
            self.assertTrue(listing["can_add"])
            self.assertEqual([worker["id"] for worker in listing["workers"]], ["1", "2", "3"])
            self.assertEqual(listing["workers"][-1]["phase"], "idle")
            restarted = ColabPool(self.root, initial_workers=2)
            self.addCleanup(restarted.shutdown)
            self.assertEqual(restarted.get("3").session, "microduck-studio-3")

            output = "Current balance: 1,200.00 compute units\nUsage rate: 2.40/hr\nActive assignments: 2\n"
            with patch.object(workers.get("1"), "_command", return_value=output) as cli:
                first = json.loads(self.request("GET", "/api/colab/usage")[1])
                other = json.loads(self.request("GET", "/api/colab/usage", headers={"X-Studio-Colab-Worker":"3"})[1])
                self.assertEqual(first, other)
                self.assertEqual(first["reading"]["balance"], 1200.00)
                self.assertAlmostEqual(first["reading"]["remaining_hours"], 1200.00 / 2.40)
                cli.assert_called_once()
        finally:
            proxy.shutdown()
            proxy.server_close()
            thread.join()

    def test_usage_zero_rate_has_no_duration_and_unknown_output_is_rejected(self):
        output = "Current balance: 1,200.00 compute units\nUsage rate: 0.00/hr\nActive assignments: 0\n"
        self.assertIsNone(parse_usage(output)["remaining_hours"])
        with self.assertRaises(ValueError):
            parse_usage("not authorized")

    def test_invalid_profile_returns_json_instead_of_dropped_connection(self):
        status, body, _ = self.request("POST", "/api/runs", {"profile": {"schema": "microduck-studio-duck-profile/v1", "duck": {"label": 10 ** 1000}}})
        self.assertEqual(status, 400)
        self.assertIn("error", json.loads(body))

    def test_non_loopback_requires_token(self):
        with self.assertRaises(StudioError):
            create_server(self.service, "0.0.0.0", 0, web_root=self.web, shared_root=self.shared)

    def test_safe_file_rejects_symlink_escape(self):
        (self.root / "outside.txt").write_text("private", encoding="utf-8")
        try:
            (self.web / "escape").symlink_to(self.root / "outside.txt")
        except OSError:
            self.skipTest("Symlink creation requires privilege on Windows")
        with self.assertRaises(StudioError):
            safe_file(self.web, "escape")


if __name__ == "__main__":
    unittest.main()
