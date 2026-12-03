from database import get_db_connection


connection = get_db_connection()

if connection:
    try:
        cursor = connection.cursor()

        cursor.execute("SELECT DATABASE()")
        database_name = cursor.fetchone()[0]

        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()

        print("SUCCESS: Connected to MySQL!")
        print("Database:", database_name)
        print("Tables:")

        for table in tables:
            print("-", table[0])

        cursor.close()

    finally:
        connection.close()
else:
    print("FAILED: Could not connect to MySQL.")
    print("Check your .env settings and MySQL server.")