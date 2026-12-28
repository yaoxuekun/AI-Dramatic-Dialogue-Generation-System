"""生成密码哈希并验证已有密码。"""

from passlib.context import CryptContext

# bcrypt_sha256 保留 UTF-8 密码超过 bcrypt 的 72 字节上限的内容。
# 继续验证数据库中已有的 bcrypt 哈希。
pwd_context = CryptContext(schemes=["bcrypt_sha256", "bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """
    对明文密码进行 Bcrypt 哈希加密

    :param plain_password: 明文密码（用户输入的原始密码）
    :return: 加密后的哈希字符串
    """
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证明文密码是否与哈希密码匹配。

    :param plain_password: 明文密码（用户登录时输入的密码）
    :param hashed_password: 加密后的哈希密码
    :return: True表示匹配，False表示不匹配
    """
    return pwd_context.verify(plain_password, hashed_password)
