from fastmcp import FastMCP
import app as core

mcp = FastMCP("diwali-sales")

@mcp.tool
def run_sql(query: str) -> str:
    """Run one read-only DuckDB SELECT on the sales table."""
    df = core.query(query).head(30)
    return df.to_csv(index=False) if len(df) else "Error: no rows. Check the filter values."

@mcp.tool
def create_report() -> str:
    """Create the full analysis report with all charts. Needs human approval."""
    css = "<meta charset='utf-8'><style>body{font-family:sans-serif;max-width:800px;margin:auto}table{width:100%}.bar{height:14px;background:#b4531f}</style><h1>Diwali sales analysis</h1>"
    (core.ROOT / "state").mkdir(exist_ok=True)
    (core.ROOT / "state/report.html").write_text(css + core.report(), encoding="utf-8")
    return "Report created."

if __name__ == "__main__":
    mcp.run()
