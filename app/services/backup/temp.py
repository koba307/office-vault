"""Временные снимки данных перед изменениями и их автоматическая очистка."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import TempSnapshot

DEFAULT_TTL_SECONDS = 3600


async def make_snapshot(
    session: AsyncSession,
    *,
    entity_type: str,
    entity_id: UUID | str,
    payload: dict[str, Any],
    ttl_seconds: int = DEFAULT_TTL_SECONDS,
) -> TempSnapshot:
    """Создаёт снимок в текущей транзакции (без отдельного commit)."""
    snapshot = TempSnapshot(
        id=uuid4(),
        entity_type=entity_type,
        entity_id=str(entity_id),
        payload=payload,
        expires_at=datetime.now(UTC) + timedelta(seconds=ttl_seconds),
    )
    session.add(snapshot)
    await session.flush()
    return snapshot


async def cleanup_expired_snapshots(session: AsyncSession) -> int:
    """Удаляет просроченные снимки. Возвращает количество удалённых."""
    result = await session.execute(
        delete(TempSnapshot).where(TempSnapshot.expires_at <= datetime.now(UTC))
    )
    await session.commit()
    return int(result.rowcount or 0)


async def list_snapshots(session: AsyncSession, entity_type: str | None = None) -> list[TempSnapshot]:
    query = select(TempSnapshot).order_by(TempSnapshot.created_at.desc())
    if entity_type:
        query = query.where(TempSnapshot.entity_type == entity_type)
    return list((await session.execute(query)).scalars().all())
