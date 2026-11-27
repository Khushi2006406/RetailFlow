import pandas as pd
import glob

files = glob.glob("data/*.csv")

if not files:
    print("No CSV file found!")
    exit()

df = pd.read_csv(files[0])

required = ["order_id", "order_date", "product", "region",
            "quantity", "unit_price", "customer_id"]

if not all(col in df.columns for col in required):
    print("Validation Failed: Missing columns")
elif df[required].isnull().any().any():
    print("Validation Failed: Missing values")
elif df["order_id"].duplicated().any():
    print("Validation Failed: Duplicate IDs")
elif (df["quantity"] <= 0).any() or (df["unit_price"] < 0).any():
    print("Validation Failed: Invalid values")
else:
    print("VALIDATION SUCCESSFUL")
    print("Total records:", len(df))