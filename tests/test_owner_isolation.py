"""Independent storage boundary tests; every database is disposable test data."""

import copy
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from backend.curriculum import generate
from backend.storage import ApiError, SCHEMA_VERSION, StudyStore


class OwnerIsolationTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.now = 1000.0
        self.root = StudyStore(self.folder.name, clock=lambda: self.now)
        self.a = self.root.for_owner('a' * 32)
        self.b = self.root.for_owner('b' * 32)

    def start(self, store, *, mode='practice', topic='linear', count=1):
        return store.start({'mode': mode, 'topics': [topic], 'count': count,
                            'secondsPerQuestion': None})

    def answer(self, store, state, *, correct=True):
        question = state['question']
        target = generate(question['topic'], question['seed'], state['lang'])['answer']
        return store.access(state['id'], 'answer', {
            'index': state['index'], 'answer': str(target) if correct else '999999999',
        })

    def denied(self, callback):
        with self.assertRaises(ApiError) as caught:
            callback()
        self.assertEqual(caught.exception.status, 404)

    def test_cross_owner_reads_and_every_action_return_not_found(self):
        state = self.start(self.a, count=2)
        before = self.a.access(state['id'])
        self.denied(lambda: self.b.access(state['id']))
        for action in ('answer', 'hint', 'next', 'finish', 'expire'):
            with self.subTest(action=action):
                self.denied(lambda: self.b.access(state['id'], action, {'index': 0, 'answer': '0'}))
                self.assertEqual(self.a.access(state['id']), before)
        self.denied(lambda: self.b.coach_context(state['id'], 0))
        self.denied(lambda: self.root.access(state['id']))
        self.assertEqual(self.b.progress()['answered'], 0)
        self.assertEqual(self.b.progress()['activeSessions'], [])

    def test_completed_lessons_and_progress_remain_owner_scoped(self):
        self.a.complete_lesson('linear')
        self.a.complete_lesson('linear')
        self.assertTrue(self.a.get_lesson('linear')['completed'])
        self.assertFalse(self.b.get_lesson('linear')['completed'])
        self.assertFalse(self.root.get_lesson('linear')['completed'])
        self.b.complete_lesson('percent')
        self.assertEqual(self.a.progress()['lessonsCompleted'], 1)
        self.assertEqual(self.b.progress()['lessonsCompleted'], 1)
        self.assertEqual(self.root.progress()['lessonsCompleted'], 0)
        self.assertFalse(self.a.get_lesson('percent')['completed'])

    def test_cross_owner_source_review_and_error_history_are_inaccessible(self):
        state = self.start(self.a, mode='test')
        finished = self.answer(self.a, state, correct=False)
        self.assertTrue(finished['finished'])
        payload = {'mode': 'review', 'topics': ['linear'], 'count': 1,
                   'reviewStrategy': 'exact', 'sourceSessionId': state['id']}
        self.denied(lambda: self.b.start(payload))
        self.denied(lambda: self.root.start(payload))
        own = self.a.start(payload)
        self.assertEqual(own['question']['id'], state['question']['id'])
        with self.assertRaises(ApiError) as caught:
            self.b.start({'mode': 'review', 'topics': [], 'count': 1})
        self.assertEqual(caught.exception.status, 400)

    def test_payload_owner_fields_do_not_reassign_storage_owner(self):
        state = self.a.start({'mode': 'practice', 'topics': ['linear'], 'count': 1,
                              'owner_id': self.b.owner_id, 'ownerId': 'local'})
        self.assertEqual(self.a.access(state['id'])['id'], state['id'])
        self.denied(lambda: self.b.access(state['id']))
        self.denied(lambda: self.root.access(state['id']))

    def test_active_session_limit_does_not_consume_another_owners_allowance(self):
        states = [self.start(self.a) for _ in range(10)]
        with self.assertRaises(ApiError) as caught:
            self.start(self.a)
        self.assertEqual(caught.exception.status, 429)
        self.assertEqual(len(self.b.progress()['activeSessions']), 0)
        own_b = self.start(self.b)
        self.assertEqual(self.b.access(own_b['id'])['id'], own_b['id'])
        self.a.access(states[0]['id'], 'finish', {})
        self.assertEqual(self.start(self.a)['index'], 0)

    def test_owner_binding_survives_cache_eviction_and_process_restart(self):
        state = self.start(self.a, mode='test')
        self.answer(self.a, state)
        self.a.complete_lesson('linear')
        report = self.a.progress()
        # Callers cannot mutate the cached JSON tree for this or another owner.
        report['answered'] = 999
        report['topics'][0]['title'] = 'poison'
        self.assertEqual(self.a.progress()['answered'], 1)
        self.assertEqual(self.b.progress()['answered'], 0)
        for value in range(129):
            self.root.for_owner(f'{value:032x}')
        fresh = StudyStore(self.folder.name, clock=lambda: self.now)
        restored_a, restored_b = fresh.for_owner('a' * 32), fresh.for_owner('b' * 32)
        self.assertEqual(restored_a.progress()['answered'], 1)
        self.assertEqual(restored_b.progress()['answered'], 0)
        self.assertTrue(restored_a.get_lesson('linear')['completed'])
        self.assertFalse(restored_b.get_lesson('linear')['completed'])
        self.assertTrue(restored_a.access(state['id'])['finished'])
        self.denied(lambda: restored_b.access(state['id']))
        self.assertEqual(fresh.progress()['answered'], 0)

    def test_save_conflict_does_not_overwrite_or_transfer_another_owner(self):
        state = self.start(self.a)
        with self.a.transaction(write=False) as conn:
            original = self.a.load_all(conn, self.a.owner_id)[0]
        forged = copy.deepcopy(original)
        forged['hintCount'] = 99
        # A rejected write may raise or be a no-op, but it must preserve A's row.
        try:
            with self.b.transaction() as conn:
                self.b.save(conn, forged)
        except ApiError as error:
            self.assertEqual(error.status, 404)
        with self.a.transaction(write=False) as conn:
            row = conn.execute('SELECT owner_id, body FROM sessions WHERE id=?', (state['id'],)).fetchone()
        self.assertEqual(row[0], self.a.owner_id)
        self.assertEqual(json.loads(row[1]), original)
        self.denied(lambda: self.b.access(state['id']))

    def test_invalid_reserved_owners_cannot_be_selected(self):
        for value in ('local', '', 'a' * 31, 'A' * 32, '../data', None, 1, '0' * 32 + '\n'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.root.for_owner(value)

    def test_parallel_owner_writes_preserve_isolated_histories(self):
        errors = []
        sessions = {self.a.owner_id: [], self.b.owner_id: []}
        lock = threading.Lock()

        def work(store):
            try:
                for _ in range(4):
                    state = self.start(store, mode='test')
                    self.answer(store, state)
                    with lock:
                        sessions[store.owner_id].append(state['id'])
            except BaseException as error:
                with lock:
                    errors.append(error)

        workers = [threading.Thread(target=work, args=(store,)) for store in (self.a, self.b)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=15)
            self.assertFalse(worker.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(self.a.progress()['answered'], 4)
        self.assertEqual(self.b.progress()['answered'], 4)
        self.assertEqual(self.root.progress()['answered'], 0)
        for owner, ids in sessions.items():
            other = self.b if owner == self.a.owner_id else self.a
            for session_id in ids:
                self.denied(lambda: other.access(session_id))

    def test_legacy_schema_migrates_to_local_without_exposing_personal_history(self):
        state = self.start(self.root)
        with self.root.transaction(write=False) as conn:
            body = conn.execute('SELECT body FROM sessions WHERE id=?', (state['id'],)).fetchone()[0]
        for version in (0, 1):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'study.sqlite3'
                with closing(sqlite3.connect(path)) as conn:
                    conn.execute('CREATE TABLE sessions (ordinal INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL, body TEXT NOT NULL)')
                    conn.execute('INSERT INTO sessions(id, body) VALUES(?, ?)', (state['id'], body))
                    if version == 1:
                        conn.execute('CREATE TABLE completed_lessons(topic_id TEXT PRIMARY KEY NOT NULL, completed_at TEXT NOT NULL)')
                        conn.execute("INSERT INTO completed_lessons VALUES ('linear', '2026-12-01T00:00:00+00:00')")
                    conn.execute(f'PRAGMA user_version={version}')
                    conn.commit()
                migrated = StudyStore(folder, clock=lambda: self.now)
                self.assertEqual(migrated.access(state['id'])['id'], state['id'])
                self.assertEqual(migrated.get_lesson('linear')['completed'], version == 1)
                with migrated.transaction(write=False) as conn:
                    self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
                    self.assertEqual(conn.execute('SELECT body FROM sessions').fetchone()[0], body)
                    self.assertEqual(conn.execute('SELECT owner_id FROM sessions').fetchone()[0], 'local')
                for owner in ('a' * 32, 'b' * 32):
                    browser = migrated.for_owner(owner)
                    self.denied(lambda: browser.access(state['id']))
                    self.assertFalse(browser.get_lesson('linear')['completed'])
                    self.assertEqual(browser.progress()['activeSessions'], [])

    def test_readonly_legacy_history_helper_never_assigns_rows_to_hosted_owner(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'legacy.sqlite3'
            with closing(sqlite3.connect(path)) as conn:
                conn.execute('CREATE TABLE sessions(ordinal INTEGER PRIMARY KEY, id TEXT, body TEXT)')
                conn.execute('INSERT INTO sessions VALUES(1, ?, ?)', ('legacy-id', json.dumps({'id': 'legacy-id'})))
                conn.execute('PRAGMA user_version=1')
                conn.commit()
            original = path.read_bytes()
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as conn:
                self.assertEqual(StudyStore.load_all(conn), [{'id': 'legacy-id'}])
                self.assertEqual(StudyStore.load_all(conn, self.a.owner_id), [])
                self.assertEqual(StudyStore.load_all(conn, self.b.owner_id), [])
                self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], 1)
            self.assertEqual(path.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
