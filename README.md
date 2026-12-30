# Diwali sales analyst
Local agent that answers questions about Diwali sales and reproduces the notebook's analysis.

```mermaid
flowchart LR
  UI[Web page] -- SSE --> API[FastAPI] --> G[LangGraph + checkpoints]
  G <--> O[Ollama]
  G -- approval + tools --> M[FastMCP: run_sql, create_report]
  M --> D[(DuckDB)]
```
Run: `pip install -r requirements.txt`, `ollama serve`, `uvicorn agent_graph:api --port 9000`.
Docker: `docker compose up --build`. Benchmark (20 questions): `python eval_ragas.py`.

#To run it in conda
conda activate ledger
uvicorn agent_graph:api --port 9000

http://127.0.0.1:9000