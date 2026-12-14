import os, pathlib, streamlit as st, pandas as pd, plotly.express as px, plotly.graph_objects as go
import agents, agent_loop, quiz, storage, ocr, llm, ui

st.set_page_config(page_title="FactCheck Coach", page_icon="🔎", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)
S = st.session_state
S.setdefault("text", "")

# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    mode = st.radio("Engine", ["🤖 Agentic AI (plans & uses tools)", "⚙️ Classic fixed pipeline"], help="Agentic: the agent decides which tool to use next. Classic: fixed 7-step pipeline.")
    web = st.toggle("🌐 Live web search (agent)", value=False, help="Lets the agent search the web when the knowledge base has no match. Needs internet + `ddgs`.")
    live_only = st.toggle("⚡ Live web only (ignore knowledge base)", value=False, help="Checks the claim only against live results from trusted news and fact-check sites (PIB, Alt News, BOOM, The Hindu, etc.). Needs internet.")
    key = st.text_input("Anthropic API key (optional)", type="password", help="Turns the agent into a real LLM agent. Stays in this session only.")
    if key: os.environ["ANTHROPIC_API_KEY"] = key
    st.markdown("<span class='chip ok'>LLM agent active</span>" if llm.available() else "<span class='chip'>Offline planner (no key)</span>", unsafe_allow_html=True)
    st.divider()
    st.markdown("**Agents**<br>🧩 Claim Miner · 📚 Evidence Scout · 🧾 Source Auditor · 😈 Devil's Advocate · ⚖️ Debate Judge · 🎓 Media Literacy Coach · 🎮 Game Master", unsafe_allow_html=True)
    st.caption("Verdicts need audit + challenge. Not a replacement for PIB Fact Check / Alt News / BOOM.")

st.markdown("<div class='hero'><h1>🔎 FactCheck Coach</h1><p>Paste a forward or upload a meme. An AI agent investigates it, shows its evidence, and teaches you to spot fake news yourself. English · हिन्दी · Hinglish</p></div>", unsafe_allow_html=True)
t1, t2, t3, t4 = st.tabs(["🔎 Check", "🎓 Learn", "📊 Dashboard", "🧠 How it works"])

# ---------------- Check ----------------
EX = {"5G → corona": "5G tower se corona failta hai, sabko forward karo!", "Free laptop scam": "Sarkar free laptop de rahi hai! Link par click karke Aadhaar aur OTP daalo, jaldi karo",
      "Digital arrest": "CBI officer on video call says you are under digital arrest, pay now", "Chandrayaan": "ISRO's Chandrayaan-3 landed near the Moon's south pole in 2023", "Unknown claim": "The government will ban all VPN apps from next month"}
