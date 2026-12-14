"""Compare 3 systems (RQ4 / objective 'compare three AI systems'): single-lookup baseline, single-agent RAG, multi-agent pipeline.
Run: python evaluate.py   -> prints metrics + writes results/eval_results.csv"""
import csv, time, pathlib, numpy as np, pandas as pd
from sklearn.metrics import accuracy_score, f1_score
import agents, agent_loop

df = pd.read_csv(pathlib.Path(__file__).parent / "data" / "eval.csv")
systems = {"Single lookup (baseline)": agents.run_single, "Single-agent RAG": agents.run_rag, "Fixed pipeline (7 agents)": agents.run_multi_agent, "Agentic AI (planner+tools)": agent_loop.run_agent_eval}
rows, summary = [], []
def ece(conf, correct, bins=5):
    conf, correct = np.array(conf), np.array(correct); e = 0
    for lo in np.linspace(0, 1, bins, endpoint=False):
        m = (conf > lo) & (conf <= lo + 1 / bins)
        if m.any(): e += m.mean() * abs(conf[m].mean() - correct[m].mean())
    return e
for name, fn in systems.items():
    preds, confs, t0 = [], [], time.time()
    for t in df.text:
        r = fn(t); preds.append(r["verdict"]); confs.append(r["confidence"])
    lat = (time.time() - t0) / len(df)
    correct = [int(p == l) for p, l in zip(preds, df.label)]
    summary.append(dict(system=name, accuracy=round(accuracy_score(df.label, preds), 3),
        macro_f1=round(f1_score(df.label, preds, average="macro", zero_division=0), 3),
        calibration_ECE=round(ece(confs, correct), 3), latency_s=round(lat, 4)))
    rows += [dict(system=name, text=t, label=l, pred=p, conf=c) for t, l, p, c in zip(df.text, df.label, preds, confs)]
out = pathlib.Path(__file__).parent / "results"; out.mkdir(exist_ok=True)
pd.DataFrame(rows).to_csv(out / "eval_results.csv", index=False); pd.DataFrame(summary).to_csv(out / "eval_summary.csv", index=False)
print(pd.DataFrame(summary).to_string(index=False))
