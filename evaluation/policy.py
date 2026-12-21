import json
from pathlib import Path
from app.tools.ranking import rank

def evaluate():
    query = "extended return policy refund window within 30 days"
    return [dict(date=d, expected=t, unfiltered=rank(query,None), filtered=rank(query,d))
            for d,t in json.loads((Path(__file__).parent / "datasets/policy_dates.json").read_text())]

if __name__ == "__main__":
    print(evaluate())
