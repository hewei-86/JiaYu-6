from __future__ import annotations

import base64
import binascii
from io import BytesIO
from math import sqrt
import logging
import mimetypes
from contextlib import contextmanager
from datetime import timedelta
from threading import Event, Thread, BoundedSemaphore
from time import time, monotonic
from .budget import budget, remaining
from pathlib import Path
from typing import Any, TypedDict
from uuid import uuid4

from app.observability import count as record_call, trace_headers
import httpx
from langgraph.graph import END, START, StateGraph
from PIL import Image, ImageChops, ImageOps, ImageStat, UnidentifiedImageError
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from .config import settings
from .db import SessionLocal
from .membership_service import refund_tryon_quota, utcnow
from .models import TryonDiagnostics, TryonHeartbeat, TryonJob

MAX_IMAGE_BYTES = 10 * 1024 * 1024


class JimengError(RuntimeError):
    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


def _media_root() -> Path:
    root = Path(settings.media_root)
    if not root.is_absolute():
        root = Path(__file__).resolve().parents[1] / root
    root.mkdir(parents=True, exist_ok=True)
    return root


def _relative_url(path: Path) -> str:
    root = _media_root()
    relative = path.relative_to(root).as_posix()
    return f"/media/{relative}"


def public_media_url(relative_url: str | None) -> str | None:
    if not relative_url:
        return relative_url
    if relative_url.startswith("http://") or relative_url.startswith("https://"):
        return relative_url
    return f"{settings.public_base_url.rstrip('/')}{relative_url}"


def _local_path(relative_url: str) -> Path:
    relative = relative_url.removeprefix("/media/")
    return _media_root() / relative


def decode_image(value: str) -> tuple[bytes, str, str]:
    """Return bytes, extension and mime type. Accepts data URLs or raw base64."""
    mime = "image/jpeg"
    encoded = value.strip()
    if encoded.startswith("data:"):
        header, _, encoded = encoded.partition(",")
        if ";base64" not in header:
            raise ValueError("图片必须是 base64 data URL")
        mime = header[5:].split(";")[0] or "image/jpeg"
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("图片 base64 解析失败") from exc
    if not raw:
        raise ValueError("图片为空")
    if len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("单张图片不能超过 10MB")
    ext = mimetypes.guess_extension(mime) or ".jpg"
    if ext == ".jpe":
        ext = ".jpg"
    if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
        ext = ".jpg"
    return raw, ext, mime