with t1:
    st.caption("Try an example:")
    cols = st.columns(len(EX))
    for c, (k, v) in zip(cols, EX.items()):
        if c.button(k, width="stretch"): S["text"] = v
    left, right = st.columns([3, 2])
    S["text"] = left.text_area("Message or claim", value=S["text"], height=140, placeholder="Paste a WhatsApp forward, tweet, headline…")
    img = right.file_uploader("…or a meme / screenshot (OCR)", type=["png", "jpg", "jpeg"])
    if img: right.image(img, width=220)
    go_ = st.button("🔎 Investigate", type="primary", width="stretch")
    if go_:
        text = S["text"]
        if img and not text.strip():
            with st.spinner("Reading the image…"): text = ocr.extract_text(img)
            if not text: st.error("Couldn't read text from the image. Install Tesseract, or paste the text."); st.stop()
            S["text"] = text
        if not text.strip(): st.warning("Enter a message or upload an image."); st.stop()
        with st.status("🤖 Agent investigating…" if mode.startswith("🤖") else "Running pipeline…", expanded=True) as stt:
            r = agent_loop.run_agent(text, web=web or live_only, live_only=live_only) if mode.startswith("🤖") else agents.run_multi_agent(text)
            if "steps" not in r:   # classic: adapt trace for display
                r["steps"] = [("", n, {}, m) for n, m in r["trace"]]; r["mode"] = "pipeline"
            for th, n, a, o in r["steps"]: st.markdown(ui.step_html(th, n, a, o), unsafe_allow_html=True)
            stt.update(label=f"Done in {r['latency']}s", state="complete")
        storage.save_check(r); S["last"] = r
    r = S.get("last")
    if r:
        v = r["verdict"]; col = ui.VCOL[v]
        a, b = st.columns([3, 2])
        with a:
            engine = {"llm": "LLM agent", "offline": "Offline planner", "pipeline": "Fixed pipeline"}.get(r.get("mode"), "")
            st.markdown(f"<div class='vcard' style='border-color:{col}'><p class='vlabel' style='color:{col}'>{ui.VLAB[v]}</p>"
                        f"<p class='vsub'>Language: {r['language']} · {r['latency']}s · {engine} · {len(r['steps'])} steps</p>"
                        f"<div class='coach'>{r['explanation']}</div></div>", unsafe_allow_html=True)
        with b:
            g = go.Figure(go.Indicator(mode="gauge+number", value=r["confidence"] * 100, number={"suffix": "%"}, title={"text": "Confidence"},
                gauge={"axis": {"range": [0, 100]}, "bar": {"color": col}, "bgcolor": "#131A2B", "borderwidth": 0}))
            g.update_layout(height=210, margin=dict(l=20, r=20, t=40, b=0), paper_bgcolor="rgba(0,0,0,0)", font_color="#E8ECF5")
            st.plotly_chart(g, width="stretch")
        st.markdown("##### 🚩 Red flags in the message")
        st.markdown(f"<div class='msg'>{ui.highlight(r['text'])}</div>", unsafe_allow_html=True)
        st.markdown("".join(f"<span class='chip flag'>{c}</span>" for c in r["cues"]) or "<span class='chip ok'>No manipulation patterns detected</span>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("##### 📚 Evidence trail")
            for e in r["evidence"]:
                st.markdown(f"<div class='ev'><b>{e['source']}</b> <span class='chip'>tier {e['tier']}</span><span class='chip'>{e['date']}</span><span class='chip'>weight {e['weight']}</span><br>{e['evidence']}<br><small>Matched record: “{e['claim']}”</small></div>", unsafe_allow_html=True)
            if not r["evidence"]: st.info("No trusted evidence found.")
            for h in r.get("web", []): st.markdown(f"<div class='ev'>🌐 <b>{h['domain']}</b> <span class='chip'>tier {h.get('tier','-')}</span><span class='chip'>{h.get('label','')}</span><br>{h['snippet']}</div>", unsafe_allow_html=True)
        with c2:
            st.markdown("##### 🤖 Agent reasoning")
            for th, n, a_, o in r["steps"]: st.markdown(ui.step_html(th, n, a_, o), unsafe_allow_html=True)

# ---------------- Learn ----------------
with t2:
    rows = storage.quiz_rows(); hist = [c for _, _, c in rows]
    level = quiz.next_level(hist); xp = sum(10 * l for _, l, c in rows if c)
    k1, k2, k3 = st.columns(3); k1.metric("🎮 Level", level); k2.metric("⭐ XP", xp); k3.metric("🎯 Accuracy", f"{(sum(hist)/len(hist)):.0%}" if hist else "–")
    if "qs" not in S or S.get("qlevel") != level:
        qs = quiz.pick(level); last = S.get("last"); cq = quiz.cue_question(last["cues"], list(agents.CUES)) if last else None
        S.qs = ([cq] if cq else []) + qs; S.qlevel = level
    with st.form("quiz"):
        answers = [st.radio(f"**Q{i+1}.** {q['q']}", q["options"], index=None, key=f"q{i}_{level}") for i, q in enumerate(S.qs)]
        phase = st.selectbox("Attempt type", ["practice", "pre-test", "post-test"])
        sub = st.form_submit_button("Submit answers", type="primary")
    if sub:
        sc = 0
        for q, a in zip(S.qs, answers):
            ok = a is not None and q["options"].index(a) == q["answer"]; sc += ok; storage.save_quiz(phase, q["level"], ok)
            (st.success if ok else st.error)(f"{'✅' if ok else '❌'} {q['explain']}")
        st.metric("Score", f"{sc}/{len(answers)}")
        if st.button("Next round ➜"): S.pop("qs", None); st.rerun()

# ---------------- Dashboard ----------------
with t3:
    h = storage.history()
    if h:
        d = pd.DataFrame(h, columns=["time", "text", "language", "verdict", "confidence"])
        m1, m2, m3 = st.columns(3); m1.metric("Checks", len(d)); m2.metric("Avg confidence", f"{d.confidence.mean():.0%}"); m3.metric("Flagged false/misleading", f"{d.verdict.isin(['false','misleading']).mean():.0%}")
        a, b = st.columns(2)
        a.plotly_chart(px.pie(d, names="verdict", hole=.5, color="verdict", color_discrete_map=ui.VCOL, title="Verdicts").update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#E8ECF5"), width="stretch")
        b.plotly_chart(px.histogram(d, x="language", title="Languages", color_discrete_sequence=["#7C6CF0"]).update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#E8ECF5"), width="stretch")
        st.dataframe(d, width="stretch", hide_index=True)
    else: st.info("No checks yet — run one in the Check tab.")
    q = pd.DataFrame(storage.quiz_rows(), columns=["phase", "level", "correct"])
    if not q.empty:
        st.plotly_chart(px.bar(q.groupby("phase").correct.mean().reset_index(), x="phase", y="correct", range_y=[0, 1], title="Learning gain: pre-test vs post-test", color_discrete_sequence=["#16B8A6"]).update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#E8ECF5"), width="stretch")
    ev = pathlib.Path(__file__).parent / "results" / "eval_summary.csv"
    if ev.exists(): st.subheader("System comparison (python evaluate.py)"); st.dataframe(pd.read_csv(ev), width="stretch", hide_index=True)

# ---------------- How it works ----------------
with t4:
    st.markdown("#### The agent loop (ReAct: think → act → observe → repeat)")
    st.graphviz_chart("""digraph { rankdir=LR; bgcolor="transparent"; node [shape=box style="rounded,filled" fillcolor="#1E2740" fontcolor="white" color="#7C6CF0"]; edge [color="#8FA1CC" fontcolor="#8FA1CC"];
      U[label="Message / meme (OCR)"]; P[label="Agent\\nplans next step" fillcolor="#4B3FD6"]; T1[label="mine_claims"]; T2[label="search_kb"]; T3[label="search_web"]; T4[label="audit_sources"]; T5[label="challenge"]; G[label="Verdict gate\\n(audit + challenge)" fillcolor="#7A2F45"]; C[label="Coach + Quiz" fillcolor="#16B8A6"];
      U->P; P->T1; P->T2; P->T3; P->T4; P->T5; T1->P[label="observe"]; T2->P; T3->P; T4->P; T5->P; P->G[label="submit_verdict"]; G->C; G->P[label="rejected"]; }""")
    st.markdown("""
- **Agentic:** the agent chooses its next tool from what it just observed: reformulate a weak query, escalate to web search, re-investigate strong counter-evidence.
- **Safe by design:** a code-enforced gate blocks any firm verdict without source audit and devil's-advocate challenge; user text and web snippets are treated as untrusted data.
- **Two brains:** with an API key an LLM picks the tools; without one a rule-based planner uses the same tools and trace.
- **Honest limits:** curated knowledge base (seed size), heuristic confidence, web snippets are untrusted.""")
