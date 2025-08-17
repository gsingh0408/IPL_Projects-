import sqlite3

# connect to your database
conn = sqlite3.connect("ipl.db")
cursor = conn.cursor()

# list all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()

print("Tables in database:")
for t in tables:
    print(t[0])

# close connection
conn.close()
