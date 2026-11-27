
import csv
import random
from datetime import datetime, timedelta

random.seed(42)

products = {
    "Laptop": 45000,
    "Mobile": 20000,
    "Keyboard": 1200,
    "Mouse": 500,
    "Headphones": 2500
}

regions = ["North", "South", "East", "West"]

start_date = datetime(2026, 1, 1)

with open("data/retail_sales.csv", "w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "order_id",
        "order_date",
        "product",
        "region",
        "quantity",
        "unit_price",
        "customer_id"
    ])

    for i in range(1, 1001):
        product = random.choice(list(products.keys()))
        quantity = random.randint(1, 5)
        order_date = start_date + timedelta(
            days=random.randint(0, 300)
        )

        writer.writerow([
            1000 + i,
            order_date.strftime("%Y-%m-%d"),
            product,
            random.choice(regions),
            quantity,
            products[product],
            "CUST" + str(random.randint(1, 100))
        ])

print("Retail dataset created successfully!")
print("Total records: 1000")
