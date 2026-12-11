import sqlite3

conn = sqlite3.connect("complaints.db")
print("Tables:", conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table'").fetchall())
print("Categories:", conn.execute("SELECT * FROM categories").fetchall())
print("Users:", conn.execute("SELECT user_id, email, role FROM users").fetchall())
conn.close()