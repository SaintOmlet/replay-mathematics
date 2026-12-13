"""Clean Windows packaging, tamper detection and startup from an extracted ZIP."""

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from audit import build_windows as release


class WindowsReleaseTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        for name in release.REQUIRED:
            self.write(name, "source: " + name)
        self.write("backend/module.py", "VALUE = 1\n")
        self.write("frontend/widget.js", "'use strict';\n")
        self.write("tests/test_example.py", "pass\n")
        self.write("audit/course-coverage.json", "{}\n")
        self.write("audit/existing.md", "Existing report\n")

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def archive(self, name="output/candidate.zip"):
        path = self.root / name
        release.build_release(self.root, path)
        return path

    def rewrite(self, source, replacement=None, extra=None, drop=None):
        target = self.root / "output/tampered.zip"
        with zipfile.ZipFile(source) as original, zipfile.ZipFile(target, "w") as changed:
            entries = {entry.filename: (entry, original.read(entry.filename))
                       for entry in original.infolist() if entry.filename != drop}
            if replacement:
                name, data = replacement
                entries[name] = (entries[name][0], data)
            if extra:
                entry = zipfile.ZipInfo(extra, release.FIXED_TIME)
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                entries[extra] = (entry, b"unwanted")
            for _, (entry, data) in sorted(entries.items()):
                changed.writestr(entry, data)
        return target

    def test_allowlist_excludes_local_data_secrets_caches_and_other_payloads(self):
        excluded = ["data/study.sqlite3", "data/desmos.json", "dist/old.zip", "output/log.txt",
                    ".git/config", ".env", ".env.local", "backend/.env", "backend/.private/key.py",
                    "backend/__pycache__/module.pyc", "backend/data/local.py",
                    "backend/credentials.py", "backend/api_key.py", "frontend/secret.js",
                    "frontend/node_modules/dependency.js", "audit/credentials.json",
                    "audit/custom.json", "frontend/config.json", "backend/config.toml",
                    "tests/local.sqlite3", "unexpected.py"]
        for name in excluded:
            self.write(name, "DO_NOT_DISTRIBUTE")
        names = release.collect_sources(self.root)
        self.assertTrue(set(excluded).isdisjoint(names))
        self.assertIn("audit/course-coverage.json", names)
        self.assertIn(".gitignore", names)
        with zipfile.ZipFile(self.archive()) as archive:
            self.assertTrue(set(excluded).isdisjoint(archive.namelist()))
            self.assertIsNone(archive.testzip())
            manifest = json.loads(archive.read(release.MANIFEST))
            self.assertTrue(all(release.safe_name(row["path"]) for row in manifest["files"]))
            self.assertNotIn(str(self.root), json.dumps(manifest))

    def test_altcha_release_keeps_license_manifest_and_external_worker(self):
        unexpected = "frontend/vendor/altcha/2.3.0/local-config.json"
        self.write(unexpected, "not public")
        with zipfile.ZipFile(self.archive()) as archive:
            self.assertTrue(release.VENDOR_FILES.issubset(archive.namelist()))
            self.assertNotIn(unexpected, archive.namelist())
            for name in release.VENDOR_FILES:
                self.assertEqual(archive.read(name), (self.root / name).read_bytes())

    def test_bytes_are_identical_despite_source_mtimes_and_previous_archives(self):
        first = self.archive("output/first.zip")
        for path in release.collect_sources(self.root).values():
            os.utime(path, (1700000000, 1800000000))
        second = self.archive("dist/second.zip")
        self.assertEqual(first.read_bytes(), second.read_bytes())
        with zipfile.ZipFile(first) as archive:
            self.assertEqual(archive.namelist(), sorted(archive.namelist()))
            self.assertTrue(all(entry.date_time == release.FIXED_TIME for entry in archive.infolist()))

    def test_existing_release_cannot_be_overwritten(self):
        path = self.archive()
        previous = path.read_bytes()
        with self.assertRaisesRegex(release.ReleaseError, "exists"):
            release.build_release(self.root, path)
        self.assertEqual(previous, path.read_bytes())

    def test_missing_runtime_file_prevents_build(self):
        (self.root / "frontend/app.js").unlink()
        with self.assertRaisesRegex(release.ReleaseError, "frontend/app.js"):
            self.archive()
        self.assertFalse((self.root / "output/candidate.zip").exists())

    def test_destination_cannot_escape_workspace(self):
        for name in ("../outside.zip", self.root.parent / "outside.zip", "output/file.txt"):
            with self.subTest(name=str(name)), self.assertRaises(release.ReleaseError):
                release.build_release(self.root, name)

    def test_source_link_is_not_read_or_included(self):
        candidate = self.write("backend/link.py", "not read")
        original = release.linked
        with patch.object(release, "linked", side_effect=lambda path: path == candidate or original(path)):
            self.assertNotIn("backend/link.py", release.collect_sources(self.root))

    def test_real_symlinks_and_directory_links_are_skipped_when_supported(self):
        file_link = self.root / "backend/linked.py"
        directory_link = self.root / "backend/linked_directory"
        try:
            file_link.symlink_to(self.root / "backend/module.py")
            directory_link.symlink_to(self.root / "tests", target_is_directory=True)
        except OSError:
            self.skipTest("OS does not permit creating test symlinks")
        names = release.collect_sources(self.root)
        self.assertNotIn("backend/linked.py", names)
        self.assertFalse(any(name.startswith("backend/linked_directory/") for name in names))

    def test_windows_unsafe_paths_are_rejected(self):
        for name in ("", ".", "../Start.bat", "/Start.bat", "C:/private/key.py",
                     "backend\\evil.py", "backend/../evil.py", "backend//evil.py",
                     "backend/NUL.py", "backend/nul.PY", "backend/a.py ",
                     "backend/a.py:stream", "backend/evil\n.py"):
            with self.subTest(name=name):
                self.assertFalse(release.safe_name(name))

    def test_sha256_detects_tampering_even_with_valid_zip_crc(self):
        changed = self.rewrite(self.archive(), replacement=("backend/module.py", b"VALUE = 2\n"))
        with self.assertRaisesRegex(release.ReleaseError, "manifest"):
            release.verify_release(changed)

    def test_verify_detects_stale_sources(self):
        path = self.archive()
        self.write("backend/module.py", "VALUE = 2\n")
        self.assertEqual(release.verify_release(path)["manifest"], "PASS")
        with self.assertRaisesRegex(release.ReleaseError, "workspace"):
            release.verify_release(path, self.root)

    def test_verify_rejects_forbidden_payload_and_missing_manifest(self):
        archive = self.archive()
        for name in ("data/study.sqlite3", "../escape.py", "backend/credentials.py"):
            changed = self.rewrite(archive, extra=name)
            with self.subTest(name=name), self.assertRaises(release.ReleaseError):
                release.verify_release(changed)
        changed = self.rewrite(archive, drop=release.MANIFEST)
        with self.assertRaisesRegex(release.ReleaseError, "missing"):
            release.verify_release(changed)

    def test_verify_rejects_windows_case_collisions_and_symlink_entries(self):
        archive = self.archive()
        changed = self.rewrite(archive, extra="frontend/APP.js")
        with self.assertRaisesRegex(release.ReleaseError, "unique"):
            release.verify_release(changed)
        target = self.root / "output/linked.zip"
        with zipfile.ZipFile(archive) as original, zipfile.ZipFile(target, "w") as modified:
            for entry in original.infolist():
                if entry.filename == "backend/module.py":
                    entry.external_attr = (stat.S_IFLNK | 0o777) << 16
                modified.writestr(entry, original.read(entry.filename))
        with self.assertRaisesRegex(release.ReleaseError, "Invalid archive entry"):
            release.verify_release(target)

    def test_crc_corruption_is_rejected(self):
        path = self.archive()
        contents = bytearray(path.read_bytes())
        with zipfile.ZipFile(path) as archive:
            entry = archive.getinfo("backend/module.py")
            offset = entry.header_offset
            length = int.from_bytes(contents[offset + 26:offset + 28], "little")
            extra = int.from_bytes(contents[offset + 28:offset + 30], "little")
            contents[offset + 30 + length + extra] ^= 1
        path.write_bytes(contents)
        with self.assertRaises(release.ReleaseError):
            release.verify_release(path)

    def test_check_cli_writes_nothing_and_verify_cli_checks_workspace(self):
        with patch.object(release, "ROOT", self.root), patch("builtins.print") as output:
            self.assertEqual(release.main(["--check"]), 0)
            self.assertEqual(json.loads(output.call_args.args[0])["source"], "PASS")
            self.assertFalse((self.root / "dist").exists())
            self.archive()
            self.assertEqual(release.main(["--verify", "--destination", "output/candidate.zip"]), 0)


