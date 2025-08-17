import sqlite3

# connect to your IPL database (adjust filename if needed)
conn = sqlite3.connect("ipl.db")
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(deliveries);")
columns = cursor.fetchall()

print("Deliveries table columns:")
for col in columns:
    print(col[1])
