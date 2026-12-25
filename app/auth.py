import hashlib, secrets
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy import select
from .database import SessionLocal
from .models import User

def get_db():  # one session per request, closed afterwards
    with SessionLocal() as db:
        yield db

def hash_password(password, salt=None):  # never store the real password
    salt = salt or secrets.token_hex(16)  # random text, so equal passwords differ
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000)
    return f"{salt}${digest.hex()}"

def check_password(password, saved):
    salt = saved.split("$")[0]
    return secrets.compare_digest(hash_password(password, salt), saved)

def current_user(header=Depends(HTTPBearer()), db=Depends(get_db)):
    user = db.scalar(select(User).where(User.token == header.credentials))
    if not user:
        raise HTTPException(401, "Invalid token")
    return user