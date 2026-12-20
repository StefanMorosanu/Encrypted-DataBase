# EncryptedDatabase - Phase 1

Database and storage layout design.

## Structure

```
phase1/
    config.py        paths and constants
    database.py      SQLite schema, connection and validation
    storage.py       folder layout for encrypted files and keys
    main.py          command line interface
    test_phase1.py   unit tests
```

After `init`, the data folder looks like this:

```
data/
    encrypted_database.db
    logs/
    storage/
        files/<year>/<month>/<file_id>.enc
        keys/public/<key_id>.pem
        keys/private/<key_id>.pem
```

## Database schema

`keys`: key_id, algorithm, key_size, public_key_path, private_key_path,
fingerprint, created_at

`files`: file_id, original_filename, stored_path, encryption_method,
key_id (foreign key to keys), original_size, encrypted_size,
original_sha256, encrypted_sha256, created_at

`schema_info`: version, created_at

## How to run

Only the Python standard library is needed (Python 3.8+).

```
cd phase1
python3 main.py init     # create folders and database schema
python3 main.py check    # validate connection, schema and storage
python3 main.py info     # show tables and storage paths
python3 -m unittest -v   # run the tests
```
