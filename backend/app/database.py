"""Database configuration and session management."""

from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# Connect args to improve SQLite concurrency handling.
connect_args = (
    {"check_same_thread": False, "timeout": 30}
    if "sqlite" in settings.database_url
    else {}
)

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True,
    connect_args=connect_args,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that provides a database session."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """Initialize database tables."""
    async with engine.begin() as conn:
        # Ensure model metadata is loaded before create_all.
        import app.models  # noqa: F401

        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text("PRAGMA journal_mode=WAL"))
        await conn.execute(text("PRAGMA busy_timeout=30000"))
        await conn.execute(text("PRAGMA foreign_keys=ON"))
        await conn.execute(
            text(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS note_chunks_fts USING fts5(
                    content,
                    content='note_chunks',
                    content_rowid='id'
                )
                """
            )
        )
        await conn.execute(
            text(
                """
                CREATE TRIGGER IF NOT EXISTS note_chunks_ai AFTER INSERT ON note_chunks
                BEGIN
                  INSERT INTO note_chunks_fts(rowid, content)
                  VALUES (new.id, new.content);
                END
                """
            )
        )
        await conn.execute(
            text(
                """
                CREATE TRIGGER IF NOT EXISTS note_chunks_ad AFTER DELETE ON note_chunks
                BEGIN
                  INSERT INTO note_chunks_fts(note_chunks_fts, rowid, content)
                  VALUES ('delete', old.id, old.content);
                END
                """
            )
        )
        await conn.execute(
            text(
                """
                CREATE TRIGGER IF NOT EXISTS note_chunks_au AFTER UPDATE ON note_chunks
                BEGIN
                  INSERT INTO note_chunks_fts(note_chunks_fts, rowid, content)
                  VALUES ('delete', old.id, old.content);
                  INSERT INTO note_chunks_fts(rowid, content)
                  VALUES (new.id, new.content);
                END
                """
            )
        )
        # Optional sqlite-vec acceleration table. Fallback logic uses note_chunk_embeddings.
        try:
            await conn.execute(
                text(
                    """
                    CREATE VIRTUAL TABLE IF NOT EXISTS note_chunks_vec USING vec0(
                        chunk_id INTEGER PRIMARY KEY,
                        embedding FLOAT[768]
                    )
                    """
                )
            )
        except Exception:
            # sqlite-vec may not be available in all environments.
            pass


async def reset_db() -> None:
    """Drop all tables and auxiliary indexes (used by tests)."""
    async with engine.begin() as conn:
        await conn.execute(text("DROP TRIGGER IF EXISTS note_chunks_ai"))
        await conn.execute(text("DROP TRIGGER IF EXISTS note_chunks_ad"))
        await conn.execute(text("DROP TRIGGER IF EXISTS note_chunks_au"))
        await conn.execute(text("DROP TABLE IF EXISTS note_chunks_fts"))
        await conn.execute(text("DROP TABLE IF EXISTS note_chunks_vec"))
        await conn.run_sync(Base.metadata.drop_all)


async def close_db() -> None:
    """Close database connections."""
    await engine.dispose()
