"""Read the optional browser API key without exposing private configuration files."""

import json
import os
import re
from pathlib import Path


VERSION = "v1.12"
SCRIPT_URL = "https://www.desmos.com/api/v1.12/calculator.js"
MAX_CONFIG_BYTES = 4096
KEY_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,256}\Z", re.ASCII)


def valid_key(value):
    """Only accept a bounded URL-safe token, never a URL or query fragment."""
    return isinstance(value, str) and KEY_PATTERN.fullmatch(value) is not None


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate configuration property")
    return result


def configuration(data_dir):
    """Snapshot configuration at startup; invalid explicit values fail closed.

    The returned key is intentionally browser-visible at the integration endpoint.
    It must not be included in unrelated API responses or log messages.
    """
    result = {"available": False, "version": VERSION}
    key = os.environ.get("REPLAY_DESMOS_API_KEY")
    if not key:
        try:
            with (Path(data_dir) / "desmos.json").open("rb") as config:
                raw = config.read(MAX_CONFIG_BYTES + 1)
            if len(raw) > MAX_CONFIG_BYTES:
                return result
            value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
            if not isinstance(value, dict) or set(value) != {"apiKey"}:
                return result
            key = value["apiKey"]
        except (OSError, ValueError, UnicodeError, RecursionError):
            return result
    if valid_key(key):
        result.update(available=True, apiKey=key)
    return result


def security_policy(base, available):
    """Keep vendor code and eval out of the application document."""
    if not available:
        return base
    return base + "; frame-src 'self'"


def frame_security_policy():
    """Isolate the calculator's required eval in an opaque sandbox origin."""
    return (
        "default-src 'none'; "
        f"script-src 'self' 'unsafe-eval' {SCRIPT_URL}; "
        "style-src 'unsafe-inline'; img-src data:; font-src data:; "
        "worker-src blob:; connect-src 'none'; frame-ancestors 'self'; "
        "sandbox allow-scripts; object-src 'none'; base-uri 'none'; form-action 'none'"
    )
