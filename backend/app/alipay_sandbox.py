import base64
import json
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import httpx
from Crypto.Hash import SHA256
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15

from .config import settings

GATEWAY = "https://openapi-sandbox.dl.alipaydev.com/gateway.do"
BEIJING = timezone(timedelta(hours=8))
QUERY_RESPONSE = re.compile(r'^\s*\{\s*"alipay_trade_query_response"\s*:\s*')


class SandboxError(Exception):
    pass


def _key(path: str, *, private: bool):
    try:
        content = Path(path).read_text(encoding="utf-8-sig").strip()
        raw = content if content.startswith("-----BEGIN ") else base64.b64decode("".join(content.split()), validate=True)
        key = RSA.import_key(raw)
        if key.has_private() != private or key.size_in_bits() < 2048:
            raise ValueError("invalid RSA key")
        return key
    except (OSError, ValueError, TypeError, IndexError) as exc:
        raise SandboxError("支付宝沙箱密钥配置不可用") from exc


def _signing_text(params: dict[str, str]) -> str:
    return "&".join(f"{name}={value}" for name, value in sorted(params.items()) if value)


def _params(method: str, business: dict, **extras: str) -> dict[str, str]:
    payload = {
        "app_id": settings.alipay_app_id, "method": method, "charset": "utf-8",
        "format": "JSON", "sign_type": "RSA2", "version": "1.0",
        "timestamp": datetime.now(BEIJING).strftime("%Y-%m-%d %H:%M:%S"),
        "biz_content": json.dumps(business, ensure_ascii=False, separators=(",", ":")),
        **{key: value for key, value in extras.items() if value},
    }
    digest = SHA256.new(_signing_text(payload).encode("utf-8"))
    signature = pkcs1_15.new(_key(settings.alipay_private_key_file, private=True)).sign(digest)
    payload["sign"] = base64.b64encode(signature).decode("ascii")
    return payload


def _verify(message: str, signature: str) -> bool:
    try:
        decoded = base64.b64decode(signature, validate=True)
        pkcs1_15.new(_key(settings.alipay_public_key_file, private=False)).verify(
            SHA256.new(message.encode("utf-8")), decoded,
        )
        return True
    except (ValueError, TypeError):
        return False


def _redirect_url(value: str, *, callback: bool = False) -> str:
    try:
        url = urlsplit(value)
        local = url.hostname in {"127.0.0.1", "localhost", "::1"}
        if (url.scheme == "https" or (not callback and local and url.scheme == "http")) and (
            url.hostname and not url.username and not url.password and not (callback and local)
        ):
            return value
    except ValueError:
        pass
    raise SandboxError("支付宝沙箱的返回地址或通知地址配置无效")


def checkout_url(order_id: str, price_cents: int) -> str:
    params = _params("alipay.trade.page.pay", {
        "out_trade_no": order_id,
        "product_code": "FAST_INSTANT_TRADE_PAY",
        "total_amount": f"{Decimal(price_cents) / 100:.2f}",
        "subject": "甲语月度会员 · 沙箱测试",
        "timeout_express": "30m",
    }, return_url=_redirect_url(settings.alipay_return_url),
        notify_url=_redirect_url(settings.alipay_notify_url, callback=True) if settings.alipay_notify_url else "")
    return GATEWAY + "?" + urlencode(params)


def verified_notification(params: dict[str, str]) -> bool:
    signature = params.get("sign", "")
    return bool(signature and params.get("sign_type", "RSA2") == "RSA2" and _verify(
        _signing_text({key: value for key, value in params.items() if key not in {"sign", "sign_type"}}),
        signature,
    ))


def query_trade(order_id: str) -> dict | None:
    params = _params("alipay.trade.query", {"out_trade_no": order_id})
    try:
        response = httpx.get(GATEWAY, params=params, timeout=httpx.Timeout(10.0, connect=4.0))
        response.raise_for_status()
        raw = response.content.decode("utf-8")
        body_start = QUERY_RESPONSE.match(raw)
        if not body_start:
            raise ValueError("missing trade response")
        body, body_end = json.JSONDecoder(parse_float=Decimal).raw_decode(raw, body_start.end())
        signature = json.loads(raw).get("sign", "")
        if not isinstance(body, dict) or not _verify(raw[body_start.end():body_end], signature):
            raise ValueError("invalid trade response signature")
        if body.get("sub_code") == "ACQ.TRADE_NOT_EXIST":
            return None
        if body.get("code") != "10000":
            raise ValueError("trade query rejected")
        return body
    except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
        raise SandboxError("暂时无法确认支付宝订单，请稍后重新查询") from exc
