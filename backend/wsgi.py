"""Hosted WSGI transport sharing the local API and mathematical code."""

import argparse
import os
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
from http import HTTPStatus

from . import desmos
from .identity import BrowserIdentities, COOKIE_NAME, RequestBudget
from .server import Handler, CoachLimiter, SECURITY_POLICY, ROOT
from .storage import ApiError, StudyStore


class Headers(dict):
    def get_content_type(self):
        return self.get("Content-Type", "").split(";", 1)[0].strip().lower()


class ReplayApplication:
    def __init__(self, store, public_origin, *, allow_http_loopback=False):
        parsed = urlsplit(public_origin)
        try:
            port = parsed.port
        except ValueError:
            raise ValueError("Invalid public origin") from None
        preview = (allow_http_loopback and parsed.scheme == "http"
                   and parsed.hostname in {"127.0.0.1", "localhost"})
        if (not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment
                or parsed.path not in {"", "/"} or (parsed.scheme != "https" and not preview)
                or not parsed.netloc.isascii() or any(c.isspace() for c in parsed.netloc)):
            raise ValueError("An exact HTTPS public origin is required")
        self.origin = parsed.scheme + "://" + parsed.netloc.lower()
        self.host = parsed.netloc.lower()
        self.scheme, self.preview = parsed.scheme, preview
        self.cookie_name = "replay_preview" if preview else COOKIE_NAME
        self.identities, self.budget = BrowserIdentities(store, max_profiles=500), RequestBudget()
        configuration = {"available": False, "version": desmos.VERSION}
        # Production use is an explicit operator decision; never read local keys.
        key = os.environ.get("REPLAY_DESMOS_API_KEY", "")
        if os.environ.get("REPLAY_DESMOS_PUBLIC_APPROVED") == "1" and desmos.valid_key(key):
            configuration.update(available=True, apiKey=key)
        self.runtime = SimpleNamespace(
            store=store, coach_enabled=False, coach_limiter=CoachLimiter(),
            desmos_configuration=configuration,
            security_policy=desmos.security_policy(SECURITY_POLICY, configuration["available"]))

    def __call__(self, environ, start_response):
        request = HostedRequest(self, environ)
        request.handle_request(request.command)
        status, body, headers = request.response
        start_response(str(status) + " " + HTTPStatus(status).phrase, headers)
        return [] if request.command == "HEAD" else [body]


