from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def get_fernet() -> Fernet:
    if not settings.google_token_encryption_key:
        raise RuntimeError("Missing GOOGLE_TOKEN_ENCRYPTION_KEY environment variable.")

    return Fernet(settings.google_token_encryption_key.encode("utf-8"))


def encrypt_token(token: str | None) -> str | None:
    if token is None:
        return None

    return get_fernet().encrypt(token.encode("utf-8")).decode("utf-8")


def decrypt_token(token: str | None) -> str | None:
    if token is None:
        return None

    try:
        return get_fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError("Stored Google token cannot be decrypted.") from exc
