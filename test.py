import sqlite3

conn = sqlite3.connect("employee.db")
cursor = conn.cursor()
cursor.execute("SELECT * FROM employee LIMIT 5;")
print(cursor.fetchall())
conn.close()