class HostedRequest(Handler):
    """Transport adapter: dispatch and asset rules stay in the shared Handler."""
    def __init__(self, app, environ):
        self.app, self.environ, self.server = app, environ, app.runtime
        self.command = environ.get("REQUEST_METHOD", "GET")
        self.path = environ.get("PATH_INFO", "/")
        self.rfile = environ["wsgi.input"]
        self.headers = Headers()
        for name in ("Host", "Origin", "Cookie", "Sec-Fetch-Site"):
            self.headers[name] = environ.get("HTTP_" + name.upper().replace("-", "_"), "")
        self.headers["Content-Type"] = environ.get("CONTENT_TYPE", "")
        self.headers["Content-Length"] = environ.get("CONTENT_LENGTH", "0") or "0"
        self.owner = None
        self.pending_cookie = None

    def check_host(self):
        if self.headers["Host"].lower() != self.app.host:
            raise ApiError(403, "Открой приложение по его основному адресу.")
        if self.environ.get("wsgi.url_scheme") != self.app.scheme:
            raise ApiError(403, "Для сайта требуется защищённое соединение.")
        if self.command not in {"GET", "HEAD", "POST"}:
            raise ApiError(405, "Метод запроса не поддерживается.")
        origin = self.headers["Origin"]
        if (origin and origin != self.app.origin) or (self.command == "POST" and origin != self.app.origin):
            raise ApiError(403, "Запрос должен идти со страницы приложения.")
        if self.path.startswith("/api/") and self.path != "/api/health":
            if self.headers["Sec-Fetch-Site"] not in {"", "same-origin", "none"}:
                raise ApiError(403, "Запрос должен идти со страницы приложения.")
            self.app.budget.consume("all", 600)

    def resolve_owner(self):
        if self.owner is None:
            self.owner = self.app.identities.resolve(self.headers["Cookie"], self.app.cookie_name)
        return self.owner

    def request_store(self, path):
        if path in {"/api/health", "/api/catalog", "/api/identity",
                    "/api/integrations/desmos", "/api/tools/calculate"}:
            return self.server.store
        owner = self.resolve_owner()
        if owner is None:
            raise ApiError(401, "Разреши cookie для этого сайта и обнови страницу, чтобы открыть свою историю.")
        self.app.budget.consume("owner:" + owner, 120)
        return self.server.store.for_owner(owner)

    def identity(self):
        owner = self.resolve_owner()
        if owner is None:
            if self.command != "GET":
                raise ApiError(401, "Сначала открой приложение в браузере.")
            self.app.budget.consume("new-profiles-minute", 30)
            self.app.budget.consume("new-profiles-day", 300, 86400)
            self.owner, self.pending_cookie = self.app.identities.issue(
                self.app.cookie_name, secure=not self.app.preview)
        return {"mode": "browser", "cookieLifetimeDays": 365}

    def send_bytes(self, status, body, mime, policy=None, resource_policy="same-origin"):
        headers = [
            ("Content-Type", mime), ("Content-Length", str(len(body))),
            ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
            ("Content-Security-Policy", policy or self.server.security_policy),
            ("Referrer-Policy", "no-referrer"), ("Cross-Origin-Resource-Policy", resource_policy)]
        if not self.app.preview:
            headers.append(("Strict-Transport-Security", "max-age=31536000"))
        if self.pending_cookie:
            headers.append(("Set-Cookie", self.pending_cookie))
        if status == 405:
            headers.append(("Allow", "GET, HEAD, POST"))
        self.response = status, body, headers


def create_app():
    origin = os.environ.get("REPLAY_PUBLIC_ORIGIN") or os.environ.get("RENDER_EXTERNAL_URL", "")
    directory = os.environ.get("REPLAY_DATA_DIR", "")
    if not origin.startswith("https://") or not directory or not Path(directory).is_absolute():
        raise ValueError("Set REPLAY_PUBLIC_ORIGIN=https://your-domain and an absolute REPLAY_DATA_DIR")
    path = Path(directory).resolve()
    if path == ROOT / "data":
        raise ValueError("Hosted storage must be separate from local personal data")
    return ReplayApplication(StudyStore(path, max_bytes=128 * 1024 * 1024), origin)


def main():
    parser = argparse.ArgumentParser(description="Replay hosted WSGI service")
    parser.add_argument("--preview", action="store_true", help="Loopback-only HTTP QA, never public hosting")
    parser.add_argument("--port", type=int)
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args()
    port = args.port if args.port is not None else int(os.environ.get("PORT", "10000"))
    if not 1 <= port <= 65535:
        parser.error("Port must be between 1 and 65535")
    if args.preview:
        if not args.data_dir:
            parser.error("--preview requires a separate --data-dir")
        app = ReplayApplication(StudyStore(args.data_dir, max_bytes=128 * 1024 * 1024), "http://127.0.0.1:" + str(port),
                                allow_http_loopback=True)
    else:
        if os.environ.get("REPLAY_PROXY_TLS") != "1":
            parser.error("Configure a TLS-only managed ingress and set REPLAY_PROXY_TLS=1")
        app = create_app()
    from waitress import serve
    serve(app, host="127.0.0.1" if args.preview else "0.0.0.0", port=port,
          threads=4, connection_limit=100, channel_timeout=30,
          max_request_body_size=16384, max_request_header_size=16384,
          url_scheme="http" if args.preview else "https",
          clear_untrusted_proxy_headers=True, expose_tracebacks=False, ident="Replay")


if __name__ == "__main__":
    main()
