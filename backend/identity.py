"""Anonymous browser credentials for the hosted transport; no passwords or PII."""

import hashlib
import re
import secrets
import uuid
from http.cookies import CookieError, SimpleCookie
from threading import Lock
from collections import deque
import time

from .storage import ApiError


COOKIE_NAME = "__Host-replay"
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}\Z", re.ASCII)
IDENTITY_SECONDS = 365 * 86400


class RequestBudget:
    """Bounded per-process budget; the hosted deployment uses one process."""
    def __init__(self, clock=time.monotonic):
        self.clock, self.lock, self.buckets = clock, Lock(), {}

    def consume(self, key, limit, window=60):
        with self.lock:
            now = self.clock()
            # Bounded cardinality and retention, including expired browser IDs.
            for old in list(self.buckets):
                if self.buckets[old][0] <= now - self.buckets[old][1]:
                    del self.buckets[old]
            if key not in self.buckets:
                if len(self.buckets) >= 512:
                    error = ApiError(429, "Сервис занят. Попробуй через минуту.")
                    error.retry_after = 60
                    raise error
                self.buckets[key] = (now, window, deque())
            _, span, values = self.buckets[key]
            while values and values[0] <= now - span:
                values.popleft()
            if len(values) >= limit:
                error = ApiError(429, "Слишком много запросов. Попробуй позже.")
                error.retry_after = max(1, int(span - (now - values[0]) + 0.999))
                raise error
            values.append(now)
            self.buckets[key] = (now, span, values)


class BrowserIdentities:
    def __init__(self, store, max_profiles=10000):
        self.store, self.max_profiles = store, max_profiles

    @staticmethod
    def token(header, name=COOKIE_NAME):
        if not isinstance(header, str) or len(header) > 4096:
            return None
        # Ambiguous duplicate credentials fail closed.
        if sum(part.strip().split("=", 1)[0] == name for part in header.split(";")) != 1:
            return None
        try:
            cookie = SimpleCookie()
            cookie.load(header)
            token = cookie[name].value if name in cookie else ""
        except CookieError:
            return None
        return token if TOKEN_PATTERN.fullmatch(token) else None

    def resolve(self, header, name=COOKIE_NAME):
        token = self.token(header, name)
        if token is None:
            return None
        digest = hashlib.sha256(token.encode("ascii")).hexdigest()
        with self.store.transaction(write=False) as conn:
            row = conn.execute("""SELECT owner_id FROM browser_identities
                WHERE token_hash = ? AND expires_at > ?""", (digest, self.store.clock())).fetchone()
        return row[0] if row else None

    def issue(self, name=COOKIE_NAME, secure=True):
        token, owner = secrets.token_urlsafe(32), uuid.uuid4().hex
        now = self.store.clock()
        with self.store.transaction() as conn:
            if conn.execute("SELECT COUNT(*) FROM browser_identities").fetchone()[0] >= self.max_profiles:
                raise ApiError(503, "Новые профили временно недоступны. Попробуй позже.")
            conn.execute("INSERT INTO browser_identities VALUES (?, ?, ?, ?)",
                         (hashlib.sha256(token.encode("ascii")).hexdigest(), owner, now, now + IDENTITY_SECONDS))
        cookie = SimpleCookie()
        cookie[name] = token
        cookie[name].update({"path": "/", "max-age": str(IDENTITY_SECONDS),
                             "httponly": True, "samesite": "Lax", "secure": secure})
        return owner, cookie[name].OutputString()

    def revoke(self, header, name=COOKIE_NAME):
        token = self.token(header, name)
        if token:
            with self.store.transaction() as conn:
                conn.execute('DELETE FROM browser_identities WHERE token_hash=?',
                             (hashlib.sha256(token.encode('ascii')).hexdigest(),))
