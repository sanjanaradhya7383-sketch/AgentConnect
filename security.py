import hashlib
import secrets

from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import Agent


api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def generate_api_key():
    return secrets.token_urlsafe(32)


def hash_api_key(api_key):
    return hashlib.sha256(
        api_key.encode()
    ).hexdigest()


def get_current_agent(
    api_key: str = Depends(api_key_header),
    db: Session = Depends(get_db)
):
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="API key required"
        )

    key_hash = hash_api_key(api_key)

    agent = db.scalar(
        select(Agent).where(
            Agent.api_key_hash == key_hash
        )
    )

    if agent is None or not agent.is_active:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key or inactive agent"
        )

    return agent
