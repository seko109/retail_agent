"""Controlled policy-version experiment: the two dated clauses are lab fixtures."""
from datetime import date
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from app.tools.policy import chunks

old = ("LAB-2025", "extended return policy refund window within 30 days", "2025-01-01", "2026-01-01")
new = ("LAB-2026", "return policy refund window within 7 days", "2026-01-01", "9999-12-31")
docs = [old, new] + [(name, text, "0001-01-01", "9999-12-31") for name, text in chunks]
texts = [name + " " + text for name, text, _, _ in docs]
index = TfidfVectorizer(ngram_range=(1,2))
matrix = index.fit_transform(texts)
encoder = TruncatedSVD(n_components=min(6,len(docs)-1), random_state=42)
dense = normalize(encoder.fit_transform(matrix))


def rank(query, on_date):
    iso = date.fromisoformat(on_date).isoformat() if on_date else None
    v = index.transform([query])
    lexical = (matrix @ v.T).toarray().ravel()
    semantic = (dense @ normalize(encoder.transform(v)).T).ravel()
    pooled = np.argsort(-(lexical + semantic))
    candidates = [int(i) for i in pooled if not iso or docs[i][2] <= iso < docs[i][3]][:4]
    winner = max(candidates,key=lambda i: lexical[i] + semantic[i] + .1*len(set(query.lower().split()) & set(texts[i].lower().split())))
    return docs[winner][0]
