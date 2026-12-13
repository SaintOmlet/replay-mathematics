"""Bounded pilot capacity probes. All writes use disposable local databases.

Public mode is separately opt-in, read-only, paced, allowlisted and stops early.
It is a small availability sample, not a denial-of-service or saturation test.
"""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import inspect
import json
import math
from pathlib import Path
import platform
import socketserver
import statistics
import sys
import tempfile
import textwrap
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
import uuid
from wsgiref.simple_server import make_server, WSGIServer, WSGIRequestHandler

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.accounts import Accounts
from backend.curriculum import generate
from backend.identity import BrowserIdentities
from backend.storage import SCHEMA_VERSION, StudyStore
from backend.wsgi import ReplayApplication, create_app

PUBLIC_ORIGIN = "https://saintomlet.pythonanywhere.com"
PUBLIC_PATHS = frozenset({"/api/auth/me", "/api/health"})
MAX_PUBLIC_REQUESTS, MAX_PUBLIC_CONCURRENCY = 120, 8


def _integer(node):
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        return _integer(node.left) * _integer(node.right)
    raise ValueError("Expected an integer or integer multiplication")


def _keyword(source, constructor, keyword):
    for node in ast.walk(ast.parse(textwrap.dedent(source))):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == constructor:
            for option in node.keywords:
                if option.arg == keyword:
                    return _integer(option.value)
    raise ValueError(f"Missing {constructor} {keyword} source evidence")


def configured_limits():
    return {
        "registered_accounts": inspect.signature(Accounts).parameters["max_accounts"].default,
        "guest_browser_profiles_separate_pool": _keyword(inspect.getsource(ReplayApplication), "BrowserIdentities", "max_profiles"),
        "database_bytes": _keyword(inspect.getsource(create_app), "StudyStore", "max_bytes"),
        "schema_version": SCHEMA_VERSION,
        "note": "Guest profiles and registered accounts are distinct limits, not a shared minimum. Limits are application configuration, not measured server throughput.",
    }


def disk_bytes(store):
    with store.transaction(write=False) as connection:
        pages = connection.execute("PRAGMA page_count").fetchone()[0]
        page_size = connection.execute("PRAGMA page_size").fetchone()[0]
        free = connection.execute("PRAGMA freelist_count").fetchone()[0]
    return {"database_file_bytes": store.path.stat().st_size, "allocated_page_bytes": pages * page_size,
            "unused_allocated_page_bytes": free * page_size}


def _finished_session(store, count=5):
    # Obtain actual session/outcome JSON through real generation and grading.
    state = store.start({"mode": "practice", "topics": ["linear"], "count": count})
    session_id = state["id"]
    for index in range(count):
        with store.transaction(write=False) as connection:
            body = json.loads(connection.execute("SELECT body FROM sessions WHERE id=?", (session_id,)).fetchone()[0])
        topic, seed = body["questions"][index]
        answer = generate(topic, seed)["answer"]
        state = store.access(session_id, "answer", {"index": index, "answer": str(answer)})
        state = store.access(session_id, "next", {"index": index})
    with store.transaction(write=False) as connection:
        return json.loads(connection.execute("SELECT body FROM sessions WHERE id=?", (session_id,)).fetchone()[0])


def _synthetic_account_rows(template, count, now):
    # Credential strings have the real encoded hash/recovery lengths, but these
    # rows do not represent independent expensive password hashes or real people.
    for index in range(count):
        owner = f"{index + 1:032x}"
        yield (owner, f"capacity_student_{index:05d}", template[2], template[3], now, now)


def _fill_accounts(store, template, count):
    now = store.clock()
    rows = list(_synthetic_account_rows(template, count, now))
    with store.transaction() as connection:
        connection.executemany("INSERT INTO accounts(id,username,password_hash,recovery_hash,created_at,password_changed_at) VALUES (?,?,?,?,?,?)", rows)
        connection.executemany("INSERT INTO auth_sessions(token_hash,account_id,created_at,expires_at) VALUES (?,?,?,?)",
                               ((hashlib.sha256(row[0].encode()).hexdigest(), row[0], now, now + 30 * 86400) for row in rows))