def save_input_image(user_id: int, job_id: str, role: str, value: str) -> tuple[str, bytes, str]:
    raw, ext, mime = decode_image(value)
    folder = _media_root() / "ai-tryon" / str(user_id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{job_id}-{role}{ext}"
    path.write_bytes(raw)
    return _relative_url(path), raw, mime


def _data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    encoded = base64.b64encode(path.read_bytes()).decode()
    return f"data:{mime};base64,{encoded}"


def _prompt_for(user_prompt: str, *, retry: bool = False, design_instructions: str = "") -> str:
    base = (
        "在第一张手部照片上做写实美甲试戴。第一张是原始底图，完整保留它的画幅、拍摄方向、"
        "手势、每根手指的角度和位置、手型、肤色、关节纹理、戒指、袖口、背景和环境光线。"
        "第二张只提供美甲款式，提取甲色、渐变、亮片、花纹和饰品，按第一张的实际指位贴合可见甲床。"
        "只改第一张照片里的指甲和自然延伸的甲尖，不复制第二张的手、手势和背景。"
        "成品像原照片中真的戴上了美甲，保留甲缘、真实高光和皮肤纹理，避免过度磨皮。"
    )
    if retry:
        base = (
            "严格按第一张原照做局部修改。原图中每根手指伸直或弯曲的状态、掌心或手背朝向、"
            "手在画面中的位置及袖口和背景都必须保持原样。按原手照的五指位置呈现款式。"
        ) + base
    if design_instructions:
        base += (
            "图二是五片已设计的甲片，从左至右标有1拇指、2食指、3中指、4无名指、5小指。"
            "按图一的真实手指名称逐一匹配，画面左右或拍摄角度变化也按手指名称匹配。"
            "每指的颜色、材质、线条和饰品保持独立，不能交换、重复；只给图一清晰可见的指甲试戴。"
            "成图中去掉图二的文字和标签。以下逐指设计优先于补充要求。"
            + design_instructions
        )
    extra = user_prompt.strip()
    return f"{base} 甲面补充要求（只应用于指甲）：{extra}" if extra else base


def _read_fitting_photo(source) -> Image.Image:
    try:
        with Image.open(source) as photo:
            if photo.width * photo.height > 36_000_000:
                raise JimengError("图片像素过大，请缩小后重试", "invalid_input")
            return ImageOps.exif_transpose(photo).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise JimengError("无法读取试戴图片，请换一张 JPEG、PNG 或 WebP 图片重试", "invalid_input") from exc


def _fitting_size(size: tuple[int, int]) -> str:
    width, height = size
    if max(size) > 16 * min(size):
        raise JimengError("手照过窄，请换一张能看清手和指甲的照片", "invalid_input")
    scale = min(sqrt((1536 * 2048) / (width * height)), 4096 / max(size))
    return f"{round(width * scale)}x{round(height * scale)}"


def _matches_hand_framing(hand: Image.Image, generated: Image.Image) -> bool:
    # Downsample to focus on large-scale photo changes and tolerate local nail edits.
    size = (64, 64)
    difference = ImageChops.difference(hand.resize(size), generated.resize(size))
    mean_channel_difference = sum(ImageStat.Stat(difference).mean) / 3
    return mean_channel_difference <= 45


def _error_for(body: dict[str, Any], status_code: int) -> JimengError:
    error = body.get("error") if isinstance(body.get("error"), dict) else {}
    code = str(error.get("code") or body.get("code") or "")
    message = str(error.get("message") or body.get("message") or "").strip()
    if code == "ModelNotOpen" or "not activated" in message.lower():
        return JimengError(
            "即梦 / Seedream 图片模型未开通：请到火山方舟控制台开通「即梦AI-图片生成4.0」后重试",
            "provider_not_activated",
        )
    if code in {"InvalidEndpointOrModel.NotFound", "InvalidEndpointOrModel"}:
        return JimengError("即梦模型不可用：请检查 JIMENG_MODEL 是否已开通并有权限", "provider_model_missing")
    if code in {"AuthenticationError", "Unauthorized"} or status_code in (401, 403):
        return JimengError("即梦 / 火山方舟 API Key 无效或没有图片生成权限", "provider_auth")
    if code in {"AccountOverdue", "QuotaExceeded"} or "balance" in message.lower():
        return JimengError("即梦账户额度不足或已欠费，请充值后重试", "provider_quota")
    if message:
        return JimengError(f"即梦生成失败：{message}", "provider_error")
    return JimengError(f"即梦生成失败（HTTP {status_code}）", "provider_error")


def _request_headers() -> dict[str, str]:
    return {
        **trace_headers(),
        "Authorization": f"Bearer {settings.jimeng_api_key}",
        "Content-Type": "application/json",
    }


def _download_result(
    client: httpx.Client,
    url: str,
    job_id: str,
    hand: Image.Image,
) -> str | None:
    folder = _media_root() / "ai-tryon" / "results"
    folder.mkdir(parents=True, exist_ok=True)
    temp = folder / f"{job_id}-{uuid4().hex}.part"
    try:
        with client.stream("GET",url,headers={"Accept-Encoding":"identity"},timeout=remaining(90),
                           follow_redirects=True) as response:
            response.raise_for_status()
            size = response.headers.get("content-length","")
            if size.isdigit() and int(size)>MAX_IMAGE_BYTES:
                raise JimengError("试戴结果文件过大","output_too_large")
            with temp.open("xb") as dest:
                total=0
                for chunk in response.iter_bytes(65536):
                    remaining(90)
                    total+=len(chunk)
                    if total>MAX_IMAGE_BYTES:
                        raise JimengError("试戴结果文件过大","output_too_large")
                    dest.write(chunk)
        remaining(90)
        with Image.open(temp) as image:
            ext={"JPEG":".jpg","PNG":".png","WEBP":".webp"}.get(image.format)
        if not ext:
            raise JimengError("试戴结果格式错误","invalid_output")
        with _read_fitting_photo(temp) as generated:
            if not _matches_hand_framing(hand, generated):
                return None
        remaining(90)
        path=temp.with_suffix(ext)
        temp.replace(path)
        return _relative_url(path)
    finally:
        temp.unlink(missing_ok=True)


class FittingState(TypedDict, total=False):
    attempts: int
    image_url: str
    provider_id: str
    result_url: str | None


def _generate_fitting(client, payload, user_prompt, design_instructions, job_id, hand, record_attempt):
    def generate(state: FittingState):
        prompt = _prompt_for(user_prompt, retry=state["attempts"] > 0, design_instructions=design_instructions)
        attempts = state["attempts"] + 1
        record_attempt(attempts)
        record_call("tryon")
        response = client.post(
            f"{settings.jimeng_base_url.rstrip('/')}/images/generations",
            timeout=remaining(180), headers=_request_headers(), json={**payload, "prompt": prompt},
        )
        body = response.json() if response.content else {}
        if response.status_code >= 400 or body.get("error"):
            raise _error_for(body, response.status_code)
        items = body.get("data") or []
        if not items or not items[0].get("url"):
            raise JimengError("即梦返回成功但没有图片 URL", "missing_output")
        item = items[0]
        return {"attempts": attempts, "image_url": item["url"],
                "provider_id": str(item.get("request_id") or item.get("id") or job_id)}

    def inspect(state: FittingState):
        return {"result_url": _download_result(client, state["image_url"], str(job_id), hand)}

    graph = StateGraph(FittingState)
    graph.add_node("generate", generate)
    graph.add_node("inspect", inspect)
    graph.add_edge(START, "generate")
    graph.add_edge("generate", "inspect")
    graph.add_conditional_edges("inspect", lambda s: END if s["result_url"] or s["attempts"] >= 2 else "generate")
    result = graph.compile().invoke({"attempts": 0})
    if not result["result_url"]:
        raise JimengError("两次生成的结果都明显偏离原手照，请重新试戴。", "framing_mismatch")
    return result


# An interrupted provider request has an unknown outcome. Only submitted jobs
# can be claimed. A processing job that expires is finalized and refunded.
PROCESSING_TIMEOUT = timedelta(minutes=15)


def _renew_heartbeat(job_id):
    with SessionLocal.begin() as db:
        # Both heartbeat and expiry take the job lock first.
        active = db.execute(update(TryonJob).where(
            TryonJob.id == job_id, TryonJob.status == "processing",
        ).values(status="processing"))
        if active.rowcount != 1:
            return False
        db.execute(update(TryonHeartbeat).where(TryonHeartbeat.job_id == job_id).values(renewed_at=utcnow()))
        return True


@contextmanager
def _provider_heartbeat(job_id):
    stop = Event()

    def renew():
        while not stop.wait(30):
            try:
                if not _renew_heartbeat(job_id):
                    return
            except Exception:
                logging.getLogger(__name__).exception("Failed to renew try-on heartbeat")

    thread = Thread(target=renew, name=f"tryon-heartbeat-{job_id}", daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=1)


def _fail_processing(db, job_id, message, code):
    changed = db.execute(update(TryonJob).where(
        TryonJob.id == job_id, TryonJob.status == "processing",
    ).values(status="failed", finished_at=utcnow(), error_message=message[:1000]))
    if changed.rowcount == 1:
        job = db.get(TryonJob, job_id)
        diagnostics = db.get(TryonDiagnostics, job_id)
        if diagnostics is None:
            diagnostics = TryonDiagnostics(job_id=job_id)
            db.add(diagnostics)
        diagnostics.failure_code = code
        db.flush()
        refund_tryon_quota(db, job)
        db.execute(delete(TryonHeartbeat).where(TryonHeartbeat.job_id == job_id))
    db.commit()


def _expire_ai_tryon_jobs():
    cutoff = utcnow() - PROCESSING_TIMEOUT
    expired = func.coalesce(TryonHeartbeat.renewed_at, TryonJob.started_at, TryonJob.created_at) <= cutoff
    with SessionLocal() as db:
        stale = db.scalars(select(TryonJob.id).outerjoin(TryonHeartbeat).where(
            TryonJob.provider == "jimeng", TryonJob.status == "processing", expired,
        ).order_by(TryonJob.id).limit(50)).all()
        for job_id in stale:
            # SQLite ignores SELECT FOR UPDATE, so start with a conditional write.
            active = db.execute(update(TryonJob).where(
                TryonJob.id == job_id, TryonJob.status == "processing",
            ).values(status="processing"))
            if active.rowcount:
                job = db.get(TryonJob, job_id, with_for_update=True)
                heartbeat = db.get(TryonHeartbeat, job_id, with_for_update=True)
                last_seen = heartbeat.renewed_at if heartbeat else (job.started_at or job.created_at)
                if last_seen <= cutoff:
                    _fail_processing(db, job_id, "试戴任务已超时，请重新试戴", "worker_timeout")
                    continue
            db.commit()


def _resume_submitted(stop=None):
    with SessionLocal() as db:
        queued = db.scalars(select(TryonJob.id).where(
            TryonJob.provider == "jimeng", TryonJob.status == "submitted",
        ).order_by(TryonJob.id).limit(20)).all()
    for job_id in queued:
        if stop is not None and stop.is_set():
            return
        run_ai_tryon_job(job_id)


def recover_ai_tryon_jobs(stop=None):
    _expire_ai_tryon_jobs()
    _resume_submitted(stop)


@contextmanager
def tryon_recovery_worker():
    stop = Event()

    def expire():
        _expire_ai_tryon_jobs()
        folder=_media_root() / "ai-tryon" / "results"
        for temp in folder.glob("*.part"):
            if not temp.is_symlink() and temp.is_file() and temp.stat().st_mtime < time()-3600:
                temp.unlink(missing_ok=True)

    def poll(scan):
        while not stop.is_set():
            try:
                scan()
            except Exception:
                logging.getLogger(__name__).exception("Try-on recovery scan failed")
            stop.wait(30 if scan is expire else 4)

    # Provider I/O on a recovered job must not delay expiry of other jobs.
    threads = [
        Thread(target=poll, args=(expire,), name="tryon-expiry", daemon=True),
        Thread(target=poll, args=(lambda: _resume_submitted(stop),), name="tryon-recovery", daemon=True),
    ]
    for thread in threads:
        thread.start()
    try:
        yield
    finally:
        stop.set()
        for thread in threads:
            thread.join(timeout=1)


# The production image runs one uvicorn process. Contenders remain in SQL.
slots = BoundedSemaphore(2)


def run_ai_tryon_job(job_id: int) -> None:
    if not slots.acquire(blocking=False):
        return
    try:
        with budget(300):
            _process_job(job_id)
    finally:
        slots.release()


def _process_job(job_id: int) -> None:
    db: Session = SessionLocal()
    claimed = False
    try:
        claim = db.execute(update(TryonJob).where(
            TryonJob.id == job_id, TryonJob.status == "submitted", TryonJob.provider == "jimeng",
        ).values(status="processing", started_at=utcnow()))
        if claim.rowcount != 1:
            return
        job = db.get(TryonJob, job_id)
        diagnostics = db.get(TryonDiagnostics, job_id)
        if diagnostics is None:
            diagnostics = TryonDiagnostics(job_id=job_id)
            db.add(diagnostics)
        db.add(TryonHeartbeat(job_id=job_id, renewed_at=utcnow()))
        diagnostics.attempts = 0
        diagnostics.failure_code = None
        db.commit()
        claimed = True
        if not settings.jimeng_api_key:
            raise JimengError("服务端未配置 JIMENG_API_KEY", "configuration")
        if not job.hand_asset_url or not job.reference_asset_url:
            raise JimengError("缺少手照或美甲参考图", "missing_input")

        hand_path = _local_path(job.hand_asset_url)
        reference_path = _local_path(job.reference_asset_url)
        fidelity = job.fidelity_settings or {}
        user_prompt = str(fidelity.get("prompt", ""))
        design_instructions = str(fidelity.get("design_instructions") or "")
        hand = _read_fitting_photo(hand_path)
        payload = {
            "model": settings.jimeng_model,
            "image": [_data_uri(hand_path), _data_uri(reference_path)],
            "size": _fitting_size(hand.size),
            "response_format": "url",
            "watermark": False,
        }

        def record_attempt(attempts: int):
            active = db.execute(update(TryonJob).where(
                TryonJob.id == job_id, TryonJob.status == "processing",
            ).values(status="processing"))
            if active.rowcount != 1:
                raise JimengError("试戴任务已结束", "worker_timeout")
            diagnostics.attempts = attempts
            db.commit()

        with _provider_heartbeat(job_id), httpx.Client(timeout=180) as client:
            result = _generate_fitting(client, payload, user_prompt, design_instructions, job.id, hand, record_attempt)
        remaining(300)
        changed = db.execute(update(TryonJob).where(
            TryonJob.id == job_id, TryonJob.status == "processing",
        ).values(provider_job_id=result["provider_id"], result_asset_url=result["result_url"],
                 status="succeeded", finished_at=utcnow()))
        if changed.rowcount == 1:
            db.execute(delete(TryonHeartbeat).where(TryonHeartbeat.job_id == job_id))
        db.commit()
        if changed.rowcount != 1:
            _local_path(result["result_url"]).unlink(missing_ok=True)
    except Exception as exc:
        db.rollback()
        if not claimed:
            raise
        if isinstance(exc, JimengError):
            message, code = str(exc), exc.code or "unknown"
        else:
            message = f"AI 一键穿戴任务异常：{type(exc).__name__}"
            code = "provider_timeout" if isinstance(exc, httpx.TimeoutException) else "internal"
        _fail_processing(db, job_id, message, code)
    finally:
        db.close()
