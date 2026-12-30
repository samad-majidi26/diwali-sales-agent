import json, os, urllib.parse, urllib.request, uuid
from langchain_openai import ChatOpenAI
from ragas import EvaluationDataset, evaluate
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import FactualCorrectness, Faithfulness
from ragas.run_config import RunConfig
from analysis import ROOT, load

df = load()
gold = [("What are total sales?", f"Total sales are {df.Amount.sum()}."),
        ("What is the total number of orders?", f"Total orders are {df.Orders.sum()}.")]
for col, label in [("Gender", "gender"), ("Age_Group", "age group"), ("State", "state"), ("Zone", "zone"),
                   ("Occupation", "occupation"), ("Product_Category", "product category")]:
    for val, name in (("Amount", "sales"), ("Orders", "orders")):
        g = df.groupby(col)[val].sum()
        gold.append((f"Which {label} has the highest {name}? Give the total.",
                     f"{g.idxmax()} has the highest {name}: {g.max()}."))
    g = df.groupby(col).Amount.sum()
    gold.append((f"Which {label} has the lowest sales? Give the total.", f"{g.idxmin()} has the lowest sales: {g.min()}."))

rows, exact = [], 0
for q, ref in gold:
    url = "http://127.0.0.1:9000/stream?" + urllib.parse.urlencode({"thread": uuid.uuid4().hex, "q": q})
    answer, context, event = "", [], ""
    for line in urllib.request.urlopen(url, timeout=900):
        line = line.decode().strip()
        if line.startswith("event:"):
            event = line[7:]
        elif line.startswith("data:") and event == "token":
            answer += json.loads(line[5:])
        elif line.startswith("data:") and event == "tool":
            sql = json.loads(line[5:]).removeprefix("run_sql ")
            try:
                from app import query
                context.append(f"{sql}\n{query(sql).to_csv(index=False)}")
            except Exception:
                pass
    exact += ref.rsplit(" ", 1)[1].rstrip(".") in answer.replace(",", "")
    rows.append({"user_input": q, "response": answer, "reference": ref, "retrieved_contexts": context or [""]})

judge = LangchainLLMWrapper(ChatOpenAI(base_url=os.getenv("LLM_URL", "http://127.0.0.1:11434/v1"), api_key="none",
    model=os.getenv("JUDGE_MODEL", "qwen3.5:9b"), temperature=0, reasoning_effort="none"))
result = evaluate(EvaluationDataset.from_list(rows), metrics=[Faithfulness(), FactualCorrectness()],
                  llm=judge, run_config=RunConfig(max_workers=1, timeout=900))
result.to_pandas().to_csv(ROOT / "ragas_report.csv", index=False)
print(result, f"\nExact number match: {exact}/{len(gold)}\nSaved ragas_report.csv")
