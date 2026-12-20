"""Configuration values for the EncryptedDatabase project.

This module defines the locations used by the application: the root
folder of the project, the SQLite database file and the directory tree
where encrypted files and keys are stored.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "encrypted_database.db"
STORAGE_DIR = DATA_DIR / "storage"
FILES_DIR = STORAGE_DIR / "files"
KEYS_DIR = STORAGE_DIR / "keys"
PUBLIC_KEYS_DIR = KEYS_DIR / "public"
PRIVATE_KEYS_DIR = KEYS_DIR / "private"
LOGS_DIR = DATA_DIR / "logs"

ENCRYPTED_EXTENSION = ".enc"
DEFAULT_ENCRYPTION_METHOD = "RSA-OAEP-SHA256+AES-256-GCM"
SCHEMA_VERSION = 1
