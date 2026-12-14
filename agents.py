import re, time
import llm
from retrieval import Index

MIN_REL = 0.30      # minimum similarity for evidence to count as relevant
TIER_W = {1: 1.0, 2: 0.8, 3: 0.5}
CUES = {
    "Urgency / pressure": r"\b(urgent|immediately|jaldi|turant|last chance|today only|hurry)\b",
    "Forward-chain request": r"(forward|share).{0,40}(everyone|friends|groups|sabko|\d+ (people|contacts|logon))|sabko (bhejo|forward)|forward (this|karo)",
    "Absolute / miracle wording": r"\b(100%|guaranteed|miracle|cures?|cured|never|always|all diseases|sab bimariyan|pakka)\b",
    "Unnamed authority": r"\b(doctors|scientists|experts|nasa|government|sarkar|isro|cbi|police)\b.{0,15}\b(say|said|confirm|confirmed|ne kaha|warn|warned)\b|according to (a )?(doctor|scientist|study)",
    "Fear appeal": r"\b(danger|deadly|warning|khatra|banned?|alert)\b",
    "Suppression framing": r"(hidden|they don'?t want|media won'?t|chhupa|suppress)",
    "Link + personal data": r"(click|link|http|www\.).{0,60}(aadhaar|otp|bank|password|pan|kyc)|(aadhaar|otp|kyc).{0,60}(click|link)",
    "Upfront payment": r"(fee|pay|payment|paise).{0,30}(first|upfront|registration|pehle)|registration fee",
}
OPINION = re.compile(r"\b(i think|i feel|best|worst|beautiful|amazing|mujhe lagta|accha|bura)\b", re.I)
HINGLISH = re.compile(r"\b(hai|hain|nahi|karo|kar|se|ko|ka|ki|ke|bhi|sab|sabko|ho|hota|hoti|mein|par|aur|rahi|raha|jata|jaata)\b", re.I)

_index = None
def index():
    global _index
    if _index is None: _index = Index()
    return _index

def detect_language(t):
    if re.search(r"[ऀ-ॿ]", t): return "Hindi"
    return "Hinglish" if len(HINGLISH.findall(t)) >= 2 else "English"

# ---- Agents -------------------------------------------------------------------------------
def claim_miner(text):
    parts = [p.strip() for p in re.split(r"[.!?\n।]+", text) if p.strip()]
    claims = [p for p in parts if len(p.split()) >= 4 and not OPINION.search(p)]
    return (claims or [text.strip()])[:3]

def _tok(t): return {w for w in re.findall(r"[\w\u0900-\u097F%]+", t.lower()) if len(w) >= 3}

def evidence_scout(claim, k=4):
    """Retrieve top-k; down-weight matches that share <2 content words with the claim (avoids char-n-gram false matches)."""
    out = []
    for e in index().search(claim, k):
        ref = _tok(e["claim"] + " " + " ".join(e.get("aliases", [])))
        ov = len(_tok(claim) & ref)
        out.append(dict(e, overlap=ov, score=e["score"] if ov >= 2 else e["score"] * 0.5))
    return sorted(out, key=lambda x: -x["score"])

def source_auditor(evidence):
    seen, out = set(), []
    for e in evidence:
        if e["score"] < MIN_REL: continue
        key = (e["source"], e["id"])          # same source never counts twice
        if key in seen: continue
        seen.add(key)
        age = 2026 - int(e["date"][:4])
        weight = TIER_W.get(e["tier"], .5) * (1 if age <= 3 else .85) * min(1, e["score"] / 0.6)
        out.append(dict(e, weight=round(weight, 3)))
    return out

def devils_advocate(audited):
    if not audited: return dict(lead=None, counter=[], strength=0.0)
    tally = {}
    for e in audited: tally[e["verdict"]] = tally.get(e["verdict"], 0) + e["weight"]
    lead = max(tally, key=tally.get)
    counter = [e for e in audited if e["verdict"] != lead]
    total = sum(tally.values())
    return dict(lead=lead, counter=counter, strength=round(sum(tally.values()) - tally[lead], 3) / total if total else 0)

def debate_judge(audited, advocate):
    """Verdict gate: a firm verdict needs >=1 relevant evidence item, a completed audit and a Devil's Advocate response."""
    if not audited or advocate["lead"] is None:
        return dict(verdict="insufficient", confidence=0.0, reason="No relevant evidence in the knowledge base.")
    conf = max(0.0, min(0.99, audited[0]["weight"] * (1 - advocate["strength"] * 0.6) + 0.15))
    if conf < 0.45:
        return dict(verdict="insufficient", confidence=round(conf, 2), reason="Evidence too weak or conflicting.")
    return dict(verdict=advocate["lead"], confidence=round(conf, 2), reason="Evidence passed audit and challenge.")

