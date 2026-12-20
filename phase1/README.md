# EncryptedDatabase - Faza 1

Prima faza a proiectului. Aici am facut baza de date si structura de foldere unde o sa fie salvate fisierele criptate si cheile.

## Ce contine

- `config.py` - caile si constantele folosite in proiect
- `database.py` - creeaza baza de date SQLite si verifica daca schema e corecta
- `storage.py` - creeaza folderele pentru fisiere si chei
- `main.py` - programul principal cu comenzile
- `test_phase1.py` - testele

## Baza de date

Am folosit SQLite, pentru ca vine deja cu Python. Are 3 tabele:

- `keys` - informatii despre chei (id, algoritm, marime, unde e salvata cheia publica si cea privata)
- `files` - informatii despre fisiere (nume, metoda de criptare, id-ul cheii, marime, hash)
- `schema_info` - versiunea schemei

## Structura folderelor

```
data/
  encrypted_database.db
  storage/
    files/<an>/<luna>/<id>.enc
    keys/public/<key_id>.pem
    keys/private/<key_id>.pem
```

## Cum se ruleaza

Nu trebuie instalat nimic in plus, merge doar cu Python 3.

```
python3 main.py init
python3 main.py check
python3 main.py info
```

- `init` - creeaza baza de date si folderele
- `check` - verifica daca merge conexiunea si daca schema e ok
- `info` - afiseaza tabelele si caile

## Teste

```
python3 -m unittest test_phase1 -v
```
