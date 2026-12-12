from contextvars import ContextVar
from contextlib import contextmanager
from time import monotonic
import httpx

deadline = ContextVar('deadline', default=None)


@contextmanager
def budget(seconds):
    previous=deadline.get()
    end=monotonic()+seconds
    token=deadline.set(min(previous,end) if previous is not None else end)
    try:
        yield
    finally:
        deadline.reset(token)


def remaining(cap):
    end=deadline.get()
    seconds=cap if end is None else min(cap,end-monotonic())
    if seconds<=0:
        raise httpx.ReadTimeout('request deadline exceeded')
    return seconds
