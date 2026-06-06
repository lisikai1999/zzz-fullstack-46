from datetime import datetime, timedelta


def ttl_expires_at(ttl_seconds: int) -> str:
    return (datetime.utcnow() + timedelta(seconds=ttl_seconds)).isoformat()


def is_expired(expires_at: str) -> bool:
    exp = datetime.fromisoformat(expires_at)
    return datetime.utcnow() > exp
