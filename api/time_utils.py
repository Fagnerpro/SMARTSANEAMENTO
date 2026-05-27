from __future__ import annotations

from datetime import UTC, datetime


def utc_now() -> datetime:
    """Retorna datetime timezone-aware em UTC."""
    return datetime.now(UTC)


def utc_from_timestamp(timestamp: int | float) -> datetime:
    """Converte timestamp Unix para datetime timezone-aware em UTC."""
    return datetime.fromtimestamp(timestamp, UTC)


def isoformat_z(value: datetime) -> str:
    """Serializa datetime em ISO8601 terminando com Z."""
    return value.astimezone(UTC).replace(tzinfo=None).isoformat() + "Z"
