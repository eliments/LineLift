import sqlite3

schema = open("src/data/schema_auth.sql", encoding="utf-8").read()

c = sqlite3.connect(":memory:")
c.executescript(schema)
print("1. loads ok")

c.executescript(schema)
print("2. runs twice ok")

tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("3. tables:", tables)

c.execute("PRAGMA foreign_keys = ON")
try:
    c.execute("INSERT INTO user_roles (user_id, role_id) VALUES (999, 999)")
    print("4. FAIL: foreign key not enforced")
except sqlite3.IntegrityError as e:
    print("4. foreign key enforced ok:", e)

c.execute("INSERT INTO users (username, full_name, pw_hash) VALUES ('Joseph','a','x')")
try:
    c.execute("INSERT INTO users (username, full_name, pw_hash) VALUES ('joseph','b','y')")
    print("5. FAIL: duplicate username allowed")
except sqlite3.IntegrityError as e:
    print("5. username unique ok:", e)