import json
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from app.services.orders import create_session, inspect_session, propose, revise, confirm
from app.agent.graph import make_graph
from app.tools.registry import session_tools

app = FastAPI(title="Retail Agent Lab")
app.post("/sessions")(create_session)
app.get("/sessions/{sid}")(inspect_session)
app.post("/sessions/{sid}/plan")(propose)
app.delete("/sessions/{sid}/plan/items/{item}")(revise)
app.post("/sessions/{sid}/confirm/{version}")(confirm)

class Message(BaseModel):
    text: str


@app.post("/sessions/{sid}/messages")
def chat(sid: str, message: Message):
    context = inspect_session(sid)["plan"]
    if not os.getenv("DEEPSEEK_API_KEY"):
        raise HTTPException(503, "DEEPSEEK_API_KEY missing")
    tools = session_tools(sid)
    model = ChatOpenAI(model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"), api_key=os.getenv("DEEPSEEK_API_KEY"),
                       base_url="https://api.deepseek.com", timeout=40, max_retries=1).bind_tools(tools)
    state = make_graph(model, tools).invoke({"messages": [
        SystemMessage(content="Local retail simulation. Use tools for facts. Quote only requested changes. Confirmations go through the explicit versioned endpoint. Current plan: "+json.dumps(context)),
        HumanMessage(content=message.text)], "rounds": 0})
    return {"answer": state["messages"][-1].content, "rounds": state["rounds"],
            "tools": [m.name for m in state["messages"] if isinstance(m, ToolMessage)]}
