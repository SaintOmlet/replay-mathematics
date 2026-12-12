"""Deployment guardrails and the real Render environment -> WSGI boot path.

render.yaml deliberately uses JSON syntax (a YAML subset), keeping these checks
dependency-free for the downloadable local trainer.
"""

import io
import json
import os
from pathlib import Path, PurePosixPath
import shlex
import tempfile
import unittest
from unittest.mock import patch

from backend.wsgi import create_app


ROOT = Path(__file__).resolve().parents[1]
BLUEPRINT = json.loads((ROOT / "render.yaml").read_text(encoding="utf-8"))


class HostingConfigTests(unittest.TestCase):
    def service(self):
        self.assertEqual(len(BLUEPRINT["services"]), 1)
        return BLUEPRINT["services"][0]

    def test_single_instance_preserves_sqlite_on_persistent_paid_storage(self):
        service = self.service()
        self.assertEqual(service["type"], "web")
        self.assertEqual(service["runtime"], "python")
        self.assertNotEqual(service["plan"], "free")
        self.assertEqual(service["numInstances"], 1)
        self.assertNotIn("scaling", service)
        env = {item["key"]: item["value"] for item in service["envVars"]}
        data_dir = PurePosixPath(env["REPLAY_DATA_DIR"])
        mount = PurePosixPath(service["disk"]["mountPath"])
        self.assertTrue(data_dir.is_absolute())
        self.assertTrue(data_dir.is_relative_to(mount))
        self.assertGreaterEqual(service["disk"]["sizeGB"], 1)
        self.assertEqual(service["autoDeployTrigger"], "off")
        self.assertEqual(BLUEPRINT["previews"]["generation"], "off")
        self.assertEqual(env["REPLAY_PROXY_TLS"], "1")
        self.assertEqual(env["REPLAY_DESMOS_PUBLIC_APPROVED"], "0")
        self.assertNotIn("GROQ_API_KEY", env)
        self.assertNotIn("REPLAY_DESMOS_API_KEY", env)
        self.assertRegex(env["PYTHON_VERSION"], r"^3\.13\.\d+$")

    def test_build_and_start_commands_reference_real_hosting_entrypoints(self):
        service = self.service()
        self.assertEqual(shlex.split(service["startCommand"]),
                         ["python", "-B", "-m", "backend.wsgi"])
        build = shlex.split(service["buildCommand"])
        self.assertEqual(build[:3], ["pip", "install", "-r"])
        requirements = ROOT / build[3]
        self.assertTrue(requirements.is_file())
        self.assertIn("waitress==3.0.2", requirements.read_text(encoding="utf-8"))
        self.assertEqual(service["healthCheckPath"], "/api/health")

    def test_provider_url_and_blueprint_environment_boot_real_application(self):
        service = self.service()
        env = {item["key"]: item["value"] for item in service["envVars"]}
        with tempfile.TemporaryDirectory() as directory:
            env.update(REPLAY_DATA_DIR=directory,
                       RENDER_EXTERNAL_URL="https://replay-test.onrender.com")
            with patch.dict(os.environ, env, clear=True):
                app = create_app()
            self.assertEqual(app.origin, env["RENDER_EXTERNAL_URL"])
            self.assertEqual(app.runtime.store.path.parent, Path(directory).resolve())
            self.assertFalse(app.runtime.coach_enabled)
            self.assertFalse(app.runtime.desmos_configuration["available"])
            response = {}
            def start_response(status, headers):
                response.update(status=status, headers=dict(headers))
            environ = {
                "REQUEST_METHOD": "GET",
                "PATH_INFO": service["healthCheckPath"],
                "HTTP_HOST": "replay-test.onrender.com",
                "wsgi.url_scheme": "https",
                "wsgi.input": io.BytesIO(),
            }
            body = b"".join(app(environ, start_response))
            self.assertEqual(response["status"], "200 OK")
            self.assertEqual(json.loads(body), {"status": "ok"})
            self.assertIn("Strict-Transport-Security", response["headers"])


if __name__ == "__main__":
    unittest.main()
