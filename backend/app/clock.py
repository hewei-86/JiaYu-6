from datetime import UTC, datetime


def now_utc():
    return datetime.now(UTC)


def db_now():
    # Existing DATETIME columns store UTC without an offset.
    return now_utc().replace(tzinfo=None)


def iso_utc(value):
    if value is None:
        return None
    aware = value if value.tzinfo else value.replace(tzinfo=UTC)
    return aware.astimezone(UTC).isoformat().replace('+00:00', 'Z')
