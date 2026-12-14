import json, pathlib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA = pathlib.Path(__file__).parent / "data" / "claims.json"

class Index:
    """Semantic-ish search over the curated fact-check base (char n-gram TF-IDF handles Hinglish spelling variants)."""
    def __init__(self):
        self.recs = json.loads(DATA.read_text(encoding="utf-8"))
        docs = [r["claim"] + " " + " ".join(r.get("aliases", [])) for r in self.recs]
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True, sublinear_tf=True)
        self.m = self.vec.fit_transform(docs)

    def search(self, q, k=4):
        s = cosine_similarity(self.vec.transform([q]), self.m)[0]
        return [dict(self.recs[i], score=float(s[i])) for i in s.argsort()[::-1][:k]]
