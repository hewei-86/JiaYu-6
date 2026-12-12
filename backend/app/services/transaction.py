from contextlib import contextmanager
from sqlalchemy.orm import Session


@contextmanager
def transaction(db: Session):
    """Own the request session's existing transaction, including any auth reads."""
    try:
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise
