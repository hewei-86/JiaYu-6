from __future__ import annotations

import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated
from urllib.parse import urlsplit

from app.observability import count as record_call, trace_headers
import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, SecretStr, StringConstraints, field_validator
from sqlalchemy import Table, update
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..models import PhonePassword, SmsChallenge, SmsSendLimit, User, UserIdentity, utcnow
from ..security import create_access_token, hash_password, verify_password
from ..serializers import user_public

router = APIRouter(prefix=f"{settings.api_prefix}/auth", tags=["auth"])
EXPIRES_IN = 300
RESEND_AFTER = 60
MAX_ATTEMPTS = 5
PHONE_DAILY_LIMIT = 5
IP_DAILY_LIMIT = 20
GLOBAL_DAILY_LIMIT = 300
PASSWORD_PHONE_LIMIT = 8
PASSWORD_IP_LIMIT = 30
PASSWORD_GLOBAL_LIMIT = 500
PASSWORD_WINDOW_SECONDS = 900
PASSWORD_ITERATIONS = 600_000
DUMMY_PASSWORD_HASH = hash_password(secrets.token_hex(16), iterations=PASSWORD_ITERATIONS)


class PhoneRequest(BaseModel):
    phone: str = Field(min_length=11, max_length=24)

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        phone = re.sub(r"[ \-]", "", value.strip()).removeprefix("+86")
        if not re.fullmatch(r"1[3-9][0-9]{9}", phone):
            raise ValueError("请输入有效的中国大陆手机号")
        return phone


class CodeRequest(PhoneRequest):
    code: str = Field(pattern=r"^[0-9]{6}$")


class PasswordLoginRequest(PhoneRequest):
    password: SecretStr


class PasswordResetRequest(CodeRequest):
    password: SecretStr


class MyPasswordRequest(BaseModel):
    code: str = Field(pattern=r"^[0-9]{6}$")
    password: SecretStr


class RegistrationRequest(PasswordResetRequest):
    nickname: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


def _digest(value: str) -> str:
    return hmac.digest(settings.secret_key.encode(), value.encode(), "sha256").hex()


def _ensure_row(db: Session, table: Table, primary_key: str, values: dict) -> None:
    if db.get_bind().dialect.name == "sqlite":
        statement = sqlite_insert(table).values(**values).on_conflict_do_nothing(index_elements=[primary_key])
    else:
        statement = mysql_insert(table).values(**values).on_duplicate_key_update({primary_key: table.c[primary_key]})
    db.execute(statement)


def _take_slot(db: Session, key: str, limit: int) -> bool:
    _ensure_row(db, SmsSendLimit.__table__, "key", {"key": key, "count": 0})
    result = db.execute(
        update(SmsSendLimit)
        .where(SmsSendLimit.key == key, SmsSendLimit.count < limit)
        .values(count=SmsSendLimit.count + 1)
    )
    return result.rowcount == 1


def _reserve_code(db: Session, phone: str, values: dict, now: datetime) -> bool:
    cutoff = now - timedelta(seconds=RESEND_AFTER)
    _ensure_row(db, SmsChallenge.__table__, "phone", {
        "phone": phone, "nonce": "", "digest": "", "sent_at": cutoff,
        "expires_at": cutoff, "attempts": 0, "ready": False,
    })
    result = db.execute(
        update(SmsChallenge)
        .where(SmsChallenge.phone == phone, SmsChallenge.sent_at <= cutoff)
        .values(**values)
    )
    return result.rowcount == 1


def _send_to_spug(url: str, phone: str, code: str) -> None:
    try:
        response = httpx.post(url, headers=trace_headers(), json={"to": phone, "code": code}, timeout=8.0)
        response.raise_for_status()
        result = response.json()
        if isinstance(result, dict) and str(result.get("code")) == "200":
            record_call("sms_ok")
            return
    except (httpx.HTTPError, ValueError, TypeError) as exc:
        import logging
        logging.getLogger(__name__).warning("SMS provider failed %s", type(exc).__name__)
    record_call("sms_failed")
    raise HTTPException(status_code=502, detail="短信服务暂时不可用，请稍后重试")


@router.post("/sms/send")
def send_code(payload: PhoneRequest, request: Request, db: Session = Depends(get_db)):
    url = settings.spug_sms_url.get_secret_value().strip()
    endpoint = urlsplit(url)
    if (
        endpoint.scheme != "https" or endpoint.netloc != "push.spug.cc"
        or not re.fullmatch(r"/sms/[A-Za-z0-9_-]+", endpoint.path) or endpoint.query or endpoint.fragment
    ):
        raise HTTPException(status_code=503, detail="短信登录服务尚未配置")

    phone = payload.phone
    now = utcnow()
    code = f"{secrets.randbelow(1_000_000):06d}"
    nonce = secrets.token_hex(16)
    if not _reserve_code(db, phone, {
        "nonce": nonce,
        "digest": _digest(f"otp:{phone}:{nonce}:{code}"),
        "sent_at": now,
        "expires_at": now + timedelta(seconds=EXPIRES_IN),
        "attempts": 0,
        "ready": False,
    }, now):
        db.rollback()
        raise HTTPException(status_code=429, detail="发送太频繁，请稍后重试")

    day = now.date().isoformat()
    ip = request.client.host if request.client else "unknown"
    budgets = (
        (f"{day}:global", GLOBAL_DAILY_LIMIT),
        (f"{day}:ip:{_digest(f'limit:{ip}')}", IP_DAILY_LIMIT),
        (f"{day}:phone:{_digest(f'limit-phone:{phone}')}", PHONE_DAILY_LIMIT),
    )
    if not all(_take_slot(db, key, limit) for key, limit in budgets):
        db.rollback()
        raise HTTPException(status_code=429, detail="今天的短信发送次数已达上限")
    db.commit()

    _send_to_spug(url, phone, code)
    db.execute(
        update(SmsChallenge).where(SmsChallenge.phone == phone, SmsChallenge.nonce == nonce).values(ready=True)
    )
    db.commit()
    return {"expires_in": EXPIRES_IN, "retry_after": RESEND_AFTER}


def _verified_phone_user(
    db: Session, payload: CodeRequest, *, registration_nickname: str | None = None,
) -> tuple[User, bool]:
    phone = payload.phone
    now = utcnow()
    challenge = db.get(SmsChallenge, phone)
    invalid = HTTPException(status_code=400, detail="验证码错误、已使用或已过期")
    if challenge is None:
        raise invalid
    candidate = _digest(f"otp:{phone}:{challenge.nonce}:{payload.code}")
    matches = hmac.compare_digest(candidate, challenge.digest)
    result = db.execute(
        update(SmsChallenge)
        .where(
            SmsChallenge.phone == phone,
            SmsChallenge.nonce == challenge.nonce,
            SmsChallenge.ready.is_(True),
            SmsChallenge.expires_at > now,
            SmsChallenge.attempts < MAX_ATTEMPTS,
        )
        .values(attempts=SmsChallenge.attempts + 1, ready=not matches)
    )
    if result.rowcount != 1 or not matches:
        db.commit()
        raise invalid

    identity = db.query(UserIdentity).filter_by(provider="phone", openid=phone).one_or_none()
    if identity is None:
        user = User(handle=f"@nail-{secrets.token_hex(8)}", nickname=registration_nickname or "甲语用户")
        db.add(user)
        db.flush()
        db.add(UserIdentity(user_id=user.id, provider="phone", openid=phone))
    else:
        if registration_nickname is not None:
            db.rollback()
            raise HTTPException(status_code=409, detail="该手机号已注册，可切换到短信登录或密码登录")
        user = db.get(User, identity.user_id)
    if user is None or user.status != "active":
        db.commit()
        raise HTTPException(status_code=403, detail="账号不可用")

    return user, identity is None


def _login_response(user: User, token: str, *, registered: bool = False) -> dict:
    return {
        "access_token": token,
        "token_type": "bearer",
        "registered": registered,
        "user": user_public(user),
    }


@router.post("/sms/verify")
def verify_code(payload: CodeRequest, db: Session = Depends(get_db)):
    user, registered = _verified_phone_user(db, payload)
    token = create_access_token(user.id, "user", auth_method="phone")
    db.commit()
    return _login_response(user, token, registered=registered)


def _set_password_and_login(
    db: Session, payload: PasswordResetRequest, *, registration_nickname: str | None = None,
) -> dict:
    password = payload.password.get_secret_value()
    if not 10 <= len(password) <= 128 or not password.strip():
        raise HTTPException(status_code=422, detail="请输入 10 至 128 个字符的密码")
    user, registered = _verified_phone_user(db, payload, registration_nickname=registration_nickname)
    credential = db.get(PhonePassword, user.id)
    if credential is None:
        credential = PhonePassword(user_id=user.id)
        db.add(credential)
    credential.password_hash = hash_password(password, iterations=PASSWORD_ITERATIONS)
    credential.version = secrets.token_hex(16)
    token = create_access_token(user.id, "user", auth_method="phone")
    db.commit()
    return _login_response(user, token, registered=registered)


@router.post("/password/reset")
def reset_password(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    return _set_password_and_login(db, payload)


def account_phone(db: Session, user_id: int) -> str | None:
    record = db.query(UserIdentity).filter_by(provider="phone", user_id=user_id).first()
    return record.openid if record else None


def _verified_account_phone(db: Session, current: User) -> str:
    phone = account_phone(db, current.id)
    if not phone:
        raise HTTPException(status_code=409, detail="该账号未绑定手机号")
    return phone


@router.post("/password/me/send")
def send_my_password_code(request: Request, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return send_code(PhoneRequest(phone=_verified_account_phone(db, current)), request, db)


@router.post("/password/me")
def change_my_password(
    payload: MyPasswordRequest, current: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    return _set_password_and_login(db, PasswordResetRequest(
        phone=_verified_account_phone(db, current), code=payload.code, password=payload.password,
    ))


@router.post("/register", status_code=201)
def register(payload: RegistrationRequest, db: Session = Depends(get_db)):
    return _set_password_and_login(db, payload, registration_nickname=payload.nickname)


@router.post("/password/login")
def password_login(payload: PasswordLoginRequest, request: Request, db: Session = Depends(get_db)):
    password = payload.password.get_secret_value()
    invalid = HTTPException(status_code=401, detail="手机号或密码错误")
    window = int(utcnow().replace(tzinfo=timezone.utc).timestamp()) // PASSWORD_WINDOW_SECONDS
    ip = request.client.host if request.client else "unknown"
    budgets = (
        (f"password:{window}:global", PASSWORD_GLOBAL_LIMIT),
        (f"password:{window}:ip:{_digest(f'limit:{ip}')}", PASSWORD_IP_LIMIT),
        (f"password:{window}:phone:{_digest(f'limit-phone:{payload.phone}')}", PASSWORD_PHONE_LIMIT),
    )
    if not all(_take_slot(db, key, limit) for key, limit in budgets):
        db.rollback()
        raise HTTPException(status_code=429, detail="密码尝试次数过多，请稍后重试或使用短信登录")
    db.commit()

    row = (
        db.query(User, PhonePassword)
        .join(PhonePassword, PhonePassword.user_id == User.id)
        .join(UserIdentity, UserIdentity.user_id == User.id)
        .filter(UserIdentity.provider == "phone", UserIdentity.openid == payload.phone)
        .one_or_none()
    )
    stored = row[1].password_hash if row else DUMMY_PASSWORD_HASH
    if not 10 <= len(password) <= 128 or not verify_password(password, stored) or row is None:
        raise invalid
    user, credential = row
    if user.status != "active":
        raise invalid
    token = create_access_token(
        user.id, "user", auth_method="password", password_version=credential.version,
    )
    return _login_response(user, token)
