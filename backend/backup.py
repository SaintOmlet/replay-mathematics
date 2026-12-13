"""Consistent Replay SQLite snapshots; restore always creates a new database.

The caller selects explicit paths. No user database is opened by importing this
module. Keep snapshots private: they contain study history and hosted identity
records, so they must never be included in a source release or served.
"""

import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import tempfile
import time


class BackupError(ValueError):
    """A snapshot cannot be made or safely published."""


def _plain_path(value, *, source):
    path = Path(value).expanduser()
    if ".." in path.parts:
        raise BackupError("Use an explicit path without parent traversal.")
    path = Path(os.path.abspath(path))
    for entry in (path, *path.parents):
        try:
            info = entry.lstat()
        except FileNotFoundError:
            if entry == path and not source:
                continue
            raise BackupError("The source or destination directory does not exist.") from None
        except OSError:
            raise BackupError("Could not inspect the source or destination path.") from None
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise BackupError("Symbolic links and directory junctions are not accepted.")
        if entry == path:
            if not source:
                raise BackupError("The destination already exists; select a new file.")
            if not stat.S_ISREG(info.st_mode):
                raise BackupError("The source must be a regular SQLite file.")
        elif not stat.S_ISDIR(info.st_mode):
            raise BackupError("A parent path is not a directory.")
    return path


def _validate(connection):
    if connection.execute("PRAGMA integrity_check(10)").fetchall() != [("ok",)]:
        raise BackupError("SQLite integrity check failed.")
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    if version not in (1, 2, 3, 4):
        raise BackupError("Only Replay database schema versions 1, 2, 3 and 4 are supported.")
    expected = {"sessions": {"ordinal", "id", "body"}, "completed_lessons": {"topic_id", "completed_at"}}
    if version >= 2:
        expected["sessions"].add("owner_id")
        expected["completed_lessons"].add("owner_id")
        expected["browser_identities"] = {"token_hash", "owner_id", "created_at", "expires_at"}
    if version >= 3:
        expected["accounts"] = {"id", "username", "password_hash", "recovery_hash", "created_at", "password_changed_at"}
        expected["auth_sessions"] = {"token_hash", "account_id", "created_at", "expires_at"}
    if version >= 4:
        expected["auth_failures"] = {"account_key", "failures", "window_start", "blocked_until", "updated_at"}
        expected["antibot_challenges"] = {"challenge", "salt", "action", "expires_at", "max_number"}
        expected["security_settings"] = {"name", "value"}
    tables = dict(connection.execute("SELECT name, type FROM sqlite_master"))
    if any(tables.get(table) != "table" for table in expected):
        raise BackupError("The file is not a Replay study database.")
    for table, required in expected.items():
        columns = list(connection.execute("PRAGMA table_info(" + table + ")"))
        if not required.issubset({row[1] for row in columns}):
            raise BackupError("The Replay database schema is incomplete.")
        if version >= 2 and table in ("completed_lessons", "browser_identities", "accounts", "auth_sessions"):
            primary_key = [row[1] for row in sorted(columns, key=lambda row: row[5]) if row[5]]
            required_key = (["owner_id", "topic_id"] if table == "completed_lessons" else
                            ["id"] if table == "accounts" else ["token_hash"])
            if primary_key != required_key:
                raise BackupError("The Replay database ownership schema is incomplete.")
        if version >= 4 and table in ("auth_failures", "antibot_challenges", "security_settings"):
            primary_key = [row[1] for row in sorted(columns, key=lambda row: row[5]) if row[5]]
            if primary_key != [{"auth_failures": "account_key", "antibot_challenges": "challenge",
                                "security_settings": "name"}[table]]:
                raise BackupError("The Replay security schema is incomplete.")
    return version


def copy_database(source, destination, *, timeout=30.0):
    """Copy a committed, consistent snapshot and atomically publish a new file.

    Works with an active SQLite writer through the SQLite backup API. Existing
    destinations are never replaced, including a file created during the copy.
    A failed copy leaves the source and any destination supplied by others alone.
    """
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not 0 < timeout <= 3600:
        raise BackupError("Backup timeout must be between 0 and 3600 seconds.")
    source = _plain_path(source, source=True)
    destination = _plain_path(destination, source=False)
    temporary = None
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=min(timeout, 5))) as original:
            _validate(original)
            descriptor, name = tempfile.mkstemp(prefix=".replay-snapshot-", suffix=".sqlite3", dir=destination.parent)
            temporary = Path(name)
            os.close(descriptor)
            os.chmod(temporary, stat.S_IRUSR | stat.S_IWUSR)
            deadline = time.monotonic() + timeout

            def progress(_status, _remaining, _total):
                if time.monotonic() > deadline:
                    raise BackupError("Backup timed out; retry when database writes are quieter.")

            with closing(sqlite3.connect(temporary)) as target:
                original.backup(target, pages=128, progress=progress, sleep=0.05)
                version = _validate(target)
            # Windows FlushFileBuffers requires a writable file descriptor.
            with temporary.open("r+b") as stream:
                os.fsync(stream.fileno())
                digest = _sha256(stream)
            # Hard-link publication is atomic and fails when destination exists.
            # There is deliberately no rename/replace fallback that could erase it.
            os.link(temporary, destination)
            return {"schemaVersion": version, "sizeBytes": destination.stat().st_size, "sha256": digest, "integrity": "ok"}
    except BackupError:
        raise
    except FileExistsError:
        raise BackupError("The destination already exists; select a new file.") from None
    except sqlite3.Error:
        raise BackupError("Could not read a valid Replay SQLite database or create its snapshot.") from None
    except OSError:
        raise BackupError("Could not safely create the snapshot; check path, permissions and hard-link support.") from None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _sha256(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--backup", action="store_true", help="Create a consistent snapshot of a study database")
    mode.add_argument("--restore", action="store_true", help="Validate a snapshot and restore to a new database path")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True, help="New file in an existing directory; never overwritten")
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args(argv)
    try:
        result = copy_database(args.source, args.destination, timeout=args.timeout)
    except BackupError as error:
        parser.exit(1, "Snapshot failed: " + str(error) + "\n")
    print(json.dumps({"operation": "restore" if args.restore else "backup", **result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
