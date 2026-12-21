import json
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, HumanMessage
from app.api.main import app
from app.agent.graph import make_graph
from app.tools.policy import policy
from app.database.store import initialize, connect


def main(online=False):
    initialize()
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT VERSION()")
        db_version = cur.fetchone()[0]
    with TestClient(app) as client:
        def req(method, path, **kwargs):
            resp = client.request(method, path, **kwargs)
            resp.raise_for_status()
            return resp.json()
        path = "/sessions/" + req("POST","/sessions")["id"]
        quote = {"items": ["headphones","keyboard"], "budget_cents":7999}
        req("POST",path+"/plan",json=quote)
        over = req("POST",path+"/confirm/1")
        assert over["status"]=="over_budget"
        quote["budget_cents"]=8000
        req("POST",path+"/plan",json=quote)
        revised=req("DELETE",path+"/plan/items/keyboard")
        stale=req("POST",path+"/confirm/2")
        assert stale["status"]=="needs_confirmation"
        before=req("GET",path)["data"]["orders"]["B"]["payment_history"]
        assert not before
        with ThreadPoolExecutor(2) as pool:
            responses=list(pool.map(lambda _:req("POST",path+"/confirm/3"),range(2)))
        assert responses[0]==responses[1]
        after=req("GET",path)["data"]["orders"]["B"]
        assert len(after["payment_history"])==1 and after["payment_history"][0]["amount"]==30
        assert [i["item_id"] for i in after["items"]]==["black","keyboard"]
        query="modify items"
        class Replay:
            def invoke(self,msgs):
                if len(msgs)==1:
                    return AIMessage(content="",tool_calls=[dict(name="policy",args={"query":query},id="p")])
                return AIMessage(content=json.loads(msgs[-1].content)["section"])
        graph=make_graph(Replay(),[policy])
        result=graph.invoke({"messages":[HumanMessage(content=query)],"rounds":0})
        assert result["messages"][-1].content=="Modify items"
        evidence=dict(mysql=db_version,session=path,over_budget=over,stale=stale,version=revised["version"],
                      concurrent_requests=2,receipts_equal=True,payment_history=after["payment_history"],
                      items=after["items"],graph_rounds=result["rounds"],retrieved=result["messages"][-1].content)
        from evaluation.policy import evaluate
        evidence["retrieval_boundary_tests"] = evaluate()
        assert all(d["expected"] == d["filtered"] for d in evidence["retrieval_boundary_tests"])
        if online:
            res=client.post(path+"/messages",json={"text":"Use policy to look up modifying items and explain the rule."})
            evidence["deepseek"]={"http":res.status_code,"result":res.json()}
        else:
            evidence["deepseek"]="not run: offline mode"
        print(json.dumps(evidence,ensure_ascii=True))
        (Path(__file__).parent/"results"/"latest.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf-8")

        return evidence


if __name__ == "__main__":
    main("--online" in sys.argv)
