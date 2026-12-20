"""Storage layout management for encrypted files and keys.

The storage tree has the following structure::

    data/
        encrypted_database.db
        logs/
        storage/
            files/<year>/<month>/<file_uuid>.enc
            keys/public/<key_id>.pem
            keys/private/<key_id>.pem
"""

import os
import uuid
from datetime import datetime
from pathlib import Path

import config


class StorageManager:
    """Create and describe the folder structure used to store files."""

    def __init__(self, storage_dir=config.STORAGE_DIR):
        """Initialize the manager with the root storage directory.

        Args:
            storage_dir: Root directory where files and keys are kept.
        """
        self.storage_dir = Path(storage_dir)
        self.files_dir = self.storage_dir / "files"
        self.keys_dir = self.storage_dir / "keys"
        self.public_keys_dir = self.keys_dir / "public"
        self.private_keys_dir = self.keys_dir / "private"

    def create_structure(self):
        """Create every directory of the storage layout if it is missing.

        The private keys directory is restricted so that only the
        current user can access it.

        Returns:
            A list with the paths of all the directories of the layout.
        """
        directories = [
            self.storage_dir,
            self.files_dir,
            self.keys_dir,
            self.public_keys_dir,
            self.private_keys_dir,
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
        os.chmod(self.private_keys_dir, 0o700)
        return directories

    def is_ready(self):
        """Check that all the storage directories exist and are writable.

        Returns:
            True if the layout is complete and writable, False otherwise.
        """
        directories = [
            self.files_dir,
            self.public_keys_dir,
            self.private_keys_dir,
        ]
        for directory in directories:
            if not directory.is_dir() or not os.access(directory, os.W_OK):
                return False
        return True

    @staticmethod
    def generate_file_id():
        """Generate a unique identifier for a stored file.

        Returns:
            A hexadecimal UUID4 string.
        """
        return uuid.uuid4().hex

    def build_file_path(self, file_id, date=None):
        """Build the path where an encrypted file will be saved.

        Files are grouped in subfolders by year and month so that a
        single directory does not grow too large.

        Args:
            file_id: Unique identifier of the file.
            date: Date used for the subfolders, the current date if None.

        Returns:
            The Path of the encrypted file inside the storage tree.
        """
        if date is None:
            date = datetime.now()
        folder = self.files_dir / f"{date:%Y}" / f"{date:%m}"
        return folder / f"{file_id}{config.ENCRYPTED_EXTENSION}"

    def prepare_file_path(self, file_id, date=None):
        """Build the path of an encrypted file and create its folder.

        Args:
            file_id: Unique identifier of the file.
            date: Date used for the subfolders, the current date if None.

        Returns:
            The Path of the encrypted file, with its parent folder created.
        """
        path = self.build_file_path(file_id, date)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def build_key_paths(self, key_id):
        """Build the paths of the public and private key files.

        Args:
            key_id: Identifier of the key pair.

        Returns:
            A tuple (public_key_path, private_key_path).
        """
        public_path = self.public_keys_dir / f"{key_id}.pem"
        private_path = self.private_keys_dir / f"{key_id}.pem"
        return public_path, private_path

    def relative_path(self, path):
        """Return a path relative to the storage root.

        Relative paths are saved in the database so that the project
        folder can be moved without breaking the stored entries.

        Args:
            path: Absolute path inside the storage tree.

        Returns:
            The path relative to the storage root, as a POSIX string.
        """
        return Path(path).relative_to(self.storage_dir).as_posix()

    def absolute_path(self, relative):
        """Convert a path saved in the database back to an absolute path.

        Args:
            relative: Path relative to the storage root.

        Returns:
            The absolute Path of the file.
        """
        return self.storage_dir / relative
