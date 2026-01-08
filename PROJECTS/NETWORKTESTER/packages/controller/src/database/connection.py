"""Database connection management for NetworkTester."""

import sqlite3
import os
import logging
from pathlib import Path
from typing import Optional
from contextlib import contextmanager

logger = logging.getLogger(__name__)

# Global connection pool (single connection for SQLite)
_connection: Optional[sqlite3.Connection] = None
_db_path: Optional[str] = None

# Default database location
DEFAULT_DB_PATH = os.environ.get(
    "NETWORKTESTER_DB_PATH",
    str(Path(__file__).parent.parent.parent / "data" / "networktester.db")
)


def get_db_path() -> str:
    """Get the database file path."""
    return _db_path or DEFAULT_DB_PATH


def get_connection() -> sqlite3.Connection:
    """Get or create database connection.

    Returns:
        sqlite3.Connection: Active database connection

    Raises:
        RuntimeError: If database not initialized
    """
    global _connection

    if _connection is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")

    return _connection


@contextmanager
def get_cursor():
    """Context manager for database cursor with auto-commit.

    Yields:
        sqlite3.Cursor: Database cursor

    Example:
        with get_cursor() as cursor:
            cursor.execute("SELECT * FROM test_runs")
            rows = cursor.fetchall()
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()


def init_database(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Initialize database connection and apply schema.

    Args:
        db_path: Optional path to database file. Uses default if not provided.

    Returns:
        sqlite3.Connection: Initialized database connection
    """
    global _connection, _db_path

    if _connection is not None:
        logger.warning("Database already initialized, closing existing connection")
        close_database()

    _db_path = db_path or DEFAULT_DB_PATH

    # Ensure directory exists
    db_dir = os.path.dirname(_db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir)
        logger.info(f"Created database directory: {db_dir}")

    # Create connection
    _connection = sqlite3.connect(_db_path, check_same_thread=False)
    _connection.row_factory = sqlite3.Row  # Enable dict-like row access

    # Enable foreign keys and WAL mode
    _connection.execute("PRAGMA foreign_keys = ON")
    _connection.execute("PRAGMA journal_mode = WAL")
    _connection.execute("PRAGMA wal_autocheckpoint = 1000")

    # Apply schema
    _apply_schema()

    logger.info(f"Database initialized at: {_db_path}")
    return _connection


def close_database():
    """Close database connection."""
    global _connection, _db_path

    if _connection is not None:
        _connection.close()
        _connection = None
        logger.info("Database connection closed")

    _db_path = None


def _apply_schema():
    """Apply database schema from SQL files."""
    schema_dir = Path(__file__).parent

    # Apply main schema
    schema_file = schema_dir / "schema.sql"
    if schema_file.exists():
        with open(schema_file, "r") as f:
            _connection.executescript(f.read())
        logger.debug("Applied main schema")

    # Apply migrations in order
    migrations_dir = schema_dir / "migrations"
    if migrations_dir.exists():
        migration_files = sorted(migrations_dir.glob("*.sql"))
        for migration_file in migration_files:
            # Check if migration already applied
            try:
                version = int(migration_file.stem.split("_")[0])
                cursor = _connection.execute(
                    "SELECT version FROM schema_version WHERE version = ?",
                    (version,)
                )
                if cursor.fetchone() is None:
                    # Apply migration
                    with open(migration_file, "r") as f:
                        _connection.executescript(f.read())
                    logger.info(f"Applied migration: {migration_file.name}")
            except (ValueError, sqlite3.Error) as e:
                logger.warning(f"Could not apply migration {migration_file.name}: {e}")

    _connection.commit()


def vacuum_database():
    """Vacuum database to reclaim space after deletions."""
    conn = get_connection()
    conn.execute("VACUUM")
    logger.info("Database vacuumed")


def get_database_stats() -> dict:
    """Get database statistics.

    Returns:
        dict: Database size and page information
    """
    conn = get_connection()

    page_count = conn.execute("PRAGMA page_count").fetchone()[0]
    page_size = conn.execute("PRAGMA page_size").fetchone()[0]
    size_bytes = page_count * page_size
    size_mb = size_bytes / (1024 * 1024)

    # Get max size from settings
    cursor = conn.execute("SELECT value FROM settings WHERE key = 'max_db_size_mb'")
    row = cursor.fetchone()
    max_size_mb = int(row[0]) if row else 500

    return {
        "path": _db_path,
        "size_bytes": size_bytes,
        "size_mb": round(size_mb, 2),
        "max_size_mb": max_size_mb,
        "usage_percent": round((size_mb / max_size_mb) * 100, 1),
        "page_count": page_count,
        "page_size": page_size,
    }
