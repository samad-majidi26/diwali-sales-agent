from pathlib import Path
import numpy as np, pandas as pd

r, n = np.random.default_rng(1), 1000
pick = lambda *v: r.choice(v, n)
df = pd.DataFrame({
    "User_ID": r.integers(1, 400, n), "Cust_name": "Customer",
    "Product_ID": pick("P1", "P2", "P3", "P4"), "Gender": pick("F", "M"),
    "Age Group": pick("18-25", "26-35", "36-45"), "Age": r.integers(18, 46, n),
    "Marital_Status": pick(0, 1), "State": pick("Delhi", "Maharashtra", "Karnataka"),
    "Zone": pick("Central", "Western", "Southern"), "Occupation": pick("IT Sector", "Healthcare"),
    "Product_Category": pick("Food", "Clothing & Apparel"),
    "Orders": r.integers(1, 5, n), "Amount": r.integers(200, 24000, n)})
Path("sample_data").mkdir(exist_ok=True)
df.to_csv("sample_data/sample_sales.csv", index=False)