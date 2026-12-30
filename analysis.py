"""The notebook's analysis as reusable code."""
from html import escape
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent

def load():
    df = pd.read_csv(next((ROOT / "data").glob("*.csv")), encoding="latin1")
    df = df.drop(columns=["Status", "unnamed1"], errors="ignore").dropna()
    df["Amount"] = df["Amount"].astype(int)
    df.columns = df.columns.str.replace(" ", "_")
    return df

def bars(title, s):
    top = s.max()
    rows = "".join(f'<tr><td>{escape(str(k))}</td><td style="width:60%"><div class="bar" style="width:{v / top * 100:.1f}%"></div></td><td>{v:,.0f}</td></tr>'
                   for k, v in s.items())
    return f"<h3>{title}</h3><table>{rows}</table>"

def report():
    df = load()
    by = lambda col, val="Amount", n=None: df.groupby(col)[val].sum().sort_values(ascending=False).head(n)
    count = lambda col: df[col].value_counts()
    age_gender = df.groupby(["Age_Group", "Gender"]).size()
    age_gender.index = [f"{a} {g}" for a, g in age_gender.index]
    married = df.groupby(["Marital_Status", "Gender"])["Amount"].sum()
    married.index = [f"Status {m}, {g}" for m, g in married.index]
    top = lambda col: ", ".join(map(str, by(col, n=3).index))
    summary = (f"<p>Highest sales by gender: <b>{by('Gender').index[0]}</b>. By age: <b>{by('Age_Group').index[0]}</b>. "
               f"Top states: <b>{top('State')}</b>. Top occupations: <b>{top('Occupation')}</b>. "
               f"Top categories: <b>{top('Product_Category')}</b>.</p>")
    charts = [("Buyers by gender (rows)", count("Gender")), ("Sales by gender", by("Gender")),
        ("Buyers by age group and gender", age_gender), ("Sales by age group", by("Age_Group")),
        ("Top 10 states by orders", by("State", "Orders", 10)), ("Top 10 states by sales", by("State", n=10)),
        ("Buyers by marital status", count("Marital_Status")), ("Sales by marital status and gender", married),
        ("Buyers by occupation", count("Occupation")), ("Sales by occupation", by("Occupation")),
        ("Orders rows by product category", count("Product_Category")), ("Top 10 categories by sales", by("Product_Category", n=10)),
        ("Top 10 products by orders", by("Product_ID", "Orders", 10))]
    return summary + "".join(bars(*c) for c in charts)
