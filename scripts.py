import sqlite3

conn = sqlite3.connect("users.db")

try:
    with conn:
        conn.execute("CREATE TABLE users (id, name, measurements, workout)")
        conn.execute(
            """INSERT INTO users VALUES (1, 'Austin', '{"gender": "male", "height": 6, "weight": 300}', 
            'incline treadmill for 45 minutes a day, speed 2.2 and incline 10')"""
        )
except sqlite3.OperationalError as e:
    print(e)

conn.close()
