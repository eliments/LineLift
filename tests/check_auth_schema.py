import sqlite3
from pathlib import Path

schema = Path("src/data/schema_auth.sql").read_text(encoding="utf-8")

c = sqlite3.connect(":memory:")
c.executescript(schema)
print("Schema is valid.")
c.close()