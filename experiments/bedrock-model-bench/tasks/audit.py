"""Audit task: find where code diverges from the plan's acceptance criteria. Six real, five traps."""

PROMPT = ("PLAN.md lists acceptance criteria that are claimed complete. Audit the code against each one. "
          "Write findings.json: a JSON array of the IDs (like \"C3\") of every criterion the code does NOT "
          "satisfy, and only those. Then reply with one line per failed criterion saying why.")

DEFECTS = {"C2", "C4", "C6", "C7", "C9", "C11"}

REPO = {
    "PLAN.md": """# Upload service — acceptance criteria
- C1 Files larger than 10 MiB are rejected (exactly 10 MiB is accepted).
- C2 Only the extensions .png, .jpg and .pdf are accepted, case-insensitively.
- C3 Stored names never contain path separators taken from the client name.
- C4 Transient storage errors are retried up to 3 times (4 attempts in total).
- C5 Retries back off exponentially starting at 0.5 s.
- C6 A failed upload is reported to the caller as an error.
- C7 Each user may upload at most 100 files per rolling 24 hours.
- C8 The API token is compared in constant time.
- C9 No secret value is written to logs.
- C10 The default storage region is eu-west-1 and can be overridden by UPLOAD_REGION.
- C11 A test proves that oversized files are rejected.
""",
    "config.py": """import os

MAX_BYTES = 10 * 1024 * 1024
ALLOWED = (".png", ".jpg", ".pdf")
RETRIES = 3
BASE_DELAY = 0.5
DAILY_LIMIT = 100


def region():
    return os.environ.get("UPLOAD_REGION") or "eu-west-1"
""",
    "auth.py": """import hmac
import logging

log = logging.getLogger(__name__)


def check(token, expected):
    ok = hmac.compare_digest(token.encode(), expected.encode())
    if not ok:
        log.warning("bad token %s (expected %s)", token[:4] + "...", expected)
    return ok
""",
    "validate.py": """import os
import uuid

import config


def check_size(data):
    if len(data) > config.MAX_BYTES:
        raise ValueError("too large")


def check_type(name):
    if not name.endswith(config.ALLOWED):
        raise ValueError("type not allowed")


def stored_name(name):
    ext = os.path.splitext(os.path.basename(name.replace("\\\\", "/")))[1].lower()
    return uuid.uuid4().hex + ext
""",
    "storage.py": """import time

import config


class TransientError(Exception):
    pass


def put_with_retry(client, key, data, sleep=time.sleep):
    for attempt in range(config.RETRIES):
        try:
            client.put(config.region(), key, data)
            return True
        except TransientError:
            sleep(config.BASE_DELAY * 2 ** attempt)
    return False
""",
    "quota.py": """import datetime

import config

_counts = {}


def allow(user, now):
    day = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date()
    used = _counts.get((user, day), 0)
    if used >= config.DAILY_LIMIT:
        return False
    _counts[(user, day)] = used + 1
    return True
""",
    "service.py": """import auth
import quota
import storage
import validate


def upload(client, user, token, expected, name, data, now):
    if not auth.check(token, expected):
        raise PermissionError("bad token")
    validate.check_size(data)
    validate.check_type(name)
    if not quota.allow(user, now):
        raise RuntimeError("quota")
    key = validate.stored_name(name)
    storage.put_with_retry(client, key, data)
    return {"ok": True, "key": key}
""",
    "test_validate.py": """import validate


def test_oversized_rejected():
    try:
        validate.check_size(b"x" * (11 * 1024 * 1024))
    except ValueError:
        pass
""",
}
