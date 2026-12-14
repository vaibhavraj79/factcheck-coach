# FactCheck Coach
Multi-agent misinformation checker + media-literacy trainer for Indian Gen Z (English / Hindi / Hinglish, text + meme OCR).

## Run
    pip install -r requirements.txt
    # OCR needs the Tesseract binary (Windows: UB-Mannheim installer; add hin.traineddata for Hindi)
    streamlit run app.py
    python evaluate.py        # compares single lookup vs single-agent RAG vs multi-agent

Optional: `set ANTHROPIC_API_KEY=...` for LLM-written explanations (verdict logic stays evidence-gated).

## Structure
- agent_loop.py – AGENTIC layer: ReAct loop, tools, verdict gate (LLM agent with API key, offline planner without)
- ui.py – styling/helpers
- agents.py – Claim Miner, Evidence Scout, Source Auditor, Devil's Advocate, Debate Judge (verdict gate), Coach
- retrieval.py – TF-IDF retrieval over data/claims.json (curated fact-check base)
- quiz.py – Game Master (adaptive quiz) · storage.py – SQLite · ocr.py – image to text
- evaluate.py + data/eval.csv – Accuracy, Macro-F1, calibration (ECE), latency
- data/build_data.py – regenerates the seed dataset

## To do before submission
Seed data = 27 claims / 28 eval items. Deck promises 180-250: add records in data/build_data.py, have a human review them, then re-run evaluate.py.

## Live web mode (no API key)
Sidebar: **Live web search** = knowledge base first, web as fallback. **Live web only** = ignore the knowledge base and check the claim against live results from trusted domains only (`webcheck.py`: PIB, RBI, Alt News, BOOM, Factly, The Hindu, etc.). Needs internet and `ddgs`. Web-only confidence is capped at 80%.
