"""Optional Desmos configuration and the actual local HTTP boundary."""

import contextlib
import http.client
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from backend import desmos
from backend.server import AppServer, SECURITY_POLICY
from backend.storage import StudyStore


TEST_KEY = "Replay_test_key-123"


class DesmosConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name)
        self.environment = patch.dict(os.environ, {"REPLAY_DESMOS_API_KEY": ""})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def write(self, value):
        (self.path / "desmos.json").write_text(json.dumps(value), encoding="utf-8")

    def test_absent_configuration_is_unavailable_without_key(self):
        self.assertEqual(desmos.configuration(self.path), {"available": False, "version": "v1.12"})

    def test_environment_precedes_file_and_uses_url_safe_token(self):
        self.write({"apiKey": "File_key"})
        with patch.dict(os.environ, {"REPLAY_DESMOS_API_KEY": TEST_KEY}):
            self.assertEqual(desmos.configuration(self.path),
                             {"available": True, "apiKey": TEST_KEY, "version": "v1.12"})

    def test_file_key_is_read_from_the_supplied_data_directory(self):
        self.write({"apiKey": TEST_KEY})
        self.assertEqual(desmos.configuration(self.path)["apiKey"], TEST_KEY)

    def test_invalid_explicit_environment_does_not_fall_back_to_file(self):
        self.write({"apiKey": TEST_KEY})
        with patch.dict(os.environ, {"REPLAY_DESMOS_API_KEY": "invalid&parameter=value"}):
            self.assertFalse(desmos.configuration(self.path)["available"])

    def test_invalid_key_types_lengths_and_characters_fail_closed(self):
        for value in (None, False, 1, [], {}, "", " ", "x" * 257, "abc\n", "a b",
                      "a+b", "a&b", "a/b", "a?b", "abc=", "ключ", "https://example.com"):
            with self.subTest(value_type=type(value).__name__):
                self.write({"apiKey": value})
                self.assertFalse(desmos.configuration(self.path)["available"])
        for value in ("x", "x" * 256, TEST_KEY):
            self.assertTrue(desmos.valid_key(value))

    def test_malformed_schema_duplicate_keys_and_non_utf8_are_unavailable(self):
        for raw in (b"{", b"[]", b"null", b'"key"', b"{}",
                    b'{"apiKey":"one","apiKey":"two"}',
                    b'{"apiKey":"one","extra":true}', b"\xff",
                    b"[" * 1100 + b"]" * 1100):
            with self.subTest(raw_length=len(raw)):
                (self.path / "desmos.json").write_bytes(raw)
                self.assertFalse(desmos.configuration(self.path)["available"])

    def test_oversized_or_unreadable_file_is_unavailable_and_logs_nothing(self):
        (self.path / "desmos.json").write_bytes(b" " * (desmos.MAX_CONFIG_BYTES + 1))
        self.assertFalse(desmos.configuration(self.path)["available"])
        self.write({"apiKey": TEST_KEY})
        output = io.StringIO()
        with patch.object(Path, "open", side_effect=PermissionError("private")), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            result = desmos.configuration(self.path)
        self.assertFalse(result["available"])
        self.assertEqual(output.getvalue(), "")


class DesmosHttpTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name)
        self.environment = patch.dict(os.environ, {"REPLAY_DESMOS_API_KEY": ""})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    @contextlib.contextmanager
    def server(self, key=None):
        if key is not None:
            (self.path / "desmos.json").write_text(json.dumps({"apiKey": key}), encoding="utf-8")
        with AppServer(("127.0.0.1", 0), StudyStore(self.path)) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                yield server
            finally:
                server.shutdown()
                worker.join(timeout=3)

    def call(self, server, method="GET", path="/api/integrations/desmos", headers=None, body=None):
        connection = http.client.HTTPConnection(*server.server_address, timeout=5)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_unconfigured_endpoint_and_csp_preserve_local_policy(self):
        with self.server() as server:
            status, headers, body = self.call(server)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body), {"available": False, "version": "v1.12"})
            self.assertEqual(headers["Content-Security-Policy"], SECURITY_POLICY)
            self.assertEqual(self.call(server, path="/")[1]["Content-Security-Policy"], SECURITY_POLICY)

    def test_configured_endpoint_csp_and_startup_snapshot(self):
        with self.server(TEST_KEY) as server:
            status, headers, body = self.call(server)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body), {"available": True, "version": "v1.12", "apiKey": TEST_KEY})
            policy = headers["Content-Security-Policy"]
            self.assertEqual(policy, SECURITY_POLICY + "; frame-src 'self'")
            self.assertIn("script-src 'self';", policy)
            self.assertNotIn(desmos.SCRIPT_URL, policy)
            self.assertNotIn("worker-src", policy)
            self.assertIn("connect-src 'self';", policy)
            self.assertIn("object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'", policy)
            self.assertNotIn(TEST_KEY, policy)
            self.assertNotIn("unsafe-eval", policy)
            (self.path / "desmos.json").unlink()
            self.assertEqual(json.loads(self.call(server)[2])["apiKey"], TEST_KEY)

    @contextlib.contextmanager
    def frame_assets(self):
        assets = self.path / "assets"
        assets.mkdir()
        (assets / "desmos-frame.html").write_text(
            '<!doctype html><script src="/desmos-frame.js"></script>', encoding="utf-8"
        )
        (assets / "desmos-frame.js").write_text("/* public frame bootstrap */", encoding="utf-8")
        with patch("backend.server.FRONTEND", assets):
            yield

    def test_frame_only_policy_and_public_boot_script_are_narrowly_scoped(self):
        with self.frame_assets(), self.server(TEST_KEY) as server:
            status, headers, body = self.call(server, path="/desmos-frame.html")
            self.assertEqual(status, 200)
            self.assertEqual(headers["Content-Security-Policy"], desmos.frame_security_policy())
            self.assertIn("sandbox allow-scripts;", headers["Content-Security-Policy"])
            self.assertNotIn("allow-same-origin", headers["Content-Security-Policy"])
            self.assertIn("connect-src 'none';", headers["Content-Security-Policy"])
            self.assertNotIn(TEST_KEY.encode(), body)
            status, boot_headers, boot_body = self.call(server, path="/desmos-frame.js")
            self.assertEqual(status, 200)
            self.assertEqual(boot_headers["Cross-Origin-Resource-Policy"], "cross-origin")
            self.assertNotIn("unsafe-eval", boot_headers["Content-Security-Policy"])
            self.assertNotIn(TEST_KEY.encode(), boot_body)
            self.assertEqual(headers["Cross-Origin-Resource-Policy"], "same-origin")
            for path in ("/desmos-frame%2ehtml", "/./desmos-frame.html"):
                status, alias_headers, _ = self.call(server, path=path)
                self.assertEqual(status, 200)
                self.assertNotIn("unsafe-eval", alias_headers["Content-Security-Policy"])
                self.assertIn("frame-ancestors 'none'", alias_headers["Content-Security-Policy"])
            _, alias_headers, _ = self.call(server, path="/desmos-frame%2ejs")
            self.assertEqual(alias_headers["Cross-Origin-Resource-Policy"], "same-origin")

    def test_frame_head_preserves_sandbox_and_length_without_body(self):
        with self.frame_assets(), self.server(TEST_KEY) as server:
            _, get_headers, get_body = self.call(server, path="/desmos-frame.html")
            status, headers, body = self.call(server, method="HEAD", path="/desmos-frame.html")
            self.assertEqual(status, 200)
            self.assertEqual(body, b"")
            self.assertEqual(headers["Content-Length"], str(len(get_body)))
            self.assertEqual(headers["Content-Security-Policy"], get_headers["Content-Security-Policy"])

    def test_unconfigured_frame_is_not_embeddable_and_does_not_relax_script_policy(self):
        with self.frame_assets(), self.server() as server:
            for path in ("/desmos-frame.html", "/desmos-frame.js"):
                status, headers, body = self.call(server, path=path)
                self.assertEqual(status, 200)
                self.assertEqual(headers["Content-Security-Policy"], SECURITY_POLICY)
                self.assertEqual(headers["Cross-Origin-Resource-Policy"], "same-origin")
                self.assertNotIn(TEST_KEY.encode(), body)

    def test_invalid_file_does_not_relax_csp(self):
        with self.server("bad&query=value") as server:
            _, headers, body = self.call(server)
            self.assertFalse(json.loads(body)["available"])
            self.assertEqual(headers["Content-Security-Policy"], SECURITY_POLICY)

    def test_head_has_get_length_but_no_body_and_no_key_header(self):
        with self.server(TEST_KEY) as server:
            _, get_headers, get_body = self.call(server)
            status, headers, body = self.call(server, method="HEAD")
            self.assertEqual(status, 200)
            self.assertEqual(body, b"")
            self.assertEqual(headers["Content-Length"], str(len(get_body)))
            self.assertEqual(headers["Content-Security-Policy"], get_headers["Content-Security-Policy"])
            self.assertNotIn(TEST_KEY, json.dumps(headers))

    def test_key_only_appears_at_exact_endpoint_not_catalog_or_private_assets(self):
        with self.server(TEST_KEY) as server:
            for path, expected in (("/api/catalog", 200), ("/api/health", 200),
                                   ("/api/integrations/desmos/", 404),
                                   ("/api/integrations/desmos-extra", 404),
                                   ("/desmos.json", 404), ("/data/desmos.json", 404)):
                with self.subTest(path=path):
                    status, _, body = self.call(server, path=path)
                    self.assertEqual(status, expected)
                    self.assertNotIn(TEST_KEY.encode(), body)
            status, _, body = self.call(server, method="POST", headers={"Content-Type": "application/json"}, body="{}")
            self.assertEqual(status, 404)
            self.assertNotIn(TEST_KEY.encode(), body)

    def test_foreign_host_or_origin_cannot_receive_configuration(self):
        with self.server(TEST_KEY) as server:
            for headers in ({"Host": "attacker.example"}, {"Origin": "https://attacker.example"},
                            {"Origin": "null"}):
                status, _, body = self.call(server, headers=headers)
                self.assertEqual(status, 403)
                self.assertNotIn(TEST_KEY.encode(), body)
            origin = "http://127.0.0.1:" + str(server.server_address[1])
            self.assertEqual(self.call(server, headers={"Origin": origin})[0], 200)


if __name__ == "__main__":
    unittest.main()
