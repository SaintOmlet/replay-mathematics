"""Backup/restore tests use only disposable fixtures, never the user's data."""

from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from backend.backup import BackupError, copy_database


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.source = self.database("study.sqlite3")

    def database(self, name, version=1):
        path = self.root / name
        with closing(sqlite3.connect(path)) as connection:
            connection.executescript("""
                CREATE TABLE sessions (ordinal INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL, body TEXT NOT NULL);
                CREATE TABLE completed_lessons (topic_id TEXT PRIMARY KEY, completed_at TEXT NOT NULL);
                INSERT INTO sessions(id,body) VALUES ('fixture-session','{"revision":1}');
                INSERT INTO completed_lessons VALUES ('linear','2026-12-10T00:00:00+00:00');
            """)
            if version == 2:
                connection.execute("ALTER TABLE sessions ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'local'")
                connection.executescript("""
                    ALTER TABLE completed_lessons RENAME TO completed_lessons_legacy;
                    CREATE TABLE completed_lessons (owner_id TEXT NOT NULL, topic_id TEXT NOT NULL, completed_at TEXT NOT NULL, PRIMARY KEY(owner_id, topic_id));
                    INSERT INTO completed_lessons SELECT 'local',topic_id,completed_at FROM completed_lessons_legacy;
                    DROP TABLE completed_lessons_legacy;
                    CREATE TABLE browser_identities (token_hash TEXT PRIMARY KEY NOT NULL, owner_id TEXT UNIQUE NOT NULL, created_at REAL NOT NULL, expires_at REAL NOT NULL);
                    INSERT INTO browser_identities VALUES ('fixture-hash','fixture-user',1,100);
                """)
            connection.execute("PRAGMA user_version=" + str(version))
            connection.commit()
        return path

    def content(self, path):
        with closing(sqlite3.connect(path)) as connection:
            return {table: connection.execute("SELECT * FROM " + table).fetchall() for table in
                    ("sessions", "completed_lessons")}

    def hash(self, path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def test_backup_and_restore_preserve_history_and_source_bytes(self):
        before = self.hash(self.source)
        backup, restored = self.root / "snapshot.sqlite3", self.root / "restored.sqlite3"
        result = copy_database(self.source, backup)
        self.assertEqual(result["schemaVersion"], 1)
        self.assertEqual(result["integrity"], "ok")
        self.assertEqual(result["sha256"], self.hash(backup))
        self.assertEqual(result["sizeBytes"], backup.stat().st_size)
        copy_database(backup, restored)
        self.assertEqual(self.content(self.source), self.content(restored))
        self.assertEqual(self.hash(self.source), before)
        if os.name != "nt":
            self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        self.assertEqual(list(self.root.glob(".replay-snapshot-*")), [])

    def test_schema_two_identity_records_are_preserved(self):
        source = self.database("hosted.sqlite3", 2)
        result = copy_database(source, self.root / "hosted-backup.sqlite3")
        self.assertEqual(result["schemaVersion"], 2)
        with closing(sqlite3.connect(self.root / "hosted-backup.sqlite3")) as connection:
            self.assertEqual(connection.execute("SELECT * FROM browser_identities").fetchall(), [("fixture-hash", "fixture-user", 1.0, 100.0)])

    def test_schema_two_without_owner_column_cannot_be_restored(self):
        source = self.database("broken-hosted.sqlite3", 2)
        with closing(sqlite3.connect(source)) as connection:
            connection.executescript("""
                ALTER TABLE sessions RENAME TO old_sessions;
                CREATE TABLE sessions (ordinal INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL, body TEXT NOT NULL);
                INSERT INTO sessions SELECT ordinal,id,body FROM old_sessions;
                DROP TABLE old_sessions;
            """)
        with self.assertRaisesRegex(BackupError, "incomplete"):
            copy_database(source, self.root / "broken-restored.sqlite3")
        self.assertFalse((self.root / "broken-restored.sqlite3").exists())

    def test_actual_hosted_store_owner_history_survives_round_trip(self):
        from backend.storage import StudyStore
        store = StudyStore(self.root / "application-source")
        owner_id = "a" * 32
        owner = store.for_owner(owner_id)
        state = owner.start({"mode": "practice", "topics": ["linear"], "count": 1})
        owner.complete_lesson("linear")
        before = self.hash(store.path)
        snapshot = self.root / "application-snapshot.sqlite3"
        copy_database(store.path, snapshot)
        restored_dir = self.root / "application-restored"
        restored_dir.mkdir()
        copy_database(snapshot, restored_dir / "study.sqlite3")
        restored = StudyStore(restored_dir)
        self.assertEqual(restored.for_owner(owner_id).access(state["id"])["id"], state["id"])
        self.assertTrue(restored.for_owner(owner_id).get_lesson("linear")["completed"])
        self.assertFalse(restored.get_lesson("linear")["completed"])
        self.assertEqual(self.hash(store.path), before)

    def test_existing_destination_and_same_source_are_never_overwritten(self):
        target = self.root / "exists.sqlite3"
        target.write_bytes(b"preserve me")
        for destination in (target, self.source):
            before = destination.read_bytes()
            with self.assertRaisesRegex(BackupError, "already exists"):
                copy_database(self.source, destination)
            self.assertEqual(destination.read_bytes(), before)

    def test_destination_race_keeps_the_newly_created_file(self):
        target = self.root / "race.sqlite3"
        link = os.link

        def raced(source, destination):
            Path(destination).write_bytes(b"someone else's file")
            link(source, destination)

        with patch("backend.backup.os.link", side_effect=raced):
            with self.assertRaisesRegex(BackupError, "already exists"):
                copy_database(self.source, target)
        self.assertEqual(target.read_bytes(), b"someone else's file")
        self.assertEqual(list(self.root.glob(".replay-snapshot-*")), [])

    def test_bad_missing_and_incomplete_databases_are_rejected(self):
        invalid = self.root / "invalid.sqlite3"
        invalid.write_bytes(b"This is not SQLite")
        empty = self.root / "empty.sqlite3"
        sqlite3.connect(empty).close()
        incomplete = self.root / "incomplete.sqlite3"
        with closing(sqlite3.connect(incomplete)) as connection:
            connection.execute("PRAGMA user_version=1")
            connection.execute("CREATE TABLE sessions (id TEXT)")
        future = self.database("future.sqlite3", 99)
        for source in (invalid, empty, incomplete, future, self.root / "absent.sqlite3", self.root):
            target = self.root / "must-not-exist.sqlite3"
            with self.subTest(source=source.name), self.assertRaises(BackupError):
                copy_database(source, target)
            self.assertFalse(target.exists())

    def test_failed_publish_cleans_private_temporary_database(self):
        target = self.root / "unavailable.sqlite3"
        with patch("backend.backup.os.link", side_effect=OSError("hard links unavailable")):
            with self.assertRaisesRegex(BackupError, "safely create"):
                copy_database(self.source, target)
        self.assertFalse(target.exists())
        self.assertEqual(list(self.root.glob(".replay-snapshot-*")), [])

    def test_backup_deadline_cleans_partial_output_without_mutating_source(self):
        target = self.root / "timed-out.sqlite3"
        before = self.hash(self.source)
        with patch("backend.backup.time.monotonic", side_effect=[100.0, 131.0]):
            with self.assertRaisesRegex(BackupError, "timed out"):
                copy_database(self.source, target, timeout=30)
        self.assertFalse(target.exists())
        self.assertEqual(self.hash(self.source), before)
        self.assertEqual(list(self.root.glob(".replay-snapshot-*")), [])

    def test_invalid_paths_and_timeout_do_not_create_output(self):
        for destination in (self.root / "missing" / "new.sqlite3", self.root / ".." / "new.sqlite3"):
            with self.assertRaises(BackupError):
                copy_database(self.source, destination)
        for timeout in (0, -1, True, float("nan"), 3601):
            with self.assertRaises(BackupError):
                copy_database(self.source, self.root / "new.sqlite3", timeout=timeout)

    def test_symbolic_link_sources_or_parent_directories_are_rejected(self):
        source_link = self.root / "source-link.sqlite3"
        directory_link = self.root / "directory-link"
        try:
            source_link.symlink_to(self.source)
            directory_link.symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("This environment does not permit symbolic links")
        for source, target in ((source_link, self.root / "new.sqlite3"), (self.source, directory_link / "new.sqlite3")):
            with self.assertRaisesRegex(BackupError, "Symbolic links"):
                copy_database(source, target)
        self.assertFalse((self.root / "new.sqlite3").exists())

    def test_backup_is_consistent_while_a_transaction_is_uncommitted(self):
        # An active WAL writer is held open while the backup reads the previous
        # committed state; an ordinary file copy could miss WAL-only records.
        writer = sqlite3.connect(self.source)
        self.addCleanup(writer.close)
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("INSERT INTO sessions(id,body) VALUES ('committed','{\"revision\":2}')")
        writer.commit()
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("INSERT INTO sessions(id,body) VALUES ('uncommitted','{}')")
        target = self.root / "live.sqlite3"
        error = []

        def snapshot():
            try:
                copy_database(self.source, target, timeout=2)
            except Exception as exc:
                error.append(exc)

        worker = threading.Thread(target=snapshot)
        worker.start()
        worker.join(timeout=5)
        writer.rollback()
        worker.join(timeout=5)
        self.assertFalse(worker.is_alive())
        self.assertFalse(error)
        ids = [row[1] for row in self.content(target)["sessions"]]
        self.assertEqual(ids, ["fixture-session", "committed"])
        self.assertEqual(self.content(self.source), self.content(target))

    def test_cli_backup_restore_and_safe_error_output(self):
        backup, restored = self.root / "cli-backup.sqlite3", self.root / "cli-restored.sqlite3"
        for operation, source, target in (("--backup", self.source, backup), ("--restore", backup, restored)):
            result = subprocess.run([sys.executable, "-X", "utf8", "-B", "-m", "backend.backup", operation,
                                     "--source", str(source), "--destination", str(target)], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["operation"], operation[2:])
            self.assertNotIn(str(self.root), result.stdout)
        result = subprocess.run([sys.executable, "-X", "utf8", "-B", "-m", "backend.backup", "--restore",
                                 "--source", str(backup), "--destination", str(restored)], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 1)
        self.assertIn("already exists", result.stderr)
        self.assertNotIn(str(self.root), result.stderr)


if __name__ == "__main__":
    unittest.main()
