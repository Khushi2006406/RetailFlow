
import csv
import psycopg2

# Connect to PostgreSQL
import os

conn = psycopg2.connect(
    host="127.0.0.1",
    database="retaildb",
    user="retailuser",
    password="retailpass123",
    port=5433
)



cursor = conn.cursor()

# Create sales table
cursor.execute("""
CREATE TABLE IF NOT EXISTS retail_sales (
    order_id INTEGER PRIMARY KEY,
    order_date DATE,
    product VARCHAR(100),
    region VARCHAR(50),
    quantity INTEGER,
    unit_price NUMERIC(10,2),
    customer_id VARCHAR(50)
);
""")

# Load CSV data
with open("data/retail_sales.csv", "r") as file:
    reader = csv.DictReader(file)

    for row in reader:
        cursor.execute("""
            INSERT INTO retail_sales
            (order_id, order_date, product, region,
             quantity, unit_price, customer_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (order_id) DO NOTHING;
        """, (
            row["order_id"],
            row["order_date"],
            row["product"],
            row["region"],
            row["quantity"],
            row["unit_price"],
            row["customer_id"]
        ))

conn.commit()

cursor.execute("SELECT COUNT(*) FROM retail_sales")
count = cursor.fetchone()[0]

print("Data loaded successfully!")
print("Total records in PostgreSQL:", count)

cursor.close()
conn.close()
