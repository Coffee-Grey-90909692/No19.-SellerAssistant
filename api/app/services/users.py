"""
    @Author: Grey
    @Time: 2026/12/30 周三
    @Desc: Provide user password, permission, and serialization services
    提供用户密码处理、权限管理与数据序列化服务
"""
import base64
import binascii
import hashlib
import hmac
import os

from app.models import UserRole, User

# 集中定义角色权限，避免不同接口出现权限规则不一致
ROLE_PERMISSIONS: dict[UserRole, dict[str, bool]] = {
    UserRole.OWNER: {
        "can_read": True,
        "can_edit": True,
        "can_manage_users": True,
        "can_confirm_ad_actions": True,
    },
    UserRole.OPERATOR: {
        "can_read": True,
        "can_edit": True,
        "can_manage_users": False,
        "can_confirm_ad_actions": True,
    },
    UserRole.VIEWER: {
        "can_read": True,
        "can_edit": False,
        "can_manage_users": False,
        "can_confirm_ad_actions": False,
    },
}

# PBKDF2 configuration.
# 密码哈希算法参数。
PASSWORD_HASH_ALGORITHM = "pbkdf2_sha256"
PASSWORD_HASH_ITERATIONS = 120_000
PASSWORD_SALT_LENGTH = 16

def user_permissions(user: User) -> dict[str, bool]:
    """
    根据用户的全局角色返回对应权限
    :param user:
    :return:
    """
    return ROLE_PERMISSIONS[user.role].copy()

def user_to_read(user: User) -> dict:
    """
    将 User ORM 对象转换为安全的响应数据
    :param user:
    :return:
    """
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "role": user.role,
        "status": user.status,
        "permissions": user_permissions(user),
        "last_login_at": user.last_login_at,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }

def hash_password(password: str) -> str:
    """
    使用 PBKDF2-HMAC-SHA256 和随机盐生成密码哈希
    :param password:
    :return:
    """
    salt = os.urandom(PASSWORD_SALT_LENGTH)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )

    salt_value = base64.b64encode(salt).decode("ascii")
    digest_value = base64.b64encode(digest).decode("ascii")

    return f"{PASSWORD_HASH_ALGORITHM}${salt_value}${digest_value}"

def verify_password(password: str, password_hash: str) -> bool:
    """
    使用数据库中保存的 PBKDF2 哈希验证密码
    :param password:
    :param password_hash:
    :return:
    """

    try:
        algorithm, salt_value, digest_value = password_hash.split("$", 2)

        if algorithm != PASSWORD_HASH_ALGORITHM:
            return False

        salt = base64.b64decode(salt_value, validate=True)
        expected_digest = base64.b64decode(digest_value, validate=True)

        if len(salt) != PASSWORD_SALT_LENGTH:
            return False

        actual_digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            PASSWORD_HASH_ITERATIONS,
        )

    except (ValueError, TypeError, binascii.Error):
        return False

    # 常量时间比较，降低时序侧信道泄露风险。
    return hmac.compare_digest(actual_digest, expected_digest)