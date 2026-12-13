"""Hosted WSGI transport sharing the local API and mathematical code."""

import argparse
import os
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
from http import HTTPStatus

from . import desmos
from .identity import BrowserIdentities, COOKIE_NAME, RequestBudget
from .server import Handler, CoachLimiter, SECURITY_POLICY, ROOT
from .storage import ApiError, StudyStore
from .accounts import Accounts, COOKIE_NAME as ACCOUNT_COOKIE_NAME, cookie as account_cookie
from .antibot import Antibot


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
        self.account_cookie_name = 'replay_account_preview' if preview else ACCOUNT_COOKIE_NAME
        self.identities, self.budget = BrowserIdentities(store, max_profiles=500), RequestBudget()
        self.accounts = Accounts(store)
        self.antibot = Antibot(store)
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
        self.pending_cookies = []
        self.account = None
        self.account_checked = False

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
            account = self.resolve_account()
            self.owner = account['id'] if account else self.app.identities.resolve(self.headers["Cookie"], self.app.cookie_name)
        return self.owner

    def resolve_account(self):
        if not self.account_checked:
            self.account = self.app.accounts.resolve(self.headers['Cookie'], self.app.account_cookie_name)
            self.account_checked = True
        return self.account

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
            self.owner, self.pending_cookie = self.issue_guest()
        return self.identity_data()

    def issue_guest(self):
        self.app.budget.consume('new-profiles-minute', 30)
        self.app.budget.consume('new-profiles-day', 300, 86400)
        return self.app.identities.issue(self.app.cookie_name, secure=not self.app.preview)

    def identity_data(self):
        account = self.resolve_account()
        return {'mode': 'browser', 'cookieLifetimeDays': 30 if account else 365, 'authAvailable': True,
                'altchaRequired': True,
                'guestAvailable': self.resolve_owner() is not None,
                'account': {'username': account['username']} if account else None}

    def dispatch_api(self, method, path, payload):
        if path == '/api/auth/challenge':
            # A HEAD/readiness probe must never allocate one-use challenges.
            if method != 'GET':
                raise ApiError(405, 'Открой проверку через форму входа.')
            query = self.environ.get('QUERY_STRING', '')
            if len(query) > 128:
                raise ApiError(400, 'Неизвестная форма проверки.')
            try:
                values = parse_qs(query, keep_blank_values=True, strict_parsing=True)
            except ValueError:
                raise ApiError(400, 'Неизвестная форма проверки.') from None
            if set(values) != {'action'} or len(values['action']) != 1:
                raise ApiError(400, 'Неизвестная форма проверки.')
            return self.app.antibot.challenge(values['action'][0], address=self.environ.get('REMOTE_ADDR', ''))
        if path == '/api/auth/me' and method in ('GET', 'HEAD'):
            # Login must remain reachable even when the anonymous-profile quota
            # is full. This endpoint only reads credentials; it never allocates.
            return self.identity_data()
        if not path.startswith('/api/auth/'):
            return super().dispatch_api(method, path, payload)
        if method != 'POST':
            raise ApiError(405, 'Этот запрос отправляется из формы входа.')
        schemas = {
            '/api/auth/register': {'username', 'password'},
            '/api/auth/login': {'username', 'password'},
            '/api/auth/logout': set(),
            '/api/auth/recover': {'username', 'recoveryCode', 'newPassword'},
            '/api/auth/change-password': {'currentPassword', 'newPassword'},
        }
        if path not in schemas:
            raise ApiError(404, 'Страница не найдена.')
        allowed_proof = {'altcha'} if path != '/api/auth/logout' else set()
        if not isinstance(payload, dict) or set(payload) - allowed_proof != schemas[path]:
            raise ApiError(400, 'Проверь поля формы.')
        address = self.environ.get('REMOTE_ADDR', '')
        current = self.resolve_account()
        if path == '/api/auth/logout':
            guest = self.app.identities.resolve(self.headers['Cookie'], self.app.cookie_name)
            if current is None and guest is None:
                raise ApiError(401, 'Сначала открой приложение или войди в аккаунт.')
            self.app.accounts.revoke(self.headers['Cookie'], self.app.account_cookie_name)
            self.app.identities.revoke(self.headers['Cookie'], self.app.cookie_name)
            self.pending_cookies.append(account_cookie('', self.app.account_cookie_name,
                                                      secure=not self.app.preview, clear=True))
            self.account, self.account_checked = None, True
            self.owner = None
            try:
                self.owner, fresh = self.issue_guest()
                self.pending_cookies.append(fresh)
            except ApiError as error:
                if error.status not in (429, 503):
                    raise
                # Quota exhaustion must never prevent account logout or leave
                # stale guest credentials in a shared browser.
                self.pending_cookies.append(account_cookie('', self.app.cookie_name,
                                                          secure=not self.app.preview, clear=True))
            return self.identity_data()
        # Single-use proof is consumed before any password hash. Wrong passwords
        # require a fresh challenge, preventing reuse to amplify guessing.
        self.app.antibot.consume(payload.get('altcha'), path.rsplit('/', 1)[1])
        recovery = None
        if path == '/api/auth/register':
            if current:
                raise ApiError(409, 'Чтобы создать другой аккаунт, сначала выйди.')
            guest = self.app.identities.resolve(self.headers['Cookie'], self.app.cookie_name)
            account, token, recovery = self.app.accounts.register(payload['username'], payload['password'],
                                                                  guest_owner=guest, address=address)
        elif path == '/api/auth/login':
            account, token = self.app.accounts.login(payload['username'], payload['password'], address=address)
        elif path == '/api/auth/recover':
            account, token, recovery = self.app.accounts.recover(payload['username'], payload['recoveryCode'],
                                                                 payload['newPassword'], address=address)
        else:
            if current is None:
                raise ApiError(401, 'Войди в аккаунт, чтобы сменить пароль.')
            account, token, recovery = self.app.accounts.change_password(current, payload['currentPassword'],
                                                                         payload['newPassword'], address=address)
        # Success replaces the credential. Neither old account nor guest tokens
        # can expose another person's progress after an account switch/logout.
        self.app.accounts.revoke(self.headers['Cookie'], self.app.account_cookie_name)
        self.app.identities.revoke(self.headers['Cookie'], self.app.cookie_name)
        self.pending_cookies.append(account_cookie('', self.app.cookie_name,
                                                  secure=not self.app.preview, clear=True))
        self.pending_cookies.append(account_cookie(token, self.app.account_cookie_name, secure=not self.app.preview))
        self.account, self.account_checked, self.owner = account, True, account['id']
        data = self.identity_data()
        if recovery:
            data['recoveryCode'] = recovery
        return data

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
        headers.extend(('Set-Cookie', value) for value in self.pending_cookies)
        if status == 405:
            headers.append(("Allow", "GET, HEAD, POST"))
        if getattr(self, 'retry_after', 0):
            headers.append(('Retry-After', str(self.retry_after)))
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
