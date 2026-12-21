import json
from typing import TypedDict
from fastapi import HTTPException
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import ToolMessage

class AgentState(TypedDict):
    messages: list
    rounds: int


def make_graph(model, tools):
    registry = {t.name: t for t in tools}
    def think(state):
        response = model.invoke(state["messages"])
        return {"messages": [*state["messages"], response], "rounds": state["rounds"]+1}
    def act(state):
        observations = []
        for call in state["messages"][-1].tool_calls:
            try:
                value = registry[call["name"]].invoke(call["args"])
            except (KeyError, ValueError) as exc:
                value = {"error": str(exc)}
            observations.append(ToolMessage(content=json.dumps(value), tool_call_id=call["id"], name=call["name"]))
        return {"messages": state["messages"] + observations}
    def route(state):
        if not state["messages"][-1].tool_calls:
            return END
        if state["rounds"] >= 6:
            raise HTTPException(502, "tool round limit")
        return "tools"
    graph = StateGraph(AgentState)
    graph.add_node("model", think)
    graph.add_node("tools", act)
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", route)
    graph.add_edge("tools", "model")
    return graph.compile()
