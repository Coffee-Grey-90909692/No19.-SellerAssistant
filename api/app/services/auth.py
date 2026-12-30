"""
    @Author: Grey
    @Time: 2026/12/30 周三
    @Desc: Provide access token generation and authentication services
    提供访问 Token 签发与身份认证服务
"""
import base64
import hashlib
import hmac
import json
from datetime import datetime, UTC, timedelta
from typing import Any

from app.core.config import Settings, get_settings
from app.models import User, UserStatus


class AuthTokenError(ValueError):
    """
    表示访问 Token 或身份认证校验异常
    """

def create_access_token(
        user: User,
        settings: Settings
) -> str:
    """
    为通过身份验证的用户生成签名访问 Token
    :param user:
    :param settings:
    :return:
    """
    settings = settings or get_settings()

    expires_at = datetime.now(UTC) + timedelta(
        minutes=settings.auth_token_expire_minutes
    )

    # 只保存身份和过期信息，不将可变权限明细放入 Token
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "exp": int(expires_at.timestamp()),
    }

    encoded_payload = _base64url_encode(
        json.dumps(
            payload,
            separators=(",", ":"),
        ).encode("utf-8")
    )

    signature = _sign(
        encoded_payload,
        settings.auth_secret_key,
    )

    return f"{encoded_payload}.{signature}"

def parse_access_token(
        token: str,
        settings: Settings | None = None,
) -> dict[str, Any]:
    """
    验证访问 Token 的签名、 载荷与过期时间
    :param token:
    :param settings:
    :return:
    """
    settings = settings or get_settings()

    try:
        encoded_payload, signature = token.split(".", 1)

        if not encoded_payload or not signature:
            raise ValueError("Empty token component")

    except ValueError as exc:
        raise AuthTokenError("Token format is invalid") from exc

    # 先验证签名， 再解析和使用载荷
    expected_signature = _sign(
        encoded_payload,
        settings.auth_secret_key,
    )

    if not hmac.compare_digest(signature, expected_signature):
        raise AuthTokenError("Invalid signature")

    try:
        payload = json.loads(
            _base64url_decode(encoded_payload)
        )

        if not isinstance(payload, dict):
            raise ValueError("Token payload must be an object")

        expires_at = int(payload.get("exp", 0))


    except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AuthTokenError("Token payload is invalid") from exc

    # 拒绝已过期的 Token。
    if expires_at <= int(datetime.now(UTC).timestamp()):
        raise AuthTokenError("Token has expired")

    return payload

def ensure_user_can_login(user: User | None) -> User:
    """
    确认用户存在且账号处于启用状态。
    """
    if user is None:
        raise AuthTokenError("User not found")

    if user.status != UserStatus.ACTIVE:
        raise AuthTokenError("User is disabled")

    return user

def _sign(
        encoded_payload: str,
        secret_key: str
) -> str:
    """
    使用 HMAC - SHA256生成签名
    :param encoded_payload:
    :param secret_key:
    :return:
    """
    digest = hmac.new(
        secret_key.encode("utf-8"),
        encoded_payload.encode("utf-8"),
        hashlib.sha256
    ).digest()

    return _base64url_encode(digest)

def _base64url_encode(value: bytes) -> str:
    """
    使用不带填充符的 Base64URL 编码
    :return:
    """
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")

def _base64url_decode(value: str) -> bytes:
    """
    解码 Base64URL 数据
    :param value:
    :return:
    """
    padding = "=" * (-len(value) % 4)

    return base64.b64decode(
        value + padding,
        altchars=b"-_",
        validate=True,
    )