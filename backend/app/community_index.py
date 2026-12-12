"""Semantic index of public community posts. SQL is the source of truth."""
from hashlib import sha256
import logging
from uuid import uuid4

from app.observability import count as record_call, trace_headers
import httpx
from contextlib import contextmanager
from datetime import timedelta
from threading import Event, Thread
from sqlalchemy import update, delete, select, or_, and_, func
from .models import IndexTask
from sqlalchemy.orm import Session

from .budget import budget, remaining
from .config import settings
from .db import SessionLocal
from .models import CommunityIndexPoint, Look, Post, utcnow

logger = logging.getLogger(__name__)
RANK_LIMIT = 20
BATCH_SIZE = 10
FINISH_NAMES = {
    "gloss": "亮面", "matte": "哑光", "french": "法式", "cat": "猫眼",
    "chrome": "金属镜面", "pearl": "珍珠贝母", "glitter": "亮片碎钻",
}
SHAPE_NAMES = {"almond": "杏仁形", "coffin": "梯形", "squoval": "方圆形", "square": "方形"}
INDEX_ERRORS = (httpx.HTTPError, ValueError, KeyError, TypeError)


def enabled() -> bool:
    return bool(settings.community_vector_enabled and settings.qdrant_url and settings.qwen_api_key.get_secret_value())


def public_works(db: Session):
    return db.query(Post, Look).join(Look, Post.look_id == Look.id).filter(
        Post.status == "published", Post.visibility == "public",
    )


def nail_finishes(nails) -> set[str]:
    if not isinstance(nails, dict):
        return set()
    return {
        nail["finish"]
        for hand in ("left", "right") if isinstance(nails.get(hand), list)
        for nail in nails[hand]
        if isinstance(nail, dict) and isinstance(nail.get("finish"), str)
    }


def document(post: Post, look: Look) -> str:
    finishes = {FINISH_NAMES[key] for key in nail_finishes(look.nails) if key in FINISH_NAMES}
    return "\n".join([
        post.title or "", (post.caption or "")[:2000], " ".join(post.tags or []),
        look.name or "", look.subtitle or "", SHAPE_NAMES.get(look.shape, look.shape or ""),
        " ".join(sorted(finishes)),
    ])