class ExtractedRuntimeTests(unittest.TestCase):
    def test_real_sources_run_offline_from_extracted_archive_with_fresh_database(self):
        # The fixture archive is outside dist and is deleted with the temporary folder.
        (release.ROOT / "output").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=release.ROOT / "output") as folder:
            folder = Path(folder)
            archive_path = folder / "candidate.zip"
            release.build_release(release.ROOT, archive_path)
            extracted = folder / "extracted"
            with zipfile.ZipFile(archive_path) as archive:
                archive.extractall(extracted)
            self.assertFalse((extracted / "data").exists())
            self.assertEqual({p.name for p in (release.ROOT / "backend").glob("*.py")},
                             {p.name for p in (extracted / "backend").glob("*.py")})
            script = '''
import http.client, json, pathlib, re, threading
from backend.server import AppServer
from backend.storage import StudyStore
server = AppServer(("127.0.0.1", 0), StudyStore("data"))
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
try:
    client = http.client.HTTPConnection(*server.server_address, timeout=10)
    def get(path):
        client.request("GET", path)
        response = client.getresponse()
        body = response.read()
        assert response.status == 200, (path, response.status)
        return body
    assert json.loads(get("/api/health"))["status"] == "ok"
    assert json.loads(get("/api/identity")) == {"mode": "local"}
    assert json.loads(get("/api/catalog"))["topics"]
    page = get("/").decode("utf-8")
    for asset in re.findall(r'(?:src|href)="([^"#?]+)"', page):
        if not asset.startswith(("http:", "https:", "data:")):
            get("/" + asset.lstrip("/"))
    assert pathlib.Path("data/study.sqlite3").is_file()
    print("EXTRACTED_RUNTIME_PASS")
finally:
    client.close()
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)
'''
            environment = dict(os.environ, GROQ_API_KEY="", REPLAY_DESMOS_API_KEY="",
                               PYTHONDONTWRITEBYTECODE="1", PYTHONPATH="")
            result = subprocess.run([sys.executable, "-B", "-c", script], cwd=extracted,
                                    env=environment, capture_output=True, text=True, timeout=45)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("EXTRACTED_RUNTIME_PASS", result.stdout)


if __name__ == "__main__":
    unittest.main()