def measure_storage(account_counts=(30, 100, 1000, 10000), histories=((30, 10), (30, 100), (100, 10), (100, 100))):
    limits = configured_limits()
    with tempfile.TemporaryDirectory(prefix="replay-capacity-") as temporary:
        base = Path(temporary)
        model = StudyStore(base / "model", max_bytes=limits["database_bytes"])
        account, _, _ = Accounts(model).register("capacity_template", "Capacity example only 2026")
        with model.transaction(write=False) as connection:
            template = connection.execute("SELECT id,username,password_hash,recovery_hash,created_at,password_changed_at FROM accounts WHERE id=?", (account["id"],)).fetchone()
        sample = _finished_session(model.for_owner(account["id"]))
        empty = StudyStore(base / "empty", max_bytes=limits["database_bytes"])
        base_bytes = disk_bytes(empty)["database_file_bytes"]
        measurements = []
        for count in account_counts:
            store = StudyStore(base / f"accounts-{count}", max_bytes=limits["database_bytes"])
            _fill_accounts(store, template, count)
            size = disk_bytes(store)
            measurements.append({"accounts": count, "login_sessions_per_account": 1, **size,
                                 "incremental_bytes_per_account": round((size["database_file_bytes"] - base_bytes) / count, 2)})
        activity = []
        for count, sessions in histories:
            store = StudyStore(base / f"activity-{count}-{sessions}", max_bytes=limits["database_bytes"])
            _fill_accounts(store, template, count)
            before = disk_bytes(store)["database_file_bytes"]
            with store.transaction() as connection:
                for index in range(count):
                    owner = f"{index + 1:032x}"
                    for _ in range(sessions):
                        row = dict(sample, id=uuid.uuid4().hex)
                        connection.execute("INSERT INTO sessions(id,body,owner_id) VALUES (?,?,?)",
                                           (row["id"], json.dumps(row, ensure_ascii=False), owner))
            size = disk_bytes(store)
            activity.append({"accounts": count, "saved_sessions_per_account": sessions,
                             "questions_per_session": 5, "outcomes_per_session": 5, **size,
                             "bytes_per_saved_session_incremental": round((size["database_file_bytes"] - before) / (count * sessions), 2)})
        account_cost = measurements[-1]["incremental_bytes_per_account"]
        sample_cost = max(row["bytes_per_saved_session_incremental"] for row in activity) if activity else None
        projections = []
        if sample_cost and account_cost > 0:
            for sessions in (0, 10, 100, 500):
                storage_count = max(0, math.floor((limits["database_bytes"] - base_bytes) / (account_cost + sample_cost * sessions)))
                projections.append({"saved_5_question_sessions_each": sessions, "storage_only_account_estimate": storage_count,
                                    "after_registered_account_ceiling": min(limits["registered_accounts"], storage_count)})
        return {"configured_limits": limits, "empty_database_bytes": base_bytes,
                "real_registrations_hashed": 1, "encoded_password_hash_characters": len(template[2]),
                "account_measurements": measurements, "activity_measurements": activity, "projections": projections,
                "method": "One real registration and one real graded five-question linear-equation session provide schema and payload shapes. Other account/history rows are explicitly synthetic SQL copies in fresh disposable databases.",
                "limitations": "Estimates depend on session length, answer length, saved histories, authentication/security tables, active login sessions, SQLite page layout, backups, and free host disk use. No personal or hosted database is opened; no production capacity guarantee."}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, newurl):
        return None