def _fingerprint(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _collection_name() -> str:
    # A changed model or dimension gets a separate collection.
    namespace = f"{settings.community_embedding_model}:{settings.community_embedding_dimensions}"
    return f"community_posts_v1_{_fingerprint(namespace)[:12]}"


def _collection_url() -> str:
    return f"{settings.qdrant_url.rstrip('/')}/collections/{_collection_name()}"


def _embed(client: httpx.Client, texts: list[str]) -> list[list[float]]:
    record_call("embedding")
    response = client.post(
        f"{settings.qwen_base_url.rstrip('/')}/embeddings",
        headers={**trace_headers(), "Authorization": f"Bearer {settings.qwen_api_key.get_secret_value()}"},
        timeout=remaining(8),
        json={"model": settings.community_embedding_model, "input": texts,
              "dimensions": settings.community_embedding_dimensions, "encoding_format": "float"},
    )
    response.raise_for_status()
    entries = sorted(response.json()["data"], key=lambda entry: entry["index"])
    if [entry["index"] for entry in entries] != list(range(len(texts))):
        raise ValueError("Embedding response does not match the input batch")
    vectors = [entry["embedding"] for entry in entries]
    if any(len(vector) != settings.community_embedding_dimensions for vector in vectors):
        raise ValueError("Unexpected embedding dimension")
    return vectors


def _ensure_collection(client: httpx.Client) -> None:
    url = _collection_url()
    response = client.get(url)
    if response.status_code == 404:
        response = client.put(url, json={
            "vectors": {"size": settings.community_embedding_dimensions, "distance": "Cosine"},
        })
        if response.status_code == 409:
            response = client.get(url)
    response.raise_for_status()


def _upsert(client: httpx.Client, documents: dict[int, str], point_ids: dict[int, str]) -> None:
    vectors = _embed(client, list(documents.values()))
    points = [
        {"id": point_ids[post_id], "vector": vector, "payload": {"post_id": post_id, "fingerprint": _fingerprint(text)}}
        for (post_id, text), vector in zip(documents.items(), vectors, strict=True)
    ]
    response = client.put(f"{_collection_url()}/points", params={"wait": "true"}, json={"points": points})
    response.raise_for_status()


def semantic_points(query: str) -> list[tuple[int, int | str, str]]:
    if not enabled():
        return []
    try:
        with budget(5), httpx.Client(headers=trace_headers(), timeout=httpx.Timeout(remaining(5), connect=remaining(1.5))) as client:
            url = _collection_url()
            collection = client.get(url,timeout=remaining(3))
            if collection.status_code == 404:
                return []
            collection.raise_for_status()
            vector = _embed(client, [query[-2500:]])[0]
            size = RANK_LIMIT * 2
            search = {"query": vector, "limit": size, "with_payload": True, "score_threshold": 0.35}
            hits, seen = [], set()
            for _ in range(3):
                response = client.post(f"{url}/points/query", json=search,timeout=remaining(3))
                response.raise_for_status()
                batch = response.json()["result"]["points"][:size]
                for point in batch:
                    payload = point.get("payload") or {}
                    point_id = point["id"]
                    post_id = payload.get("post_id", point_id)
                    if isinstance(post_id, int) and isinstance(payload.get("fingerprint"), str):
                        hits.append((post_id, point_id, payload["fingerprint"]))
                        seen.add(post_id)
                if len(batch) < size or len(seen) >= RANK_LIMIT or not seen:
                    break
                # A crashed operation can leave an unreferenced point. Skip already represented
                # posts on the next page so many copies of one work cannot occupy every result.
                search["filter"] = {"must_not": [
                    {"key": "post_id", "match": {"any": sorted(seen)}}, {"has_id": sorted(seen)},
                ]}
            return hits
    except INDEX_ERRORS as error:
        logger.warning("Community vector search unavailable (%s)", type(error).__name__)
        return []


def current_points(db: Session, hits) -> list:
    post_ids = {post_id for post_id, _, _ in hits}
    if not post_ids:
        return []
    current = dict(db.query(CommunityIndexPoint.post_id, CommunityIndexPoint.point_id).filter(
        CommunityIndexPoint.collection == _collection_name(), CommunityIndexPoint.post_id.in_(post_ids)).all())
    # Existing installations have numeric point IDs until each post is reindexed.
    return [hit for hit in hits if hit[1] == current.get(hit[0], hit[0])]


def semantic_ranks(query: str, candidates, points=None) -> dict[int, int]:
    if not candidates:
        return {}
    points = semantic_points(query) if points is None else points
    catalog = {post.id: (post, look) for post, look in candidates}
    ranks = {}
    for key, _, fingerprint in points:
        if key not in ranks and key in catalog and fingerprint == _fingerprint(document(*catalog[key])):
            ranks[key] = len(ranks) + 1
            if len(ranks) == RANK_LIMIT:
                break
    return ranks


def _snapshot(db: Session, post_ids) -> dict[int, str | None]:
    visible = {post.id: document(post, look) for post, look in
               public_works(db).populate_existing().filter(Post.id.in_(post_ids)).all()}
    return {post_id: visible.get(post_id) for post_id in post_ids}


def _sync_batch(db: Session, client: httpx.Client, post_ids, *, collection_ready=False) -> tuple[int, int]:
    indexed = failed = 0
    pending = sorted(set(post_ids))
    for _ in range(3):
        if not pending:
            break
        documents = _snapshot(db, pending)
        original_points = dict(db.query(CommunityIndexPoint.post_id, CommunityIndexPoint.point_id).filter(
            CommunityIndexPoint.collection == _collection_name(), CommunityIndexPoint.post_id.in_(pending)).all())
        db.rollback()
        active = {key: text for key, text in documents.items() if text is not None}
        point_ids = {key: str(uuid4()) for key in active}
        uploaded = False
        if active:
            try:
                if not collection_ready:
                    _ensure_collection(client)
                    collection_ready = True
                _upsert(client, active, point_ids)
                uploaded = True
            except INDEX_ERRORS as error:
                logger.warning("Community index upsert failed (%s)", type(error).__name__)

        # Each upload gets an immutable ID. Only a validated SQL pointer makes it searchable.
        # Taking a short write lock first provides the same ordering on SQLite and MySQL.
        db.execute(update(Post).where(Post.id.in_(pending)).values(
            embedding_status=Post.embedding_status, updated_at=Post.updated_at))
        current = _snapshot(db, pending)
        pointers = {p.post_id: p for p in db.query(CommunityIndexPoint).filter(
            CommunityIndexPoint.collection == _collection_name(), CommunityIndexPoint.post_id.in_(pending)).all()}
        retry = []
        obsolete = set()
        for key, text in documents.items():
            if current[key] != text:
                if key in point_ids:
                    obsolete.add(point_ids[key])
                retry.append(key)
                continue
            previous = pointers.get(key)
            if text is not None and not uploaded:
                obsolete.add(point_ids[key])
                if previous and previous.point_id != original_points.get(key):
                    # A concurrent worker completed successfully while our provider call failed.
                    # Preserve its status and timestamp while reporting our failed rebuild attempt.
                    failed += 1
                    continue
                status = "failed"
            else:
                obsolete.add(key)  # Legacy numeric IDs are never reused by new writers.
                if previous:
                    obsolete.add(previous.point_id)
                if text is None:
                    status = "hidden"
                    if previous:
                        db.delete(previous)
                else:
                    status = "indexed"
                    if previous:
                        previous.point_id = point_ids[key]
                    else:
                        db.add(CommunityIndexPoint(post_id=key, collection=_collection_name(), point_id=point_ids[key]))
            db.execute(update(Post).where(Post.id == key).values(
                embedding_status=status, indexed_at=utcnow() if status == "indexed" else None,
                updated_at=Post.updated_at))
            indexed += status == "indexed"
            failed += status == "failed"
        cleanup = None
        if obsolete:
            cleanup = IndexTask(obsolete=list(obsolete),collection=_collection_name(),due=utcnow()+timedelta(minutes=2))
            db.add(cleanup)
            db.flush()
            cleanup_id = cleanup.id
        db.commit()
        if obsolete:
            try:
                response = client.post(f"{_collection_url()}/points/delete", params={"wait": "true"},
                                       json={"points": list(obsolete)})
                if response.status_code != 404:
                    response.raise_for_status()
                db.execute(delete(IndexTask).where(IndexTask.id==cleanup_id))
                db.commit()
            except INDEX_ERRORS as error:
                logger.warning("Community obsolete point cleanup failed (%s)", type(error).__name__)
        pending = retry
    failed += len(pending)
    return indexed, failed


def sync_posts(*post_ids: int) -> None:
    if not post_ids or not enabled():
        return
    with SessionLocal() as db, httpx.Client(timeout=httpx.Timeout(8.0, connect=2.0)) as client:
        for offset in range(0, len(post_ids), BATCH_SIZE):
            _sync_batch(db, client, post_ids[offset:offset + BATCH_SIZE])


def rebuild_public_index(db: Session) -> tuple[int, int]:
    indexed = failed = last_id = 0
    db.rollback()
    with httpx.Client(timeout=httpx.Timeout(8.0, connect=2.0)) as client:
        _ensure_collection(client)
        while True:
            ids = [post_id for (post_id,) in public_works(db).with_entities(Post.id)
                   .filter(Post.id > last_id).order_by(Post.id).limit(BATCH_SIZE).all()]
            if not ids:
                db.rollback()
                return indexed, failed
            last_id = ids[-1]
            done, errors = _sync_batch(db, client, ids, collection_ready=True)
            indexed += done
            failed += errors


wake_index = Event()


def enqueue(db, *ids):
    for post_id in set(ids):
        db.add(IndexTask(post_id=post_id))


def consume_one(db,client):
    now=utcnow()
    row=db.scalar(select(IndexTask).where(IndexTask.due<=now)
                  .order_by(IndexTask.due,IndexTask.id).limit(1))
    if not row:
        db.rollback()
        return False
    task_id, post_id, obsolete, collection, attempt = row.id,row.post_id,row.obsolete,row.collection,row.attempts+1
    token=uuid4().hex
    claimed=db.execute(update(IndexTask).where(IndexTask.id==task_id,IndexTask.due<=now)
                       .values(lease=token,due=now+timedelta(minutes=3),attempts=attempt))
    db.commit()
    if not claimed.rowcount:
        return True
    owned=and_(IndexTask.id==task_id,IndexTask.lease==token)
    try:
        if obsolete:
            if collection != _collection_name():
                raise ValueError('collection changed')
            response=client.post(f"{_collection_url()}/points/delete",params={"wait":"true"},json={"points":obsolete})
            if response.status_code!=404:
                response.raise_for_status()
        else:
            _,failed=_sync_batch(db,client,[post_id])
            if failed:
                raise RuntimeError('index not confirmed')
        db.execute(delete(IndexTask).where(owned))
    except Exception as error:
        db.rollback()
        delay=min(3600,5*2**min(attempt-1,10))
        logger.warning('Index task %s attempt %s failed: %s',task_id,attempt,type(error).__name__)
        db.execute(update(IndexTask).where(owned).values(lease=None,error=type(error).__name__,
                                                        due=utcnow()+timedelta(seconds=delay)))
    db.commit()
    return True


def inspect_index(db, after, repair=False):
    pointer=CommunityIndexPoint
    visible=and_(Post.status=='published',Post.visibility=='public')
    rows=db.query(Post.id).outerjoin(pointer,and_(pointer.post_id==Post.id,pointer.collection==_collection_name())).filter(
        Post.id>after,or_(and_(visible,or_(pointer.point_id.is_(None),Post.embedding_status!='indexed')),
                          and_(~visible,pointer.point_id.is_not(None)))).order_by(Post.id).limit(100).all()
    ids=[r[0] for r in rows]
    if repair and ids:
        pending=set(db.scalars(select(IndexTask.post_id).where(IndexTask.post_id.in_(ids))))
        enqueue(db,*(set(ids)-pending))
        db.flush()
    return dict(ids=ids,next_after=ids[-1] if len(ids)==100 else None,
                pending=db.query(IndexTask).count(),failed=db.query(IndexTask).filter(IndexTask.error.is_not(None)).count())


@contextmanager
def index_worker():
    stop=Event()
    def poll():
        with httpx.Client(timeout=httpx.Timeout(8,connect=2)) as client:
            while not stop.is_set():
                try:
                    with SessionLocal() as db:
                        if consume_one(db,client):
                            continue
                except Exception:
                    logger.exception('Index worker iteration failed')
                wake_index.wait(3)
                wake_index.clear()
    worker=Thread(target=poll,daemon=True,name='community-index')
    if enabled():
        worker.start()
    try:
        yield
    finally:
        stop.set()
        wake_index.set()
        if worker.is_alive():
            worker.join(timeout=2)
