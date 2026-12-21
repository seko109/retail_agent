from pathlib import Path
import re
from langchain_core.tools import tool
from sklearn.feature_extraction.text import TfidfVectorizer
ROOT = Path(__file__).resolve().parents[2]
WIKI = ROOT / "tau_bench/envs/retail/wiki.md"
chunks = [(title, body) for title, body in re.findall(r"^#+ ([^\n]+)\n([^#]*)", WIKI.read_text(encoding="utf-8"), re.M) if body.strip()]
vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
matrix = vectorizer.fit_transform([title + " " + body for title, body in chunks])


@tool
def policy(query: str, order_date: str = '') -> dict:
    """Retrieve English benchmark policy. Use English search terms."""
    if order_date:
        from app.tools.ranking import docs, rank
        section = rank(query, order_date)
        doc = next(d for d in docs if d[0] == section)
        return {"section": section, "text": doc[1], "effective_from": doc[2],
                "source": "lab fixture" if section.startswith("LAB-") else WIKI.name}
    words = set(re.findall(r"[a-z]+", query.lower()))
    sim = (matrix @ vectorizer.transform([query]).T).toarray().ravel()
    scores = [float(s) + len(words & set(t.lower().split())) / max(len(words), 1)
              for (t, _), s in zip(chunks, sim)]
    i = max(range(len(scores)), key=scores.__getitem__)
    return {"source": WIKI.name, "section": chunks[i][0], "text": chunks[i][1].strip()}
