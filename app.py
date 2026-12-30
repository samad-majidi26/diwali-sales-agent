import duckdb
from fastapi.responses import FileResponse, HTMLResponse
from analysis import ROOT, load, report

con = duckdb.connect()
con.register("tmp", load())
con.execute("CREATE TABLE sales AS SELECT * FROM tmp")
con.execute("SET enable_external_access=false")

def query(sql):
    st = duckdb.extract_statements(sql)
    if len(st) != 1 or st[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only one SELECT statement is allowed")
    return con.cursor().execute(sql).df()

cols = ", ".join(f"{c[0]} {c[1]}" for c in con.execute("DESCRIBE sales").fetchall())
values = "\n".join(f"{c}: " + ", ".join(query(f"SELECT DISTINCT {c} FROM sales ORDER BY 1").iloc[:, 0].astype(str))
                   for c in ("Gender", "Age_Group", "Zone", "State", "Occupation", "Product_Category", "Marital_Status"))
SYSTEM = f"""You are a retail sales analyst for Diwali sales data. Get every number with run_sql; never guess.
Table sales: {cols}
Values:
{values}
Sales or revenue = SUM(Amount) in rupees. Orders = SUM(Orders). Buyers = COUNT(DISTINCT User_ID). Purchases = COUNT(*).
Gender is F or M. Marital_Status is 0 or 1; the data does not say which means married, so never assume it.
For comparisons GROUP BY one label column, return one number column, ORDER BY it and LIMIT 15.
After the result, state the key finding in one or two sentences. Use create_report for a full analysis."""

def page():
    return (ROOT / "index.html").read_text(encoding="utf-8")

def dashboard():
    return query("SELECT SUM(Amount) AS sales, SUM(Orders) AS orders, COUNT(DISTINCT User_ID) AS buyers FROM sales").to_dict("records")

def download():
    p = ROOT / "state/report.html"
    return FileResponse(p, filename=p.name) if p.exists() else HTMLResponse("Create the report first.", 404)