def _one_request(url, headers=None, data=None, timeout=5):
    begin = time.perf_counter()
    status, error, size = 0, None, 0
    try:
        request = Request(url, data=data, headers=headers or {}, method="POST" if data is not None else "GET")
        with build_opener(_NoRedirect).open(request, timeout=timeout) as response:
            status = response.status
            size = len(response.read(1024 * 1024 + 1))
            if size > 1024 * 1024:
                error = "response exceeded 1MiB measurement bound"
    except HTTPError as exception:
        status = exception.code
        exception.close()
    except (URLError, TimeoutError, OSError) as exception:
        error = type(exception).__name__
    return {"status": status, "seconds": time.perf_counter() - begin, "bytes": size, "error": error}


def _percentile(values, fraction):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * fraction) - 1)] if ordered else 0


def _summarize(results, elapsed, concurrency):
    timings = [row["seconds"] for row in results]
    codes = {str(code): sum(row["status"] == code for row in results) for code in sorted({row["status"] for row in results})}
    return {"requested_concurrency": concurrency, "requests_completed": len(results), "elapsed_seconds": round(elapsed, 4),
            "completed_requests_per_second": round(len(results) / elapsed, 3) if elapsed else 0,
            "median_seconds": round(statistics.median(timings), 4) if timings else 0,
            "p95_seconds": round(_percentile(timings, .95), 4), "max_seconds": round(max(timings, default=0), 4),
            "status_counts": codes, "transport_errors": sum(bool(row["error"]) for row in results)}


def _unsafe_sample(result):
    return result["error"] or result["status"] < 200 or result["status"] >= 300


def public_probe(origin, *, confirmed=False, path="/api/auth/me", levels=(1, 2, 4, 8), per_level=12):
    if not confirmed:
        raise ValueError("Public requests require explicit --confirm-bounded-probe")
    if origin != PUBLIC_ORIGIN or path not in PUBLIC_PATHS:
        raise ValueError("Only the exact pilot HTTPS origin and read-only allowlisted paths are supported")
    if not levels or any(type(value) is not int or not 1 <= value <= MAX_PUBLIC_CONCURRENCY for value in levels):
        raise ValueError("Public concurrency must be 1..8")
    if type(per_level) is not int or per_level < 1 or len(levels) * per_level > MAX_PUBLIC_REQUESTS:
        raise ValueError("Public request budget must be between 1 and 120 total")
    # Global and per-worker pacing both apply, independently of concurrency.
    stop = threading.Event()
    lock, last_start = threading.Lock(), [0.0]
    results, stop_reason = [], None

    def run():
        if stop.is_set():
            return None
        with lock:
            delay = max(0, last_start[0] + .25 - time.monotonic())
            if stop.wait(delay):
                return None
            if stop.is_set():
                return None
            last_start[0] = time.monotonic()
        result = _one_request(origin + path, {"User-Agent": "Replay-Bounded-Pilot-Check/1.0"})
        if _unsafe_sample(result) or result["seconds"] > 2:
            stop.set()
        # Never start a second request from this worker within 0.25 seconds.
        stop.wait(max(0, .25 - result["seconds"]))
        return result

    for concurrency in levels:
        stage, started = [], time.perf_counter()
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [executor.submit(run) for _ in range(per_level)]
            for future in as_completed(futures):
                value = future.result()
                if value is not None:
                    stage.append(value)
        summary = _summarize(stage, time.perf_counter() - started, concurrency)
        results.append(summary)
        if stop.is_set() or summary["p95_seconds"] > 2:
            stop_reason = "stopped at first transport/HTTP error, 429, 5xx, or response slower than 2 seconds"
            break
    return {"origin": origin, "path": path, "stages": results, "stop_reason": stop_reason,
            "request_cap": MAX_PUBLIC_REQUESTS, "concurrency_cap": 8, "request_starts_per_second_cap": 4,
            "method": "Read-only bounded availability sample. A concurrency setting is an upper bound on in-flight requests, not measured simultaneous server execution.",
            "physical_saturation_tested": False, "sustainable_throughput_established": False}


