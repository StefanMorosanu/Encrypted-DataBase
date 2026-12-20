"""SQLite database layer for the EncryptedDatabase project.

The database keeps the metadata of the encrypted files and of the
asymmetric key pairs used to encrypt them. The encrypted content itself
is stored on disk, in the layout defined by the storage module.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_info (
    version INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key_id TEXT NOT NULL UNIQUE,
    algorithm TEXT NOT NULL,
    key_size INTEGER NOT NULL,
    public_key_path TEXT NOT NULL,
    private_key_path TEXT NOT NULL,
    fingerprint TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id TEXT NOT NULL UNIQUE,
    original_filename TEXT NOT NULL,
    stored_path TEXT NOT NULL UNIQUE,
    encryption_method TEXT NOT NULL,
    key_id TEXT NOT NULL,
    original_size INTEGER NOT NULL,
    encrypted_size INTEGER NOT NULL,
    original_sha256 TEXT NOT NULL,
    encrypted_sha256 TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (key_id) REFERENCES keys (key_id)
);

CREATE INDEX IF NOT EXISTS idx_files_key_id ON files (key_id);
CREATE INDEX IF NOT EXISTS idx_files_original_filename
    ON files (original_filename);
"""

EXPECTED_COLUMNS = {
    "schema_info": {"version", "created_at"},
    "keys": {
        "id", "key_id", "algorithm", "key_size", "public_key_path",
        "private_key_path", "fingerprint", "created_at",
    },
    "files": {
        "id", "file_id", "original_filename", "stored_path",
        "encryption_method", "key_id", "original_size", "encrypted_size",
        "original_sha256", "encrypted_sha256", "created_at",
    },
}


class DatabaseError(Exception):
    """Raised when the database cannot be reached or is invalid."""


class DatabaseManager:
    """Manage the connection and the schema of the metadata database."""

    def __init__(self, db_path=config.DATABASE_PATH):
        """Initialize the manager with the path of the database file.

        Args:
            db_path: Path of the SQLite database file.
        """
        self.db_path = Path(db_path)

    def connect(self):
        """Open a new connection to the database.

        Foreign keys are enabled and rows are returned as sqlite3.Row
        objects so columns can be accessed by name.

        Returns:
            An open sqlite3.Connection.

        Raises:
            DatabaseError: If the connection cannot be opened.
        """
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self.db_path)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            return connection
        except (sqlite3.Error, OSError) as error:
            raise DatabaseError(
                f"Cannot connect to database {self.db_path}: {error}"
            ) from error

    def create_schema(self):
        """Create the tables and indexes if they do not exist yet.

        The schema version is recorded only the first time the schema
        is created.

        Raises:
            DatabaseError: If the schema cannot be created.
        """
        connection = self.connect()
        try:
            with connection:
                connection.executescript(SCHEMA)
                row = connection.execute(
                    "SELECT COUNT(*) FROM schema_info"
                ).fetchone()
                if row[0] == 0:
                    connection.execute(
                        "INSERT INTO schema_info (version, created_at) "
                        "VALUES (?, ?)",
                        (config.SCHEMA_VERSION, datetime.now().isoformat()),
                    )
        except sqlite3.Error as error:
            raise DatabaseError(f"Cannot create schema: {error}") from error
        finally:
            connection.close()

    def validate_connection(self):
        """Check that the database can be opened, read and written.

        A temporary table is written and read inside a transaction that
        is rolled back, so the database content is not changed.

        Returns:
            True if the database is reachable and usable.

        Raises:
            DatabaseError: If any of the checks fails.
        """
        connection = self.connect()
        try:
            result = connection.execute("PRAGMA integrity_check").fetchone()
            if result[0] != "ok":
                raise DatabaseError(f"Integrity check failed: {result[0]}")
            connection.execute("BEGIN")
            connection.execute(
                "CREATE TEMP TABLE connectivity_test (value TEXT)"
            )
            connection.execute(
                "INSERT INTO connectivity_test (value) VALUES ('ok')"
            )
            value = connection.execute(
                "SELECT value FROM connectivity_test"
            ).fetchone()[0]
            connection.rollback()
            if value != "ok":
                raise DatabaseError("Read/write test returned wrong value")
            return True
        except sqlite3.Error as error:
            raise DatabaseError(
                f"Database validation failed: {error}"
            ) from error
        finally:
            connection.close()

    def get_tables(self):
        """Return the names of the user tables of the database.

        Returns:
            A sorted list with the table names.
        """
        connection = self.connect()
        try:
            rows = connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            return [row["name"] for row in rows]
        finally:
            connection.close()

    def get_columns(self, table):
        """Return the column names of a table.

        Args:
            table: Name of the table.

        Returns:
            A set with the column names, empty if the table does not exist.

        Raises:
            DatabaseError: If the table is not part of the schema.
        """
        if table not in EXPECTED_COLUMNS:
            raise DatabaseError(f"Unknown table: {table}")
        connection = self.connect()
        try:
            rows = connection.execute(f"PRAGMA table_info({table})")
            return {row["name"] for row in rows.fetchall()}
        finally:
            connection.close()

    def validate_schema(self):
        """Check that every expected table and column exists.

        Returns:
            A list of problems found, empty if the schema is valid.
        """
        problems = []
        tables = self.get_tables()
        for table, columns in EXPECTED_COLUMNS.items():
            if table not in tables:
                problems.append(f"Missing table: {table}")
                continue
            missing = columns - self.get_columns(table)
            for column in sorted(missing):
                problems.append(f"Missing column: {table}.{column}")
        return problems

    def get_schema_version(self):
        """Return the version of the schema stored in the database.

        Returns:
            The schema version as an int, or None if it is not recorded.
        """
        connection = self.connect()
        try:
            row = connection.execute(
                "SELECT version FROM schema_info ORDER BY rowid LIMIT 1"
            ).fetchone()
            return row["version"] if row else None
        except sqlite3.Error:
            return None
        finally:
            connection.close()
