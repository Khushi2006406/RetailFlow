import psycopg2

try:
    conn = psycopg2.connect(
        host="127.0.0.1",
        database="retaildb",
        user="retailuser",
        password="retailpass123",
        port=5433
    )

    print("PostgreSQL connection successful!")

    cursor = conn.cursor()
    cursor.execute("SELECT 1;")
    print("Test result:", cursor.fetchone())

    cursor.close()
    conn.close()

except Exception as e:
    print("Connection failed:", e)