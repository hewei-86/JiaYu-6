"""Bounded, process-local telemetry. No request bodies, headers or query strings."""
import logging
import os
import math
import shutil
import time
from collections import Counter, deque
from contextvars import ContextVar
from threading import Lock
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse
from sqlalchemy import func

trace = ContextVar("http_request_id", default="")
logger = logging.getLogger("app.http")
_lock = Lock()
_counts = Counter()
_samples = deque(maxlen=2048)
_since = time.time()


def count(key):
    with _lock:
        _counts[key] += 1


def trace_headers():
    return {"X-Request-ID": trace.get()} if trace.get() else {}


class RequestTrace:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        rid = uuid4().hex
        token = trace.set(rid)
        scope.setdefault("state", {})["request_id"] = rid
        start = time.monotonic()
        status, started = 500, False

        async def respond(message):
            nonlocal status, started
            if message["type"] == "http.response.start":
                status, started = message["status"], True
                MutableHeaders(scope=message)["X-Request-ID"] = rid
            await send(message)

        try:
            await self.app(scope, receive, respond)
        except Exception as exc:
            status = 500
            logger.error("request failed %s", type(exc).__name__)
            if started:
                raise
            await JSONResponse({"detail":"请求失败，请提供追踪编号","request_id":rid}, 500)(scope, receive, respond)
        finally:
            elapsed = round((time.monotonic()-start)*1000, 2)
            with _lock:
                _counts["requests"] += 1
                _counts["errors"] += int(status >= 500)
                _samples.append(elapsed)
            logger.info("%s %s %d %.2fms", scope["method"], getattr(scope.get("route"), "path", "other"), status, elapsed)
            trace.reset(token)


def summary(db):
    from .models import IndexTask, TryonJob
    from .config import settings
    with _lock:
        n = _counts.copy()
        durations = sorted(_samples)
    jobs = Counter(dict(db.query(TryonJob.status, func.count()).filter(
        TryonJob.provider=="jimeng").group_by(TryonJob.status).all()))
    queued, failed = db.query(func.count(IndexTask.id), func.count(IndexTask.error)).one()
    pool = db.get_bind().pool
    disk = shutil.disk_usage(settings.media_root if os.path.isdir(settings.media_root) else ".")
    costs = [(n["advisor"], settings.advisor_cost_fen), (n["tryon"], settings.tryon_cost_fen),
             (n["embedding"], settings.embedding_cost_fen)]
    estimate = None if any(price is None and calls for calls,price in costs) else sum(
        calls*(price or 0) for calls,price in costs)
    def rate(a,b):
        return round(100*a/b,2) if b else None
    return dict(since=int(_since), requests=n["requests"], errors=n["errors"],
                error_rate=rate(n["errors"], n["requests"]),
                p95_ms=durations[math.ceil(.95*len(durations))-1] if durations else None,
                advisor=n["advisor"], tryon=n["tryon"], embedding=n["embedding"],
                estimated_fen=estimate if any(price is not None for _,price in costs) else None,
                tryon_success=rate(jobs["succeeded"],jobs["succeeded"]+jobs["failed"]),
                queued=jobs["submitted"], processing=jobs["processing"],
                index_pending=queued-failed, index_failed=failed,
                sms_success=rate(n["sms_ok"],n["sms_ok"]+n["sms_failed"]),
                pool_busy=pool.checkedout() if hasattr(pool,"checkedout") else None,
                pool_size=pool.size() if callable(getattr(pool,"size",None)) else None,
                disk_percent=rate(disk.used,disk.total))
