import logging
import json
from .observability import trace


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps(dict(timestamp=self.formatTime(record), level=record.levelname,
            logger=record.name, request_id=getattr(record, "request_id", ""),
            message=redact(record.getMessage())), ensure_ascii=False)

import re

FIELDS = re.compile(r'''(?i)(["']?(?:authorization|password|secret_key|api[_-]?key|access_token|private_key|sms_url|spug_sms_url|qwen_api_key|jimeng_api_key|admin_password|database_url)["']?\s*[:=]\s*["']?(?:bearer\s+)?)[^"'\s,&}]+''')
TOKENS = re.compile(r'(?i)sk-[a-z0-9._-]{12,}|(?<=://)[^/\s@]+@|(?<=/sms/)[\w-]{8,}|(?<!\d)1[3-9]\d{9}(?!\d)')


def redact(text):
    return TOKENS.sub('[hidden]', FIELDS.sub(r'\1[hidden]', text))


def install():
    original = logging.getLogRecordFactory()
    if getattr(original, 'protected', False):
        return

    def factory(*args, **kwargs):
        record = original(*args, **kwargs)
        record.request_id = trace.get()
        if record.name == 'uvicorn.access' and isinstance(record.args, tuple):
            record.args = tuple(redact(v) if isinstance(v,str) else v for v in record.args)
        else:
            record.msg, record.args = redact(record.getMessage()), ()
        if record.exc_info:
            record.exc_text = redact(logging.Formatter().formatException(record.exc_info))
        return record
    factory.protected = True
    logging.setLogRecordFactory(factory)

    app_logger = logging.getLogger("app")
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    app_logger.addHandler(handler)
    app_logger.propagate = False
    app_logger.setLevel(logging.INFO)