class _QuietHandler(WSGIRequestHandler):
    def log_message(self, *arguments):
        pass


class _SingleWorker(WSGIServer):
    request_queue_size = 128


class _ThreadedWorker(socketserver.ThreadingMixIn, _SingleWorker):
    daemon_threads = True


def local_load(levels=(1, 2, 4, 8, 16, 30, 60), minimum_requests=24, modes=("single", "threaded")):
    if not levels or any(type(number) is not int or not 1 <= number <= 60 for number in levels):
        raise ValueError("Local concurrency must be between 1 and 60")
    if not 1 <= minimum_requests <= 60 or any(mode not in {"single", "threaded"} for mode in modes):
        raise ValueError("Invalid bounded local profile")
    reports = []
    for mode in modes:
        with tempfile.TemporaryDirectory(prefix="replay-load-") as temporary:
            store = StudyStore(temporary, max_bytes=configured_limits()["database_bytes"])
            # Cookies are synthetic anonymous identities issued using the app's
            # actual identity implementation. No password hashing in this load.
            cookies = []
            for _ in range(30):
                owner, cookie = BrowserIdentities(store).issue(name="replay_preview", secure=False)
                cookies.append(cookie.split(";", 1)[0])
                store.for_owner(owner).complete_lesson("linear")
            server = make_server("127.0.0.1", 0, None, server_class=_SingleWorker if mode == "single" else _ThreadedWorker,
                                 handler_class=_QuietHandler)
            origin = f"http://127.0.0.1:{server.server_port}"
            server.set_app(ReplayApplication(store, origin, allow_http_loopback=True))
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            stages = []
            try:
                for operation in ("progress_read", "lesson_write"):
                    for concurrency in levels:
                        count = max(minimum_requests, concurrency)
                        start = time.perf_counter()
                        def request(index):
                            headers = {"Cookie": cookies[index % len(cookies)], "Origin": origin, "Content-Type": "application/json"}
                            path = "/api/progress" if operation == "progress_read" else "/api/lessons/linear/complete"
                            return _one_request(origin + path, headers, None if operation == "progress_read" else b"{}")
                        with ThreadPoolExecutor(max_workers=concurrency) as executor:
                            rows = list(executor.map(request, range(count)))
                        stages.append({"operation": operation, **_summarize(rows, time.perf_counter() - start, concurrency)})
                        if any(_unsafe_sample(row) for row in rows):
                            break
            finally:
                server.shutdown()
                server.server_close()
                worker.join(timeout=5)
            reports.append({"server_model": mode, "server_threads": "one" if mode == "single" else "one per connection",
                            "listen_queue": 128, "temporary_guest_profiles": 30, "stages": stages})
    return {"machine": {"system": platform.system(), "python": platform.python_version()}, "runs": reports,
            "limitations": "Local loopback reference only. Not PythonAnywhere hardware, disk filesystem, network, worker queue, or a sustainable production limit. Writes are idempotent lesson completion using 30 isolated guest profiles; reads are their short progress histories. Authentication scrypt and full exercise generation are not part of these stages.",
            "physical_saturation_tested": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--storage", action="store_true")
    parser.add_argument("--local-load", action="store_true")
    parser.add_argument("--public", metavar="ORIGIN")
    parser.add_argument("--confirm-bounded-probe", action="store_true")
    parser.add_argument("--public-per-level", type=int, default=12)
    arguments = parser.parse_args()
    if not any((arguments.storage, arguments.local_load, arguments.public)):
        parser.error("Choose --storage, --local-load, or explicit --public")
    result = {"measured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if arguments.storage:
        result["storage"] = measure_storage()
    if arguments.local_load:
        result["local_load"] = local_load()
    if arguments.public:
        result["public"] = public_probe(arguments.public, confirmed=arguments.confirm_bounded_probe, per_level=arguments.public_per_level)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(arguments.output), "sections": list(result)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
