"""Unit tests for the database schema and the storage layout."""

import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from database import DatabaseManager, EXPECTED_COLUMNS
from storage import StorageManager


class DatabaseTests(unittest.TestCase):
    """Tests for the DatabaseManager class."""

    def setUp(self):
        """Create a temporary database for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.database = DatabaseManager(self.db_path)

    def tearDown(self):
        """Remove the temporary directory."""
        self.temp_dir.cleanup()

    def test_create_schema_creates_tables(self):
        """The schema creates every expected table."""
        self.database.create_schema()
        tables = set(self.database.get_tables())
        self.assertTrue(set(EXPECTED_COLUMNS).issubset(tables))

    def test_schema_is_valid(self):
        """A freshly created schema has no validation problems."""
        self.database.create_schema()
        self.assertEqual(self.database.validate_schema(), [])

    def test_create_schema_twice(self):
        """Creating the schema again keeps a single version row."""
        self.database.create_schema()
        self.database.create_schema()
        connection = self.database.connect()
        count = connection.execute(
            "SELECT COUNT(*) FROM schema_info"
        ).fetchone()[0]
        connection.close()
        self.assertEqual(count, 1)
        self.assertEqual(self.database.get_schema_version(), 1)

    def test_validate_connection(self):
        """The connectivity check passes on a working database."""
        self.database.create_schema()
        self.assertTrue(self.database.validate_connection())

    def test_missing_schema_is_reported(self):
        """An empty database reports the missing tables."""
        self.database.connect().close()
        problems = self.database.validate_schema()
        self.assertIn("Missing table: files", problems)

    def test_insert_file_metadata(self):
        """A file entry linked to a key can be inserted."""
        self.database.create_schema()
        now = datetime.now().isoformat()
        connection = self.database.connect()
        with connection:
            connection.execute(
                "INSERT INTO keys (key_id, algorithm, key_size, "
                "public_key_path, private_key_path, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                ("k1", "RSA", 2048, "keys/public/k1.pem",
                 "keys/private/k1.pem", now),
            )
            connection.execute(
                "INSERT INTO files (file_id, original_filename, stored_path, "
                "encryption_method, key_id, original_size, encrypted_size, "
                "original_sha256, encrypted_sha256, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                ("f1", "a.txt", "files/2026/12/f1.enc", "RSA", "k1",
                 10, 300, "aa", "bb", now),
            )
        row = connection.execute(
            "SELECT original_filename FROM files WHERE file_id = 'f1'"
        ).fetchone()
        connection.close()
        self.assertEqual(row["original_filename"], "a.txt")

    def test_file_with_unknown_key_is_rejected(self):
        """A file entry cannot reference a key that does not exist."""
        self.database.create_schema()
        connection = self.database.connect()
        with self.assertRaises(sqlite3.IntegrityError):
            with connection:
                connection.execute(
                    "INSERT INTO files (file_id, original_filename, "
                    "stored_path, encryption_method, key_id, original_size, "
                    "encrypted_size, original_sha256, encrypted_sha256, "
                    "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    ("f1", "a.txt", "files/f1.enc", "RSA", "missing",
                     1, 1, "a", "b", "now"),
                )
        connection.close()


class StorageTests(unittest.TestCase):
    """Tests for the StorageManager class."""

    def setUp(self):
        """Create a temporary storage root for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage = StorageManager(Path(self.temp_dir.name) / "storage")

    def tearDown(self):
        """Remove the temporary directory."""
        self.temp_dir.cleanup()

    def test_create_structure(self):
        """All the storage directories are created."""
        self.assertFalse(self.storage.is_ready())
        self.storage.create_structure()
        self.assertTrue(self.storage.is_ready())

    def test_build_file_path(self):
        """Encrypted files are placed in year and month folders."""
        date = datetime(2026, 12, 20)
        path = self.storage.build_file_path("abc", date)
        relative = self.storage.relative_path(path)
        self.assertEqual(relative, "files/2026/12/abc.enc")

    def test_prepare_file_path_creates_folder(self):
        """Preparing a path creates its parent folder."""
        path = self.storage.prepare_file_path("abc")
        self.assertTrue(path.parent.is_dir())

    def test_relative_and_absolute_paths(self):
        """A relative path converts back to the same absolute path."""
        path = self.storage.build_file_path("abc")
        relative = self.storage.relative_path(path)
        self.assertEqual(self.storage.absolute_path(relative), path)

    def test_key_paths(self):
        """Key files are placed in the public and private folders."""
        public, private = self.storage.build_key_paths("k1")
        self.assertEqual(public.parent.name, "public")
        self.assertEqual(private.parent.name, "private")
        self.assertEqual(public.name, "k1.pem")

    def test_generate_file_id_is_unique(self):
        """Generated file identifiers are different."""
        first = self.storage.generate_file_id()
        second = self.storage.generate_file_id()
        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
