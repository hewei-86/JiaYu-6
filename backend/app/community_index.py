"""Semantic index of public community posts. SQL is the source of truth."""
from hashlib import sha256
import logging

import httpx
from sqlalchemy.orm import Session

from .config import settings
from .db import SessionLocal
from .models import Look, Post, utcnow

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


def document(post: Post, look: Look) -> str:
    nails = look.nails or {}
    finishes = {
        FINISH_NAMES.get(nail.get("finish"), "") for hand in ("left", "right")
        for nail in (nails.get(hand) or []) if isinstance(nail, dict)
    }
    return "\n".join([
        post.title or "", (post.caption or "")[:2000], " ".join(post.tags or []),
        look.name or "", look.subtitle or "", SHAPE_NAMES.get(look.shape, look.shape or ""),
        " ".join(sorted(finishes - {""})),
    ])


def _fingerprint(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _collection_url() -> str:
    # A changed model or dimension gets a separate collection.
    namespace = f"{settings.community_embedding_model}:{settings.community_embedding_dimensions}"
    return f"{settings.qdrant_url.rstrip('/')}/collections/community_posts_v1_{_fingerprint(namespace)[:12]}"


def _embed(client: httpx.Client, texts: list[str]) -> list[list[float]]:
    response = client.post(
        f"{settings.qwen_base_url.rstrip('/')}/embeddings",
        headers={"Authorization": f"Bearer {settings.qwen_api_key.get_secret_value()}"},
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


def _upsert(client: httpx.Client, rows) -> None:
    texts = [document(post, look) for post, look in rows]
    vectors = _embed(client, texts)
    points = [
        {"id": post.id, "vector": vector, "payload": {"fingerprint": _fingerprint(text)}}
        for (post, _), text, vector in zip(rows, texts, vectors, strict=True)
    ]
    response = client.put(f"{_collection_url()}/points", params={"wait": "true"}, json={"points": points})
    response.raise_for_status()
    now = utcnow()
    for post, _ in rows:
        post.embedding_status, post.indexed_at = "indexed", now


def semantic_ranks(query: str, candidates) -> dict[int, int]:
    if not candidates or not enabled():
        return {}
    catalog = {post.id: (post, look) for post, look in candidates}
    try:
        with httpx.Client(timeout=httpx.Timeout(5.0, connect=1.5)) as client:
            url = _collection_url()
            collection = client.get(url)
            if collection.status_code == 404:
                return {}
            collection.raise_for_status()
            vector = _embed(client, [query[-2500:]])[0]
            response = client.post(f"{url}/points/query", json={
                "query": vector, "limit": RANK_LIMIT, "with_payload": True,
                "score_threshold": 0.35,
            })
            response.raise_for_status()
            ranks = {}
            for point in response.json()["result"]["points"]:
                post_id = point["id"]
                if post_id in catalog and (point.get("payload") or {}).get("fingerprint") == _fingerprint(
                    document(*catalog[post_id])
                ):
                    ranks[post_id] = len(ranks) + 1
            return ranks
    except INDEX_ERRORS as error:
        logger.warning("Community vector search unavailable (%s)", type(error).__name__)
        return {}


def sync_posts(*post_ids: int) -> None:
    if not post_ids or not enabled():
        return
    with SessionLocal() as db, httpx.Client(timeout=httpx.Timeout(8.0, connect=2.0)) as client:
        for post_id in post_ids:
            post = db.get(Post, post_id, with_for_update=True)
            if post is None:
                continue
            try:
                if post.status == "published" and post.visibility == "public":
                    look = db.get(Look, post.look_id)
                    if look is not None:
                        _ensure_collection(client)
                        _upsert(client, [(post, look)])
                else:
                    response = client.post(f"{_collection_url()}/points/delete",
                                           params={"wait": "true"}, json={"points": [post_id]})
                    if response.status_code != 404:
                        response.raise_for_status()
                    post.embedding_status, post.indexed_at = "hidden", None
            except INDEX_ERRORS as error:
                logger.warning("Community index sync failed for post %s (%s)", post_id, type(error).__name__)
                post.embedding_status, post.indexed_at = "failed", None
            db.commit()


def rebuild_public_index(db: Session) -> tuple[int, int]:
    indexed = failed = last_id = 0
    with httpx.Client(timeout=httpx.Timeout(8.0, connect=2.0)) as client:
        _ensure_collection(client)
        while True:
            rows = public_works(db).filter(Post.id > last_id).order_by(Post.id).limit(BATCH_SIZE).all()
            if not rows:
                return indexed, failed
            last_id = rows[-1][0].id
            try:
                _upsert(client, rows)
                indexed += len(rows)
            except INDEX_ERRORS as error:
                logger.warning("Community index batch failed (%s)", type(error).__name__)
                for post, _ in rows:
                    post.embedding_status, post.indexed_at = "failed", None
                failed += len(rows)
            db.commit()
