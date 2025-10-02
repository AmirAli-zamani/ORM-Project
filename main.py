import logging
from setting.database import Database

def main():
    logging.basicConfig(level=logging.DEBUG)

    db = Database("sqlite", role="admin")

    schema = {
        "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
        "username": "TEXT",
        "email": "TEXT"
    }
    db.create_table("users", schema)

    db.insert("users", {"username": "amirali", "email": "amirali@example.com"})
    print("After insert:", db.read("users"))

    db.update("users", {"username": "amirali"}, {"email": "new@example.com"})
    print("After update:", db.read("users"))

    db.delete("users", {"username": "amirali"})
    print("After delete:", db.read("users"))

if __name__ == "__main__":
    main()
