"""Real storage capacity and bounded request/profile budgets, using temp data."""

from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from backend.identity import BrowserIdentities, RequestBudget
from backend.storage import ApiError, StudyStore
from backend.wsgi import create_app


class HostingStorageLimits(unittest.TestCase):
    # Schema 4 includes persistent lockout/challenge tables; leave enough room
    # for the empty schema before deliberately filling this disposable database.
    limit = 128 * 1024

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.store = StudyStore(self.folder.name, max_bytes=self.limit)

    def start(self, store):
        return store.start({'mode': 'practice', 'topics': ['linear'], 'count': 1,
                            'problemId': 'linear:0'})

    def overflow(self, store):
        with self.assertRaises(ApiError) as caught:
            with store.transaction() as conn:
                conn.execute("INSERT INTO completed_lessons(owner_id,topic_id,completed_at) VALUES(?, 'percent', 'test')", (store.owner_id,))
                conn.execute('INSERT INTO sessions(id,body,owner_id) VALUES(?,?,?)',
                             ('overflow', 'x' * (self.limit * 2), store.owner_id))
        self.assertEqual(caught.exception.status, 507)

    def test_real_sqlite_full_rolls_back_entire_write_and_preserves_history(self):
        state = self.start(self.store)
        before = self.store.access(state['id'])
        self.overflow(self.store)
        self.assertEqual(self.store.access(state['id']), before)
        self.assertFalse(self.store.get_lesson('percent')['completed'])
        self.assertLessEqual(self.store.path.stat().st_size, self.limit)
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM sessions WHERE id='overflow'").fetchone()[0], 0)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM sessions').fetchone()[0], 1)

    def test_new_connections_and_scoped_stores_reapply_same_capacity(self):
        scoped = self.store.for_owner('a' * 32)
        self.assertEqual(scoped.max_bytes, self.limit)
        state = self.start(scoped)
        for _ in range(2):
            self.overflow(scoped)
            self.assertEqual(scoped.access(state['id'])['id'], state['id'])
            with scoped.transaction() as conn:
                page_size = conn.execute('PRAGMA page_size').fetchone()[0]
                self.assertEqual(conn.execute('PRAGMA max_page_count').fetchone()[0], self.limit // page_size)
        restarted = StudyStore(self.folder.name, max_bytes=self.limit).for_owner('a' * 32)
        self.overflow(restarted)
        self.assertEqual(restarted.access(state['id'])['id'], state['id'])
        self.assertFalse(restarted.get_lesson('percent')['completed'])

    def test_preexisting_oversize_database_is_rejected_without_changing_source(self):
        with tempfile.TemporaryDirectory() as folder:
            unlimited = StudyStore(folder)
            state = self.start(unlimited)
            with unlimited.transaction() as conn:
                conn.execute('CREATE TABLE fixture_padding(value TEXT)')
                conn.execute('INSERT INTO fixture_padding VALUES(?)', ('x' * (self.limit * 2),))
            self.assertGreater(unlimited.path.stat().st_size, self.limit)
            original = unlimited.path.read_bytes()
            with self.assertRaises(ApiError) as caught:
                StudyStore(folder, max_bytes=self.limit)
            self.assertEqual(caught.exception.status, 507)
            self.assertEqual(unlimited.path.read_bytes(), original)
            self.assertEqual(unlimited.access(state['id'])['id'], state['id'])

    def test_invalid_storage_limit_is_rejected(self):
        for limit in (0, -1, 65535, True, '65536', 65536.0):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                StudyStore(Path(self.folder.name) / 'invalid', max_bytes=limit)

    def test_hosted_factory_sets_total_capacity_and_profile_budget(self):
        destination = Path(self.folder.name) / 'hosted'
        with patch.dict('os.environ', {'REPLAY_DATA_DIR': str(destination),
                                       'REPLAY_PUBLIC_ORIGIN': 'https://replay.example',
                                       'REPLAY_DESMOS_API_KEY': '', 'GROQ_API_KEY': ''}):
            app = create_app()
        self.assertEqual(app.runtime.store.max_bytes, 128 * 1024 * 1024)
        self.assertEqual(app.identities.max_profiles, 500)


class HostingRequestLimits(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.budget = RequestBudget(clock=lambda: self.now)

    def blocked(self, key, limit, window=60):
        with self.assertRaises(ApiError) as caught:
            self.budget.consume(key, limit, window)
        self.assertEqual(caught.exception.status, 429)

    def test_sliding_window_expires_only_old_events(self):
        for now in (100.0, 110.0, 120.0):
            self.now = now
            self.budget.consume('owner:a', 3)
        self.now = 159.999
        self.blocked('owner:a', 3)
        self.now = 160.0
        self.budget.consume('owner:a', 3)
        self.now = 169.999
        self.blocked('owner:a', 3)
        self.now = 170.0
        self.budget.consume('owner:a', 3)

    def test_per_owner_and_daily_keys_have_independent_allowances(self):
        self.budget.consume('owner:a', 1)
        self.blocked('owner:a', 1)
        self.budget.consume('owner:b', 1)
        self.budget.consume('new-profiles-day', 1, 86400)
        self.now += 60
        self.budget.consume('owner:a', 1)
        self.blocked('new-profiles-day', 1, 86400)
        self.now += 86400
        self.budget.consume('new-profiles-day', 1, 86400)

    def test_cardinality_is_bounded_and_expired_buckets_can_be_reused(self):
        for number in range(512):
            self.budget.consume('owner:' + str(number), 1)
        self.assertEqual(len(self.budget.buckets), 512)
        self.blocked('owner:overflow', 1)
        self.assertEqual(len(self.budget.buckets), 512)
        self.now += 60
        self.budget.consume('owner:overflow', 1)
        self.assertEqual(len(self.budget.buckets), 1)

    def test_parallel_requests_cannot_exceed_atomic_allowance(self):
        statuses = []
        lock = threading.Lock()

        def consume():
            try:
                self.budget.consume('owner:a', 5)
                status = 200
            except ApiError as error:
                status = error.status
            with lock:
                statuses.append(status)

        workers = [threading.Thread(target=consume) for _ in range(20)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=5)
            self.assertFalse(worker.is_alive())
        self.assertEqual(statuses.count(200), 5)
        self.assertEqual(statuses.count(429), 15)


class HostingProfileLimits(unittest.TestCase):
    def test_profile_cap_survives_restart_and_preserves_existing_credentials(self):
        with tempfile.TemporaryDirectory() as folder:
            store = StudyStore(folder)
            identities = BrowserIdentities(store, max_profiles=2)
            a, cookie_a = identities.issue()
            b, cookie_b = identities.issue()
            with self.assertRaises(ApiError) as caught:
                identities.issue()
            self.assertEqual(caught.exception.status, 503)
            restored = BrowserIdentities(StudyStore(folder), max_profiles=2)
            self.assertEqual(restored.resolve(cookie_a.split(';')[0]), a)
            self.assertEqual(restored.resolve(cookie_b.split(';')[0]), b)
            with self.assertRaises(ApiError) as caught:
                restored.issue()
            self.assertEqual(caught.exception.status, 503)
            with store.transaction(write=False) as conn:
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM browser_identities').fetchone()[0], 2)


if __name__ == '__main__':
    unittest.main()
