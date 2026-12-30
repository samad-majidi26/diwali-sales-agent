import json, os
from contextlib import asynccontextmanager
from typing import Annotated, TypedDict
import aiosqlite
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastmcp import Client
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command, interrupt
import app as core
from mcp_server import mcp

llm = ChatOpenAI(base_url=os.getenv("LLM_URL", "http://127.0.0.1:11434/v1"), api_key="none",
                 model=os.getenv("LLM_MODEL", "qwen3.5:9b"), temperature=0, reasoning_effort="none")
NEEDS_APPROVAL = {"create_report"} | ({"run_sql"} if os.getenv("APPROVE_SQL") == "1" else set())

class State(TypedDict):
    messages: Annotated[list, add_messages]
    errors: int

async def model(state):
    async with Client(mcp) as c:
        tools = [{"type": "function", "function": {"name": t.name, "description": t.description,
                  "parameters": t.inputSchema}} for t in await c.list_tools()]
    msgs = state["messages"]
    turns = [i for i, m in enumerate(msgs) if m.type == "human"]
    msgs = msgs[turns[-3:][0]:]
    return {"messages": [await llm.bind_tools(tools).ainvoke([SystemMessage(core.SYSTEM), *msgs])]}

async def run_tools(state):
    out, errors = [], state.get("errors", 0)
    for call in state["messages"][-1].tool_calls:
        if call["name"] in NEEDS_APPROVAL and interrupt({"tool": call["name"], "args": call["args"]}) != "yes":
            text = "The user rejected this action. Do not retry it."
        else:
            try:
                async with Client(mcp) as c:
                    text = (await c.call_tool(call["name"], call["args"])).content[0].text
            except Exception as e:
                text = f"Error: {e}"
        if text.startswith("Error"):
            errors += 1
            text += "\nCorrect the call and try again."
        out.append(ToolMessage(text[:6000], tool_call_id=call["id"], name=call["name"]))
    return {"messages": out, "errors": errors}

async def give_up(state):
    return {"messages": [AIMessage("I could not get a reliable result. Please rephrase the question.")]}

def build(saver):
    g = StateGraph(State)
    g.add_node("model", model)
    g.add_node("tools", run_tools)
    g.add_node("give_up", give_up)
    g.add_edge(START, "model")
    g.add_conditional_edges("model", lambda s: "tools" if s["messages"][-1].tool_calls else END, ["tools", END])
    g.add_conditional_edges("tools", lambda s: "give_up" if s["errors"] >= 3 else "model", ["model", "give_up"])
    g.add_edge("give_up", END)
    return g.compile(checkpointer=saver)

@asynccontextmanager
async def lifespan(api):
    (core.ROOT / "state").mkdir(exist_ok=True)
    async with aiosqlite.connect(core.ROOT / "state/checkpoints.sqlite") as db:
        api.state.graph = build(AsyncSqliteSaver(db))
        yield

api = FastAPI(lifespan=lifespan)
for path, fn in (("/", core.page), ("/dashboard", core.dashboard), ("/download", core.download)):
    api.add_api_route(path, fn, response_class=core.HTMLResponse) if path == "/" else api.add_api_route(path, fn)

def sse(kind, data):
    return f"event: {kind}\ndata: {json.dumps(data, default=str)}\n\n"

def config(thread):
    cfg = {"configurable": {"thread_id": thread}, "recursion_limit": 16}
    if os.getenv("LANGFUSE_SECRET_KEY"):
        from langfuse.langchain import CallbackHandler
        cfg["callbacks"] = [CallbackHandler()]
        cfg["metadata"] = {"langfuse_session_id": thread}
    return cfg

@api.get("/stream")
async def stream(thread: str, q: str = "", resume: str = ""):
    graph, cfg = api.state.graph, config(thread)

    async def events():
        try:
            waiting = (await graph.aget_state(cfg)).interrupts
            if waiting and not resume:
                yield sse("approval", waiting[0].value)
                return
            inp = Command(resume=resume) if resume else {"messages": [("user", q)], "errors": 0}
            async for mode, data in graph.astream(inp, cfg, stream_mode=["messages", "updates"]):
                if mode == "messages":
                    chunk, meta = data
                    if meta["langgraph_node"] == "model" and chunk.content:
                        yield sse("token", chunk.content)
                elif "__interrupt__" in data:
                    yield sse("approval", data["__interrupt__"][0].value)
                else:
                    for node, update in data.items():
                        for m in update["messages"]:
                            for call in getattr(m, "tool_calls", []):
                                yield sse("tool", f"{call['name']} {call['args'].get('query', '')}")
                            if m.type == "tool" and m.content == "Report created.":
                                yield sse("report", core.report())
                            elif m.type == "tool" and m.name == "run_sql" and not m.content.startswith("Error"):
                                yield sse("table", m.content)
                            if node == "give_up":
                                yield sse("token", m.content)
        except Exception as e:
            yield sse("token", f"{type(e).__name__}: {e}")
        finally:
            yield sse("done", "")

    return StreamingResponse(events(), media_type="text/event-stream")
