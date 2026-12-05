from datetime import datetime, timedelta, timezone
import jwt 
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from cryptography.fernet import Fernet
from app.core.config import settings
import os

ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
ALGORITHM = settings.ALGORITHM
SECRET_KEY = settings.SECRET_KEY
password_hasher = PasswordHasher()
cipher_suite = Fernet(settings.ENCRYPTION_KEY.encode("utf-8")) if settings.ENCRYPTION_KEY else None

def encrypt_password(plain_password: str) -> str:
    return password_hasher.hash(plain_password)

def decrypt_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return password_hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False

def create_access_token(data: dict,
                        expires_delta: timedelta | None=None) -> str:
    to_encode = data.copy()
    expire_minutes = (
        expires_delta if expires_delta is not None
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    expire = datetime.now(timezone.utc) + expire_minutes 
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_access_token(token: str) -> dict:
    return jwt.decode(token, SECRET_KEY, algorithm=ALGORITHM)

def encode_text(plain_text: str) -> str:
    if not plain_text:
        return ""
    return cipher_suite.encrypt(plain_text.encode("utf-8")).decode("utf-8")

def decode_text(encrypted_text: str) -> str:
    if not encrypted_text:
        return ""
    return cipher_suite.decrypt(encrypted_text.encode("utf-8")).decode("utf-8")