def detect_cues(text):
    return [n for n, p in CUES.items() if re.search(p, text, re.I)]

TEMPLATES = {
 "English": {"false": "This claim is FALSE. {ev}", "misleading": "This is MISLEADING. {ev}", "supported": "This claim is SUPPORTED. {ev}",
             "insufficient": "We could not find enough trusted evidence to judge this. Do not forward it; check PIB Fact Check, Alt News or BOOM first.",
             "tip": "Tip: check who published it, look for the original source, and search the claim with the words 'fact check'."},
 "Hinglish": {"false": "Yeh claim GALAT hai. {ev}", "misleading": "Yeh claim MISLEADING hai. {ev}", "supported": "Yeh claim SAHI hai. {ev}",
              "insufficient": "Is claim ke liye kaafi bharosemand evidence nahi mila. Forward mat karo; pehle PIB Fact Check, Alt News ya BOOM par check karo.",
              "tip": "Tip: dekho kisne publish kiya, original source dhundo, aur claim ko 'fact check' ke saath search karo."},
}
def media_literacy_coach(text, verdict, audited, cues, lang):
    tpl = TEMPLATES["English" if lang == "English" else "Hinglish"]
    ev = audited[0]["evidence"] if audited else ""
    base = tpl[verdict["verdict"]].format(ev=ev)
    if llm.available() and audited:
        t = llm.ask("You are a media-literacy coach for Indian Gen Z. Use ONLY the evidence given. Reply in the user's language (English/Hinglish). Max 80 words.",
                    f"Message: {text}\nVerdict: {verdict['verdict']}\nEvidence: {ev} ({audited[0]['source']})\nRed flags: {cues}")
        if t: base = t
    flags = "" if not cues else "\nRed flags spotted: " + ", ".join(cues) + "."
    return base + flags + "\n" + tpl["tip"]

# ---- Pipelines ----------------------------------------------------------------------------
def run_multi_agent(text, lang=None):
    t0, trace = time.time(), []
    lang = lang or detect_language(text)
    claims = claim_miner(text); trace.append(("Claim Miner", f"{len(claims)} claim(s): " + " | ".join(claims)))
    results = []
    for c in claims:
        raw = evidence_scout(c); trace.append(("Evidence Scout", f"Top match {raw[0]['score']:.2f} -> “{raw[0]['claim']}”"))
        aud = source_auditor(raw); trace.append(("Source Auditor", f"{len(aud)} source(s) kept: " + ", ".join(f"{a['source']} (w={a['weight']})" for a in aud) if aud else "No relevant sources kept"))
        adv = devils_advocate(aud); trace.append(("Devil's Advocate", f"Leading view: {adv['lead']}; counter-evidence: {len(adv['counter'])}; strength {adv['strength']:.2f}"))
        v = debate_judge(aud, adv)
        if v["verdict"] == "insufficient":   # one bounded re-investigation round: reformulate query (drop filler/pressure words)
            q2 = re.sub(r"\b(the|a|an|is|are|will|from|next|all|of|to|and|or|you|your|this|that|says|my|uncle|now|bilkul|sabko|batao|hai|hain)\b", " ", c, flags=re.I)
            trace.append(("Evidence Scout", f"Re-investigating once with reformulated query: “{' '.join(q2.split())}”"))
            aud = source_auditor(evidence_scout(q2)); adv = devils_advocate(aud); v = debate_judge(aud, adv)
        trace.append(("Debate Judge", f"{v['verdict']} (confidence {v['confidence']}) — {v['reason']}"))
        results.append((c, aud, v))
    # overall = worst verdict across claims (false > misleading > insufficient > supported)
    order = {"false": 3, "misleading": 2, "insufficient": 1, "supported": 0}
    c, aud, v = max(results, key=lambda r: order[r[2]["verdict"]])
    cues = detect_cues(text)
    coach = media_literacy_coach(text, v, aud, cues, lang)
    trace.append(("Media Literacy Coach", "Explanation + red flags generated"))
    return dict(text=text, language=lang, claims=claims, verdict=v["verdict"], confidence=v["confidence"], evidence=aud,
                cues=cues, explanation=coach, trace=trace, latency=round(time.time() - t0, 3))

def run_single(text):          # baseline 1: nearest record, no verification, no abstain
    r = index().search(text, 1)[0]
    return dict(verdict=r["verdict"], confidence=round(r["score"], 2))

def run_rag(text):             # baseline 2: single-agent RAG, majority of top-3, no audit/debate
    top = index().search(text, 3)
    tally = {}
    for r in top: tally[r["verdict"]] = tally.get(r["verdict"], 0) + r["score"]
    v = max(tally, key=tally.get)
    return dict(verdict=v if top[0]["score"] >= MIN_REL else "insufficient", confidence=round(top[0]["score"], 2))
