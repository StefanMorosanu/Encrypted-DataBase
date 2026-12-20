"""Command line entry point for Phase 1 of EncryptedDatabase.

Available commands:

    init      create the storage layout and the database schema
    check     validate the database connection, schema and storage
    info      show the tables, columns and storage paths
"""

import argparse
import sys

import config
from database import DatabaseError, DatabaseManager
from storage import StorageManager


def init_project(database, storage):
    """Create the storage layout and the database schema.

    Args:
        database: DatabaseManager used to create the schema.
        storage: StorageManager used to create the directories.

    Returns:
        0 on success, 1 on failure.
    """
    try:
        for directory in storage.create_structure():
            print(f"[OK] Directory ready: {directory}")
        config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        database.create_schema()
        print(f"[OK] Database schema created: {database.db_path}")
    except (DatabaseError, OSError) as error:
        print(f"[ERROR] {error}")
        return 1
    return check_project(database, storage)


def check_project(database, storage):
    """Validate the database connectivity, the schema and the storage.

    Args:
        database: DatabaseManager to validate.
        storage: StorageManager to validate.

    Returns:
        0 if everything is ready for file insertion, 1 otherwise.
    """
    ok = True
    try:
        database.validate_connection()
        print("[OK] Database connection is valid")
        problems = database.validate_schema()
        if problems:
            ok = False
            for problem in problems:
                print(f"[ERROR] {problem}")
        else:
            version = database.get_schema_version()
            print(f"[OK] Database schema is valid (version {version})")
    except DatabaseError as error:
        ok = False
        print(f"[ERROR] {error}")

    if storage.is_ready():
        print("[OK] Storage layout is ready")
    else:
        ok = False
        print("[ERROR] Storage layout is missing, run: python main.py init")

    if ok:
        print("Ready for file insertion.")
        return 0
    return 1


def show_info(database, storage):
    """Print the database tables, their columns and the storage paths.

    Args:
        database: DatabaseManager to describe.
        storage: StorageManager to describe.

    Returns:
        0 on success, 1 on failure.
    """
    try:
        print(f"Database: {database.db_path}")
        for table in database.get_tables():
            if table == "sqlite_sequence":
                continue
            columns = ", ".join(sorted(database.get_columns(table)))
            print(f"  {table}: {columns}")
    except DatabaseError as error:
        print(f"[ERROR] {error}")
        return 1

    example_id = storage.generate_file_id()
    public_key, private_key = storage.build_key_paths("<key_id>")
    print(f"Storage root: {storage.storage_dir}")
    print(f"  Encrypted file example: {storage.build_file_path(example_id)}")
    print(f"  Public key path:  {public_key}")
    print(f"  Private key path: {private_key}")
    return 0


def build_parser():
    """Build the argument parser of the command line interface.

    Returns:
        A configured argparse.ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        description="EncryptedDatabase - Phase 1: database and storage setup"
    )
    parser.add_argument(
        "command",
        choices=["init", "check", "info"],
        help="action to perform",
    )
    return parser


def main(argv=None):
    """Run the command given on the command line.

    Args:
        argv: List of arguments, sys.argv is used if None.

    Returns:
        The exit code of the command.
    """
    args = build_parser().parse_args(argv)
    database = DatabaseManager()
    storage = StorageManager()
    commands = {
        "init": init_project,
        "check": check_project,
        "info": show_info,
    }
    return commands[args.command](database, storage)


if __name__ == "__main__":
    sys.exit(main())
