# Diwali Sales Analyst

A local AI agent that answers questions about festive retail sales in plain English. It writes SQL, shows the query and result, and builds an analysis report after human approval. The model runs on your own machine with Ollama.

![Chat interface](docs/chat.png)

## Features

- **Natural-language analysis** by gender, age, state, zone, occupation and product category
- **Transparent answers** with the generated SQL, a table and bar charts
- **Read-only SQL**, with errors returned to the model so it can correct them
- **Human approval** before the report is created
- **Streaming responses** and saved conversation state

## Architecture

```mermaid
flowchart LR
  UI[Web UI] -- Server-Sent Events --> API[FastAPI]
  API --> G[LangGraph agent]
  G <--> LLM[Ollama: Qwen3.5]
  G --> MCP[FastMCP tools]
  MCP --> DB[(DuckDB)]
  MCP --> R[HTML report]
  G --> CP[(SQLite checkpoints)]
```

**Stack:** Python, FastAPI, LangGraph, FastMCP, DuckDB, pandas, Ollama, Docker

## Getting started

Requires Python 3.12 and [Ollama](https://ollama.com).

```bash
git clone https://github.com/samad-majidi26/diwali-sales-agent.git
cd diwali-sales-agent
pip install -r requirements.txt
ollama pull qwen3.5:9b
mkdir -p data && cp sample_data/sample_sales.csv data/
uvicorn agent_graph:api --port 9000
```

Start Ollama before the app, then open http://127.0.0.1:9000.

## Example questions

- Which state has the highest sales?
- Show sales by product category.
- Which occupation spends the most?
- Create the full analysis report.

## Project structure

| File | Purpose |
|---|---|
| `agent_graph.py` | Agent workflow, approval and streaming API |
| `mcp_server.py` | SQL and report tools |
| `analysis.py` | Data cleaning and report charts |
| `app.py` | Database and system prompt |
| `index.html` | Web interface |
| `eval_ragas.py` | Evaluation with 20 reference questions |

## Evaluation

With the app running: `python eval_ragas.py`. It reports exact-number matches and Ragas scores.

## Data and limitations

The original dataset is not included. The sample data is randomly generated, so its results are not real findings. A small local model can misread a question, so check the SQL for important results.
