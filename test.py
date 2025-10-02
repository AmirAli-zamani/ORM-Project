# import sqlite3

# # دیتابیس واقعی روی دیسک (نه in-memory)
# conn = sqlite3.connect("my_test.db")
# cur = conn.cursor()

# # ساخت جدول users
# cur.execute("""
# CREATE TABLE IF NOT EXISTS users (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#     username TEXT,
#     email TEXT
# )
# """)

# # درج دو رکورد
# cur.execute("INSERT INTO users (username, email) VALUES (?, ?)", ("amirali", "amirali@example.com"))
# cur.execute("INSERT INTO users (username, email) VALUES (?, ?)", ("amirali", "amirali@example.com"))

# conn.commit()

# # خوندن داده‌ها
# cur.execute("SELECT * FROM users")
# rows = cur.fetchall()
# print("Users:", rows)

# conn.close()

import sqlite3

conn = sqlite3.connect("my_test.db")
conn.row_factory = sqlite3.Row  # حالا هر ردیف مثل dict میشه
cur = conn.cursor()

cur.execute("SELECT * FROM users")
rows = [dict(r) for r in cur.fetchall()]
print(rows)
