"""Generate and grade practice sessions using a local SQLite database."""

import json
import math
import random
import re
import sqlite3
import time
import uuid
import threading
from collections import OrderedDict
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .curriculum import LEVELS, TOPICS, TOPIC_BY_ID, VARIANTS_PER_FAMILY, difficulty, generate, lesson, public_topics, supports_seed
from .progress import latest_answers, summarize
from . import grading
from .diagnostics import explain, graph_description


TEST_SECONDS = 240
SCHEMA_VERSION = 4
TEST_DURATIONS = {60, 120, TEST_SECONDS, 360}


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def parse_answer(raw):
    try:
        return grading.parse_number(raw)
    except grading.AnswerError as error:
        raise ApiError(400, str(error)) from None


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class StudyStore:
    def __init__(self, data_dir, clock=time.time, max_bytes=None):
        data_dir = Path(data_dir)
        data_dir.mkdir(parents=True, exist_ok=True)
        self.path = data_dir / "study.sqlite3"
        self.clock = clock
        if max_bytes is not None and (type(max_bytes) is not int or max_bytes < 65536):
            raise ValueError("Storage limit must be at least 65536 bytes")
        self.max_bytes = max_bytes
        self.owner_id = "local"
        self._progress_cache = None
        self._cache_lock = threading.RLock()
        self._owners = OrderedDict()
        with self.transaction() as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise RuntimeError("Эта база создана более новой версией Replay.")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    ordinal INTEGER PRIMARY KEY AUTOINCREMENT,
                    id TEXT UNIQUE NOT NULL,
                    body TEXT NOT NULL
                )
                """
            )
            columns = {row[1] for row in conn.execute("PRAGMA table_info(sessions)")}
            if "owner_id" not in columns:
                conn.execute("ALTER TABLE sessions ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'local'")
            conn.execute("CREATE INDEX IF NOT EXISTS sessions_owner_order ON sessions(owner_id, ordinal)")
            conn.execute("""CREATE TABLE IF NOT EXISTS completed_lessons (
                topic_id TEXT PRIMARY KEY NOT NULL, completed_at TEXT NOT NULL)""")
            columns = {row[1] for row in conn.execute("PRAGMA table_info(completed_lessons)")}
            if "owner_id" not in columns:
                conn.execute("ALTER TABLE completed_lessons RENAME TO completed_lessons_legacy")
                conn.execute("""CREATE TABLE completed_lessons (
                    owner_id TEXT NOT NULL, topic_id TEXT NOT NULL, completed_at TEXT NOT NULL,
                    PRIMARY KEY(owner_id, topic_id))""")
                conn.execute("""INSERT INTO completed_lessons(owner_id,topic_id,completed_at)
                    SELECT 'local',topic_id,completed_at FROM completed_lessons_legacy""")
                conn.execute("DROP TABLE completed_lessons_legacy")
            conn.execute("""CREATE TABLE IF NOT EXISTS browser_identities (
                token_hash TEXT PRIMARY KEY NOT NULL, owner_id TEXT UNIQUE NOT NULL,
                created_at REAL NOT NULL, expires_at REAL NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS accounts (
                id TEXT PRIMARY KEY NOT NULL, username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL, recovery_hash TEXT NOT NULL,
                created_at REAL NOT NULL, password_changed_at REAL NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS auth_sessions (
                token_hash TEXT PRIMARY KEY NOT NULL, account_id TEXT NOT NULL,
                created_at REAL NOT NULL, expires_at REAL NOT NULL,
                FOREIGN KEY(account_id) REFERENCES accounts(id))""")
            conn.execute("CREATE INDEX IF NOT EXISTS auth_sessions_account ON auth_sessions(account_id, created_at)")
            conn.execute("""CREATE TABLE IF NOT EXISTS auth_failures (
                account_key TEXT PRIMARY KEY NOT NULL, failures INTEGER NOT NULL,
                window_start REAL NOT NULL, blocked_until REAL NOT NULL, updated_at REAL NOT NULL)""")
            conn.execute("CREATE INDEX IF NOT EXISTS auth_failures_age ON auth_failures(updated_at)")
            conn.execute("""CREATE TABLE IF NOT EXISTS antibot_challenges (
                challenge TEXT PRIMARY KEY NOT NULL, salt TEXT UNIQUE NOT NULL, action TEXT NOT NULL,
                expires_at REAL NOT NULL, max_number INTEGER NOT NULL)""")
            conn.execute("CREATE INDEX IF NOT EXISTS antibot_expiry ON antibot_challenges(expires_at)")
            conn.execute("""CREATE TABLE IF NOT EXISTS security_settings (
                name TEXT PRIMARY KEY NOT NULL, value BLOB NOT NULL)""")
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def for_owner(self, owner_id):
        """An owner is supplied by the authenticated transport, never a payload."""
        if not isinstance(owner_id, str) or not re.fullmatch(r"[a-f0-9]{32}", owner_id):
            raise ValueError("Invalid browser identity")
        with self._cache_lock:
            if owner_id not in self._owners:
                scoped = object.__new__(StudyStore)
                scoped.path, scoped.clock, scoped.owner_id = self.path, self.clock, owner_id
                scoped.max_bytes = self.max_bytes
                scoped._progress_cache = None
                scoped._cache_lock = threading.RLock()
                self._owners[owner_id] = scoped
                if len(self._owners) > 128:
                    self._owners.popitem(last=False)
            self._owners.move_to_end(owner_id)
            return self._owners[owner_id]

    @contextmanager
    def transaction(self, write=True):
        conn = sqlite3.connect(self.path, timeout=10)
        try:
            if write and self.max_bytes is not None:
                page_size = conn.execute("PRAGMA page_size").fetchone()[0]
                pages = self.max_bytes // page_size
                if conn.execute("PRAGMA page_count").fetchone()[0] > pages:
                    raise ApiError(507, "Хранилище сервиса заполнено. Новые записи временно недоступны.")
                conn.execute("PRAGMA max_page_count = " + str(pages))
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.commit()
        except sqlite3.OperationalError as error:
            conn.rollback()
            if "database or disk is full" in str(error).lower():
                raise ApiError(507, "Хранилище сервиса заполнено. Новые записи временно недоступны.") from None
            if "database is locked" in str(error).lower():
                raise ApiError(503, "История сейчас сохраняется. Повтори действие немного позже.") from None
            raise
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def load_all(conn, owner_id="local"):
        if "owner_id" not in {row[1] for row in conn.execute("PRAGMA table_info(sessions)")}:
            # Read-only backups of pre-migration local databases remain readable.
            # They never acquire a hosted owner implicitly.
            return [json.loads(row[0]) for row in conn.execute("SELECT body FROM sessions ORDER BY ordinal DESC")] if owner_id == "local" else []
        rows = conn.execute("SELECT body FROM sessions WHERE owner_id = ? ORDER BY ordinal DESC", (owner_id,))
        return [json.loads(row[0]) for row in rows]

    def save(self, conn, session):
        conn.execute(
            """INSERT INTO sessions (id, body, owner_id) VALUES (?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET body = excluded.body
               WHERE sessions.owner_id = excluded.owner_id""",
            (session["id"], json.dumps(session, ensure_ascii=False), self.owner_id),
        )
        with self._cache_lock:
            self._progress_cache = None

    @staticmethod
    def catalog():
        return {"topics": public_topics(), "questionCount": sum(t["variants"] for t in TOPICS)}

    def get_lesson(self, topic_id):
        if topic_id not in TOPIC_BY_ID:
            raise ApiError(404, "Тема не найдена.")
        with self.transaction(write=False) as conn:
            row = conn.execute("SELECT completed_at FROM completed_lessons WHERE topic_id = ? AND owner_id = ?", (topic_id, self.owner_id)).fetchone()
        return {**lesson(topic_id), "completed": row is not None}

    def complete_lesson(self, topic_id):
        if topic_id not in TOPIC_BY_ID:
            raise ApiError(404, "Тема не найдена.")
        with self.transaction() as conn:
            conn.execute("INSERT OR IGNORE INTO completed_lessons(owner_id,topic_id,completed_at) VALUES (?, ?, ?)", (self.owner_id, topic_id, timestamp()))
            with self._cache_lock:
                self._progress_cache = None
        return {"completed": True}

    def start(self, payload):
        mode = payload.get("mode")
        lang = payload.get("lang", "ru")
        topics = payload.get("topics", [])
        count = payload.get("count")
        level = payload.get("difficulty", "mixed")
        time_limit = payload.get("secondsPerQuestion", TEST_SECONDS) if mode == "test" else None
        replay = payload.get("reviewStrategy", "fresh")
        source = payload.get("sourceSessionId")
        problem_id = payload.get("problemId")
        if mode not in ("practice", "test", "review") or lang not in ("ru", "en"):
            raise ApiError(400, "Выбери режим и язык заданий.")
        if type(count) is not int or not 1 <= count <= 40:
            raise ApiError(400, "В тренировке может быть от 1 до 40 задач.")
        if level not in ("mixed", *LEVELS):
            raise ApiError(400, "Выбери допустимый уровень сложности.")
        if time_limit is not None and (type(time_limit) is not int or time_limit not in TEST_DURATIONS):
            raise ApiError(400, "Выбери допустимый лимит времени.")
        if replay not in ("fresh", "exact") or (mode != "review" and replay == "exact"):
            raise ApiError(400, "Выбери допустимый режим повторения.")
        if source is not None and (not isinstance(source, str) or mode != "review"):
            raise ApiError(400, "Не удалось определить исходную сессию.")
        fixed_question = None
        if problem_id is not None:
            match = re.fullmatch(r"([a-z0-9-]+):([0-9]{1,10})", problem_id) if isinstance(problem_id, str) else None
            if mode != "practice" or not match:
                raise ApiError(400, "Введи код задачи в формате тема:номер, например linear:130.")
            fixed_topic, variant = match[1], int(match[2])
            topic = TOPIC_BY_ID.get(fixed_topic)
            if not supports_seed(fixed_topic, variant) or (lang == "en" and not topic["satReady"]):
                raise ApiError(404, "Задача с таким кодом не найдена.")
            fixed_question = [fixed_topic, variant]
        if not isinstance(topics, list) or any(
            not isinstance(topic, str) or topic not in TOPIC_BY_ID for topic in topics
        ):
            raise ApiError(400, "Выбрана неизвестная тема.")
        topics = list(dict.fromkeys(topics))
        if lang == "en" and any(not TOPIC_BY_ID[topic]["satReady"] for topic in topics):
            raise ApiError(400, "В SAT Math доступны только англоязычные темы.")
        with self.transaction() as conn:
            history = self.load_all(conn, self.owner_id)
            if self.owner_id != "local" and (len(history) >= 500 or sum(not row["finishedAt"] for row in history) >= 10):
                raise ApiError(429, "Заверши текущие занятия. Лимит профиля: 10 незавершённых и 500 сохранённых сессий.")
            attempted, missed = self.performance(history)
            selected_history = history
            if source:
                selected_history = [item for item in history if item["id"] == source and item["finishedAt"]]
                if not selected_history:
                    raise ApiError(404, "Завершённая сессия не найдена.")
                _, missed = self.performance(selected_history)
            if fixed_question:
                questions = [fixed_question]
            elif replay == "exact":
                outcomes = latest_answers(selected_history)
                questions = [
                    list(question) for question, outcome in outcomes.items()
                    if not outcome["correct"]
                    and (not topics or question[0] in topics)
                    and (lang == "ru" or TOPIC_BY_ID[question[0]]["satReady"])
                    and (level == "mixed" or difficulty(*question) == level)
                ][:count]
                if not questions:
                    raise ApiError(400, "Ошибок для повторения пока нет.")
            elif mode == "review":
                missed_order = sorted(missed, key=lambda key: missed[key], reverse=True)
                topics = [key for key in missed_order if (not topics or key in topics)
                          and (lang == "ru" or TOPIC_BY_ID[key]["satReady"])]
                if not topics:
                    raise ApiError(400, "В выбранных темах пока нет ошибок для повторения.")
            elif not topics:
                raise ApiError(400, "Выбери хотя бы одну тему.")
            if replay != "exact" and not fixed_question:
                reserved = {tuple(question) for item in history[:3] for question in item["questions"]}
                questions = self.select_questions(topics, attempted | reserved, count, level)
            now = self.clock()
            session = {
                "id": uuid.uuid4().hex,
                "mode": mode,
                "lang": lang,
                "index": 0,
                "questions": questions,
                "outcomes": {},
                "hintCount": 0,
                "assistanceVersion": 1,
                "coachUsed": False,
                "priorExposure": [tuple(question) in attempted for question in questions],
                "recordedDifficulties": [difficulty(*question) for question in questions],
                "difficulty": level,
                "secondsPerQuestion": time_limit,
                "questionStartedAt": now,
                "deadline": now + time_limit if time_limit is not None else None,
                "finishedAt": None,
            }
            self.save(conn, session)
            return self.state(session, now)

    @staticmethod
    def performance(history):
        outcomes = latest_answers(history)
        missed = {}
        for (topic, _), result in outcomes.items():
            if not result["correct"]:
                missed[topic] = missed.get(topic, 0) + 1
        return set(outcomes), missed

    @staticmethod
    def select_questions(topics, attempted, count, level="mixed"):
        pools = {}
        for topic in topics:
            groups = []
            for first in range(0, TOPIC_BY_ID[topic]["variants"], VARIANTS_PER_FAMILY):
                if level != "mixed" and difficulty(topic, first) != level:
                    continue
                values = list(range(first, first + VARIANTS_PER_FAMILY))
                random.shuffle(values)
                values.sort(key=lambda variant: (topic, variant) not in attempted)
                groups.append(values)
            random.shuffle(groups)
            pools[topic] = groups
        topics = list(topics)
        random.shuffle(topics)
        selected = []
        while len(selected) < count:
            cycle = [
                (topic, pool) for topic in topics for pool in pools[topic] if pool
            ]
            if not cycle:
                raise ApiError(400, "Недостаточно задач для выбранных настроек.")
            unseen = [(topic, pool) for topic, pool in cycle if (topic, pool[-1]) not in attempted]
            candidates = unseen or cycle
            # Take one distinct topic per turn before using another family from it.
            seen_topics = set()
            for topic, pool in candidates:
                if topic in seen_topics:
                    continue
                seen_topics.add(topic)
                selected.append([topic, pool.pop()])
                pools[topic].remove(pool)
                if pool:
                    pools[topic].append(pool)
                if len(selected) == count:
                    break
        return selected

    def progress(self):
        signature = (self.path.stat().st_mtime_ns, self.path.stat().st_size)
        with self._cache_lock:
            cached = self._progress_cache
        if cached is not None and cached[0] == signature:
            # Return a fresh JSON tree so callers cannot mutate the cache.
            report = json.loads(cached[1])
        else:
            report = None
        if report is None:
            with closing(sqlite3.connect(self.path)) as conn:
                conn.execute("BEGIN")
                history = self.load_all(conn, self.owner_id)
                completed = {row[0] for row in conn.execute("SELECT topic_id FROM completed_lessons WHERE owner_id = ?", (self.owner_id,))}
                report = summarize(history, completed)
                with self._cache_lock:
                    if signature == (self.path.stat().st_mtime_ns, self.path.stat().st_size):
                        self._progress_cache = (signature, json.dumps(report, ensure_ascii=False))
        now = self.clock()
        for active in report.get("activeSessions", []):
            deadline = active.pop("deadline", None)
            active["remainingSeconds"] = max(0, math.ceil(deadline - now)) if deadline is not None else None
            active["expired"] = deadline is not None and now >= deadline
        report["active"] = next(iter(report.get("activeSessions", [])), None)
        return report

    def access(self, session_id, action=None, payload=None):
        with self.transaction(write=action is not None) as conn:
            row = conn.execute("SELECT body FROM sessions WHERE id = ? AND owner_id = ?", (session_id, self.owner_id)).fetchone()
            if row is None:
                raise ApiError(404, "Тренировка не найдена.")
            session = json.loads(row[0])
            now = self.clock()
            # Reads, including HEAD, never expire or save the session.
            current_request = action == "finish" or (
                payload is not None and type(payload.get("index")) is int
                and payload["index"] == session["index"]
            )
            changed = self.expire(session, now) if action and current_request else False
            if action and not session["finishedAt"]:
                if action == "finish":
                    self.finish(session, now, early=True)
                    changed = True
                else:
                    index = payload.get("index")
                    if type(index) is not int:
                        raise ApiError(400, "Не указан номер задачи.")
                    if session["index"] == index and action != "expire":
                        self.apply(session, action, payload, now)
                        changed = True
            if changed:
                self.save(conn, session)
            return self.state(session, now)

    def expire(self, session, now):
        if session["deadline"] is None or now < session["deadline"]:
            return False
        self.record(session, None, False, session["deadline"], timed_out=True)
        session["lastNotice"] = f"Время на задачу {session['index'] + 1} истекло. Ответ не был отправлен."
        self.advance(session, now)
        return True

    def apply(self, session, action, payload, now):
        _, question = self.get_question(session)
        index = str(session["index"])
        outcome = session["outcomes"].get(index)
        if action == "answer" and outcome is None:
            raw = payload.get("answer")
            try:
                if question.get("response"):
                    correct = grading.structured_matches(raw, question["response"], question["answer"])
                elif session["lang"] == "en" and not self.multiple_choice(session, question):
                    correct = grading.sat_matches(raw, question["answer"])
                else:
                    correct = self.matches(parse_answer(raw), question["answer"])
            except grading.AnswerError as error:
                raise ApiError(400, str(error)) from None
            self.record(session, raw, correct, now)
            if session["mode"] == "test":
                self.advance(session, now)
        elif action == "hint" and session["mode"] != "test" and outcome is None:
            session["hintCount"] = min(session["hintCount"] + 1, len(question["hints"]))
        elif action == "next" and session["mode"] != "test" and outcome is not None:
            self.advance(session, now)

    def coach_context(self, session_id, index):
        with self.transaction() as conn:
            row = conn.execute("SELECT body FROM sessions WHERE id = ? AND owner_id = ?", (session_id, self.owner_id)).fetchone()
            if row is None:
                raise ApiError(404, "Тренировка не найдена.")
            session = json.loads(row[0])
            if session["mode"] == "test":
                raise ApiError(403, "ИИ-наставник доступен в обучении и разборе.")
            if type(index) is not int or session["finishedAt"] or index != session["index"]:
                raise ApiError(409, "Задача уже сменилась. Открой текущую задачу.")
            topic, question = self.get_question(session)
            session["coachUsed"] = True
            self.save(conn, session)
            return {
                "topic": topic["title"],
                "problem": question["prompt"],
                "verifiedHints": question["hints"],
            }

    @staticmethod
    def matches(value, target):
        return grading.number_matches(value, target)

    @staticmethod
    def record(session, raw, correct, now, timed_out=False):
        started = session.get("questionStartedAt")
        session["outcomes"][str(session["index"])] = {
            "correct": correct,
            "submitted": raw.strip() if raw and raw.strip() else None,
            "timedOut": timed_out,
            "seconds": max(0, math.floor(now - started)) if started is not None else None,
            "recordedAt": now,
            "assistance": ("assisted" if session["hintCount"] or session.get("coachUsed")
                or session.get("priorExposure", [False] * len(session["questions"]))[session["index"]] else "independent")
                if session.get("assistanceVersion") == 1 else "unknown",
        }

    @staticmethod
    def finish(session, now, early=False):
        timed = [item["seconds"] for item in session["outcomes"].values() if item.get("seconds") is not None]
        started = session.get("questionStartedAt")
        if early and started is not None and str(session["index"]) not in session["outcomes"]:
            timed.append(max(0, math.floor(now - started)))
        session["elapsedSeconds"] = sum(timed) if timed else None
        session["finishedAt"] = timestamp()
        session["deadline"] = None

    def advance(self, session, now):
        session["index"] += 1
        session["hintCount"] = 0
        session["coachUsed"] = False
        if session["index"] == len(session["questions"]):
            self.finish(session, now)
        else:
            session["questionStartedAt"] = now
            duration = session.get("secondsPerQuestion", TEST_SECONDS if session["mode"] == "test" else None)
            session["deadline"] = now + duration if duration is not None else None

    @staticmethod
    def get_question(session, index=None):
        index = session["index"] if index is None else index
        topic_id, variant = session["questions"][index]
        question = generate(topic_id, variant, session["lang"])
        if session.get("recordedDifficulties"):
            question["difficulty"] = session["recordedDifficulties"][index]
        return TOPIC_BY_ID[topic_id], question

    @staticmethod
    def feedback(question, outcome):
        result = {
            **outcome,
            "assistance": outcome.get("assistance", "unknown"),
            "answer": str(grading.rational(question["answer"]))
                if question.get("response", {}).get("kind") == "fraction" else question["answer"],
            "solution": question["solution"],
        }
        result["diagnostic"] = explain(question, outcome)
        response = question.get("response", {})
        if response.get('kind')=='pitot_converse_proof':
            from .pitot_converse_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='compass_division_program':
            from .compass_division_program import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='vector_authored_proof':
            from .vector_authored_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='congruence_foundations':
            from .triangle_congruence_foundations_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='regular_polygon_proof':
            from .regular_polygon_proof_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='polygon_angle_proof':
            from .polygon_angle_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='circle_theorem':
            from .circle_theorems_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='compass_construction':
            from .compass_construction import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='area_dissection':
            from .area_dissection_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='center_concurrency':
            from .center_concurrency_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='circle_derivation':
            from .circle_derivation_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='proportional_certificate':
            from .proportional_certificates import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='triangle_model':
            from .triangle_model_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='figure_motion':
            from .figure_motion_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind') in ('perpendicular_certificate','perpendicular_construction'):
            from .perpendicular_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='locus_certificate':
            from .locus_certificates import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='induction_extended':
            from .induction_extended import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='vector_proof':
            from .vector_proof import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='polygon_draw':
            from .polygon_draw_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='layoff_construction':
            from .layoff_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='triangle_centers':
            from .triangle_centers_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='circle_region':
            from .circle_regions_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='incidence_construction':
            from .incidence_stage4 import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='geometry_proof':
            from .geometry_proof import describe
            result['answerDisplay']=describe(outcome.get('submitted') if outcome.get('correct') is True else question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='triangle_solver':
            from .triangle_solver_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='implicit_line':
            from .implicit_line import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='trig_identity':
            from .trig_identities import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='trig_derivation':
            from .trig_identities_proofs import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='triangle_metrics':
            from .triangle_circle_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='trig_properties':
            from .trig_properties_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='regular_polygon':
            from .regular_polygon_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='unit_circle':
            from .unit_circle_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='right_triangle':
            from .right_triangle_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='triangle_similarity':
            from .triangle_similarity_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='plane_region':
            from .plane_regions_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='vector_geometry':
            from .vector_geometry_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='calculator':
            from .scientific_calculator import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='triangle_construction':
            from .triangle_constructions import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='text_model':
            from .model_answers import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='geometry_counterexample':
            from .geometry_concepts_stage4 import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='induction':
            from .function_answers import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind')=='observations':
            from .statistics_stage4 import describe,correct_description
            result['answerDisplay']=correct_description(outcome.get('submitted'),response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind') == 'symmetry':
            from .polygon_symmetry import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get('kind') == 'algebra':
            from .algebra_answers import describe
            result['answerDisplay']=describe(question['answer'],response)
            result['submittedDisplay']=describe(outcome.get('submitted'),response)
        if response.get("kind") == "function":
            from .function_answers import describe
            result["answerDisplay"] = describe(question["answer"], response)
            result["submittedDisplay"] = describe(outcome.get("submitted"), response)
        if response.get("kind") == "curve":
            from .graph_answers import describe
            result["answerDisplay"] = describe(question["answer"],response)
            result["submittedDisplay"] = describe(outcome['submitted'],response) if outcome.get('submitted') else '—'
        if response.get("kind") == "graph":
            result["answerDisplay"] = graph_description(question["answer"], response)
            result["submittedDisplay"] = graph_description(outcome.get("submitted"), response)
        if response.get("kind") == "data_plot":
            from .data_plots import describe
            result["answerDisplay"] = describe(question["answer"], response)
            result["submittedDisplay"] = describe(outcome["submitted"], response) if outcome.get("submitted") else "—"
        return result

    @staticmethod
    def options(topic_id, variant, target):
        return grading.options(topic_id, variant, target, TOPIC_BY_ID[topic_id].get("answerRange"))

    @staticmethod
    def multiple_choice(session, question):
        return session["index"] % 2 == 0 or not grading.sat_input_available(question["answer"])

    def state(self, session, now):
        finished = session["finishedAt"] is not None
        outcomes = session["outcomes"]
        total = len(session["questions"])
        result = {
            "id": session["id"],
            "mode": session["mode"],
            "lang": session["lang"],
            "difficulty": session.get("difficulty", "mixed"),
            "secondsPerQuestion": session.get("secondsPerQuestion", TEST_SECONDS if session["mode"] == "test" else None),
            "elapsedSeconds": session.get("elapsedSeconds"),
            "index": session["index"],
            "total": total,
            "finished": finished,
            "question": None,
            "remainingSeconds": None,
            "expired": False,
            "lastNotice": session.get("lastNotice"),
            "hints": [],
            "feedback": None,
            "results": [],
            "correct": sum(item["correct"] for item in outcomes.values()),
            "answered": len(outcomes),
        }
        if finished:
            topic_errors = {}
            for index in range(total):
                topic, question = self.get_question(session, index)
                variant = session["questions"][index][1]
                if str(index) in outcomes and not outcomes[str(index)]["correct"]:
                    topic_errors[topic["id"]] = topic_errors.get(topic["id"], 0) + 1
                result["results"].append(
                    {
                        "id": f"{topic['id']}:{variant}",
                        "seed": variant,
                        "topic": topic["id"],
                        "title": topic["title"],
                        "prompt": question["prompt"],
                        "difficulty": question["difficulty"],
                        **self.feedback(
                            question,
                            outcomes.get(
                                str(index),
                                {"correct": False, "submitted": None, "timedOut": False},
                            ),
                        ),
                        "unanswered": str(index) not in outcomes,
                    }
                )
            result["topicErrors"] = topic_errors
            return result
        topic, question = self.get_question(session)
        variant = session["questions"][session["index"]][1]
        public_question = {
            "id": f"{topic['id']}:{variant}",
            "seed": variant,
            "topic": topic["id"],
            "title": topic["title"],
            "prompt": question["prompt"],
            "difficulty": question["difficulty"],
            "hintTotal": len(question["hints"]),
        }
        from .task_presentation import present
        public_question.update(present(question,lang=session['lang']))
        if question.get("response"):
            public_question["response"] = question["response"]
        if session["lang"] == "en" and not question.get("response") and self.multiple_choice(session, question):
            public_question["options"] = self.options(topic["id"], variant, question["answer"])
        if session["mode"] == "test" and session["deadline"] is not None:
            result["remainingSeconds"] = max(0, math.ceil(session["deadline"] - now))
            result["expired"] = now >= session["deadline"]
        if session["mode"] != "test":
            if question.get("graph"):
                public_question["graph"] = question["graph"]
            result["hints"] = question["hints"][: session["hintCount"]]
            outcome = outcomes.get(str(session["index"]))
            if outcome is not None:
                result["feedback"] = self.feedback(question, outcome)
        result["question"] = public_question
        return result
