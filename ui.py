import re, html
import agents

CSS = """
<style>
.block-container{padding-top:1.2rem;max-width:1200px}
#MainMenu,footer{visibility:hidden}
.hero{background:linear-gradient(120deg,#4B3FD6 0%,#7C6CF0 45%,#16B8A6 100%);border-radius:20px;padding:26px 30px;margin-bottom:18px;box-shadow:0 10px 40px rgba(124,108,240,.25)}
.hero h1{margin:0;font-size:2.2rem;color:#fff;letter-spacing:-.5px}
.hero p{margin:6px 0 0;color:#EAF0FF;font-size:1.02rem}
.chip{display:inline-block;padding:3px 11px;border-radius:999px;font-size:.78rem;margin:2px 4px 2px 0;background:#1E2740;border:1px solid #2C3858;color:#C9D3F0}
.chip.flag{background:#3A1F2A;border-color:#7A2F45;color:#FFB3C6}
.chip.ok{background:#12352E;border-color:#1E6B5A;color:#8FF0D2}
.vcard{border-radius:18px;padding:22px 26px;border:1px solid #2C3858;background:#131A2B}
.vlabel{font-size:2rem;font-weight:800;letter-spacing:-.5px;margin:0}
.vsub{color:#9FB0D6;font-size:.9rem}
.step{border-left:3px solid #7C6CF0;background:#131A2B;border-radius:0 12px 12px 0;padding:10px 14px;margin:8px 0}
.step .t{color:#B7A9FF;font-size:.85rem;font-style:italic}
.step .a{font-weight:700;margin:2px 0}
.step .a code{background:#1E2740;color:#7FE7D3;padding:1px 7px;border-radius:6px}
.step .o{color:#9FB0D6;font-size:.82rem;word-break:break-word}
.step.gate{border-color:#D68910}.step.final{border-color:#16B8A6}
.ev{background:#131A2B;border:1px solid #2C3858;border-radius:14px;padding:12px 16px;margin:8px 0}
.ev b{color:#fff}.ev small{color:#8FA1CC}
.coach{background:linear-gradient(135deg,#17213A,#1B2A44);border:1px solid #2C3858;border-radius:16px;padding:16px 20px;margin-top:10px;white-space:pre-wrap}
mark{background:#7A2F45;color:#FFD6E0;padding:1px 4px;border-radius:5px}
.msg{background:#0F1524;border:1px dashed #2C3858;border-radius:12px;padding:12px 16px;line-height:1.7}
.xp{background:#131A2B;border:1px solid #2C3858;border-radius:14px;padding:12px 18px}
div[data-testid="stMetric"]{background:#131A2B;border:1px solid #2C3858;border-radius:14px;padding:10px 14px}
.stButton>button{border-radius:12px}
</style>
"""
VCOL = {"supported": "#1FC98E", "false": "#FF5C7A", "misleading": "#F5A524", "insufficient": "#8FA1CC"}
VLAB = {"supported": "✅ Supported", "false": "❌ False", "misleading": "⚠️ Misleading", "insufficient": "❓ Not enough evidence"}
TOOL_ICON = {"mine_claims": "🧩", "search_kb": "📚", "search_web": "🌐", "audit_sources": "🧾", "challenge": "😈", "submit_verdict": "⚖️", "fallback": "🔁"}

def highlight(text):
    spans = []
    for name, pat in agents.CUES.items():
        for m in re.finditer(pat, text, re.I):
            if m.end() > m.start(): spans.append((m.start(), m.end(), name))
    spans.sort(); merged = []
    for s in spans:
        if merged and s[0] < merged[-1][1]: continue
        merged.append(s)
    out, i = "", 0
    for a, b, n in merged:
        out += html.escape(text[i:a]) + f"<mark title='{html.escape(n)}'>{html.escape(text[a:b])}</mark>"; i = b
    return out + html.escape(text[i:])

def step_html(thought, name, args, obs):
    cls = "step"
    if name == "submit_verdict": cls += " final" if isinstance(obs, dict) and obs.get("ok") else " gate"
    if isinstance(obs, dict) and str(obs.get("error", "")).startswith("GATE"): cls += " gate"
    a = ", ".join(f"{k}=“{html.escape(str(v))[:70]}”" for k, v in args.items() if k != "explanation")
    o = html.escape(str(obs))[:260]
    th = f"<div class='t'>💭 {html.escape(thought)}</div>" if thought else ""
    return f"<div class='{cls}'>{th}<div class='a'>{TOOL_ICON.get(name,'🔧')} <code>{name}({a})</code></div><div class='o'>↳ {o}</div></div>"
