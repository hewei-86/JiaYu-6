from ..models import Look
from ..community_index import enqueue


def lock_look(db, look_id):
    return db.get(Look, look_id, with_for_update=True, populate_existing=True)


def stage_publication(db, post):
    db.add(post)
    db.flush()
    enqueue(db, post.id)
