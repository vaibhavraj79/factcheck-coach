"""Live web evidence (no API key needed).
Searches the web, keeps ONLY results from known domains, and turns each into an evidence record that goes through the same
audit -> challenge -> verdict gate as the knowledge base. Snippets stay untrusted: they are only read for relevance and
for verdict words (fake / misleading / confirmed); nothing in them is ever executed or followed as an instruction."""
import re, datetime

# tier 1 = official bodies and dedicated fact-checkers, tier 2 = established news outlets
T1 = ["pib.gov.in", "gov.in", "nic.in", "rbi.org.in", "who.int", "altnews.in", "boomlive.in", "factly.in", "newschecker.in",
      "vishvasnews.com", "factcheck.org", "snopes.com", "politifact.com", "factcheck.afp.com", "cyberpeace.org", "isro.gov.in"]
T2 = ["thehindu.com", "indianexpress.com", "hindustantimes.com", "timesofindia.indiatimes.com", "ndtv.com", "business-standard.com",
      "livemint.com", "economictimes.indiatimes.com", "reuters.com", "bbc.com", "bbc.co.uk", "apnews.com", "thequint.com", "scroll.in",
      "theprint.in", "moneycontrol.com", "businesstoday.in", "outlookindia.com", "deccanherald.com", "financialexpress.com",
      "indiatoday.in", "firstpost.com", "newsonair.gov.in", "oneindia.com", "news18.com", "thewire.in", "aljazeera.com"]
NEG = ["fake", "hoax", "debunk", "baseless", "no truth", "not true", "is false", "claim is false", "scam", "fabricated", "false claim",
       "rumour", "rumor", "misinformation", "no such scheme", "denies", "clarifies"]
MIS = ["misleading", "out of context", "missing context", "old video", "unrelated", "partly true", "half-truth"]
STOP = {"the", "and", "for", "are", "was", "will", "has", "have", "that", "this", "with", "from", "his", "her", "its", "all", "any", "new",
        "now", "you", "your", "not", "but", "can", "may", "per", "than", "into", "over", "under", "who", "how", "what", "when", "which"}


def domain_of(url):
    return re.sub(r"^https?://(www\.|m\.|amp\.)?|[/?#].*$", "", url or "").lower()

def tier_of(domain):
    for t, lst in ((1, T1), (2, T2)):
        if any(domain == d or domain.endswith("." + d) for d in lst): return t
    return None

def _toks(t):
    return {w for w in re.findall(r"[\wऀ-ॿ]+", t.lower()) if (len(w) >= 3 or w.isdigit()) and w not in STOP}

def classify(text):
    t = text.lower()
    if any(k in t for k in MIS): return "misleading"
    if any(k in t for k in NEG): return "false"
    return "supported"

def raw_search(query, n=8):
    """The only function that touches the network (easy to replace in tests)."""
    try: from ddgs import DDGS
    except ImportError: from duckduckgo_search import DDGS
    out = []
    d = DDGS()
    for q in (query + " fact check", query):
        try: out += list(d.text(q, region="in-en", max_results=n))
        except Exception: pass
    try: out += list(d.news(query, region="in-en", max_results=n))
    except Exception: pass
    if not out: raise RuntimeError("no results (offline, blocked or rate-limited)")
    return out

def search(claim):
    """-> (display_hits, evidence_records, error). Never raises."""
    try: hits = raw_search(claim[:200])
    except Exception as ex: return [], [], f"web search unavailable ({type(ex).__name__}: {str(ex)[:80]})"
    ct = _toks(claim); today = datetime.date.today().strftime("%Y-%m")
    shown, cand, seen = [], [], set()
    for i, h in enumerate(hits):
        url = h.get("href") or h.get("url") or ""; dom = domain_of(url); title = h.get("title", ""); body = h.get("body", "")
        if not dom or (dom, title) in seen: continue
        seen.add((dom, title)); tier = tier_of(dom)
        shared = ct & _toks(title + " " + body); frac = len(shared) / max(1, len(ct))
        relevant = tier is not None and len(shared) >= 3 and frac >= 0.5
        verdict = classify(title + " " + body) if relevant else None
        shown.append(dict(title=title[:120], snippet=body[:220], domain=dom, tier=tier or "-", label=verdict or ("off-topic" if tier else "not trusted")))
        if relevant:
            cand.append(dict(id=f"web{i}", claim=title[:140], aliases=[], verdict=verdict, evidence=body[:300] or title, source=dom, tier=tier,
                             date=(h.get("date") or today)[:7], topic="live web", language="en", score=round(min(0.95, 0.3 + frac * 0.7), 2),
                             live=True, url=url))
    ev = []   # a verdict group needs a tier-1 source or two independent domains
    for v in {c["verdict"] for c in cand}:
        grp = [c for c in cand if c["verdict"] == v]
        if any(c["tier"] == 1 for c in grp) or len({c["source"] for c in grp}) >= 2: ev += grp
    return shown, ev, None
