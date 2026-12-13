"""Build and verify the clean, reproducible Windows source distribution (stdlib only)."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import zipfile


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DESTINATION = Path("dist/Replay-Windows-stage5-20261209.zip")
MANIFEST = "RELEASE_MANIFEST.json"
ROOT_FILES = frozenset({"Start.bat", "Start-Pilot.bat", "README.md", "IMPLEMENTATION_STATUS.md",
                        "CONTINUATION_PLAN.md", ".gitignore", "render.yaml", "requirements-hosting.txt"})
SUFFIXES = {"backend": {".py"}, "frontend": {".js", ".css", ".html", ".svg"},
            "tests": {".py", ".js"}, "audit": {".py", ".md"}}
AUDIT_JSON = frozenset({"course-coverage.json", "REMAINING_ALGEBRA.json",
                        "REMAINING_GEOMETRY.json", "goal-action-review-20261212.json", "task-wording-review-20261213.json"})
VENDOR_FILES = frozenset("frontend/vendor/altcha/2.3.0/" + name for name in
                         ("altcha.js", "altcha.css", "worker.js", "ru.js", "LICENSE.txt", "manifest.json"))
REQUIRED = ROOT_FILES | frozenset({"backend/server.py", "backend/storage.py",
                                  "backend/curriculum.py", "frontend/index.html",
                                  "frontend/app.js", "frontend/styles.css"}) | VENDOR_FILES
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
EXCLUDED_DIRS = frozenset({"data", "dist", "output", "__pycache__", "node_modules"})
RESERVED = frozenset({"con", "prn", "aux", "nul"} |
                     {f"{prefix}{i}" for prefix in ("com", "lpt") for i in range(1, 10)})


class ReleaseError(ValueError):
    """A package or a selected source violates the release policy."""


def safe_name(name):
    """Reject paths that can escape or collide when extracted on Windows."""
    path = PurePosixPath(name)
    return (bool(path.parts) and str(path) == name and not path.is_absolute()
            and all(part not in {".", ".."} and part.rstrip(". ") == part
                    and not any(char in part for char in '\\:<>"|?*')
                    and not any(ord(char) < 32 for char in part)
                    and part.split(".")[0].casefold() not in RESERVED
                    for part in path.parts))


def permitted(name):
    if not safe_name(name):
        return False
    if name in ROOT_FILES or name in VENDOR_FILES:
        return True
    parts = PurePosixPath(name).parts
    if len(parts) < 2 or parts[0] not in SUFFIXES:
        return False
    if any(part.startswith(".") or part.casefold() in EXCLUDED_DIRS for part in parts):
        return False
    basename = parts[-1].casefold()
    if any(word in basename for word in ("secret", "credential", "api_key", "apikey")):
        return False
    return (PurePosixPath(name).suffix in SUFFIXES[parts[0]]
            or (len(parts) == 2 and parts[0] == "audit" and parts[1] in AUDIT_JSON))


def linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def collect_sources(root):
    root = Path(root).resolve()
    sources = {}
    for name in sorted(ROOT_FILES):
        path = root / name
        if path.is_file() and not linked(path):
            sources[name] = path
    for directory in sorted(SUFFIXES):
        start = root / directory
        if not start.is_dir() or linked(start):
            continue
        for current, directories, files in os.walk(start, followlinks=False):
            current = Path(current)
            directories[:] = sorted(name for name in directories
                                    if not name.startswith(".")
                                    and name.casefold() not in EXCLUDED_DIRS
                                    and not linked(current / name))
            for name in sorted(files):
                path = current / name
                relative = path.relative_to(root).as_posix()
                if permitted(relative) and not linked(path) and path.is_file():
                    sources[relative] = path
    missing = sorted(REQUIRED - sources.keys())
    if missing:
        raise ReleaseError("Missing required source files: " + ", ".join(missing))
    if len({name.casefold() for name in sources}) != len(sources):
        raise ReleaseError("Source paths collide on Windows")
    return dict(sorted(sources.items()))


def manifest_for(contents):
    return {"schema": 1, "files": [
        {"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        for name, data in sorted(contents.items())]}


def destination_path(root, destination):
    root = Path(root).resolve()
    path = Path(destination)
    if not path.is_absolute():
        path = root / path
    try:
        relative = path.absolute().relative_to(root)
        resolved = path.resolve()
        resolved.relative_to(root)
    except ValueError as error:
        raise ReleaseError("Destination must stay inside the workspace") from error
    if path.suffix.lower() != ".zip":
        raise ReleaseError("Destination must be a .zip file")
    cursor = root
    for part in relative.parts:
        if part in {".", ".."}:
            raise ReleaseError("Destination must use a normal workspace path")
        cursor = cursor / part
        if cursor.exists() and linked(cursor):
            raise ReleaseError("Destination cannot traverse a link or junction")
    return resolved


def build_release(root, destination):
    """Never replace a previous release; capture each included byte exactly once."""
    destination = destination_path(root, destination)
    sources = collect_sources(root)
    contents = {name: path.read_bytes() for name, path in sources.items()}
    contents[MANIFEST] = (json.dumps(manifest_for(contents), ensure_ascii=False,
                                     sort_keys=True, indent=2) + "\n").encode("utf-8")
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        stream = destination.open("xb")
    except FileExistsError as error:
        raise ReleaseError("Destination exists; choose a new ZIP name") from error
    try:
        with stream, zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
            for name, data in sorted(contents.items()):
                entry = zipfile.ZipInfo(name, FIXED_TIME)
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                entry.compress_type = zipfile.ZIP_STORED
                archive.writestr(entry, data)
        return verify_release(destination, root)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise


def verify_release(destination, source_root=None):
    """Validate CRC, safe allowlisted paths, manifest hashes and optional source parity."""
    try:
        with zipfile.ZipFile(destination) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            if names != sorted(names) or len({name.casefold() for name in names}) != len(names):
                raise ReleaseError("Archive paths must be sorted and unique on Windows")
            if MANIFEST not in names or not REQUIRED.issubset(names):
                raise ReleaseError("Archive is missing the manifest or required runtime files")
            for entry in entries:
                if (not safe_name(entry.filename)
                        or (entry.filename != MANIFEST and not permitted(entry.filename))
                        or entry.date_time != FIXED_TIME or entry.is_dir()
                        or stat.S_IFMT(entry.external_attr >> 16) != stat.S_IFREG):
                    raise ReleaseError("Invalid archive entry: " + entry.filename)
            bad_crc = archive.testzip()
            if bad_crc:
                raise ReleaseError("CRC failure: " + bad_crc)
            actual = {name: archive.read(name) for name in names if name != MANIFEST}
            manifest = json.loads(archive.read(MANIFEST))
            if manifest != manifest_for(actual):
                raise ReleaseError("SHA256 manifest does not match archive contents")
            if source_root is not None:
                expected = {name: path.read_bytes() for name, path in collect_sources(source_root).items()}
                if manifest != manifest_for(expected):
                    raise ReleaseError("Archive does not match the current workspace source")
    except (zipfile.BadZipFile, json.JSONDecodeError, UnicodeError) as error:
        raise ReleaseError("Invalid ZIP or manifest") from error
    return {"files": len(actual), "sha256": hashlib.sha256(Path(destination).read_bytes()).hexdigest(),
            "crc": "PASS", "manifest": "PASS"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, default=DEFAULT_DESTINATION,
                        help="New .zip path inside this workspace; existing files are never overwritten")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check source selection without writing a ZIP")
    mode.add_argument("--verify", action="store_true", help="Verify an existing ZIP against current source")
    args = parser.parse_args(argv)
    try:
        destination = destination_path(ROOT, args.destination)
        if args.check:
            result = {"files": len(collect_sources(ROOT)), "source": "PASS"}
        elif args.verify:
            result = verify_release(destination, ROOT)
        else:
            result = build_release(ROOT, destination)
        result["destination"] = destination.relative_to(ROOT).as_posix()
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ReleaseError, OSError) as error:
        # Avoid leaking a local absolute username/path in filesystem exception messages.
        message = str(error) if isinstance(error, ReleaseError) else type(error).__name__
        parser.exit(1, "Release failed: " + message + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
