import random
BANK = [  # (level, question, options, answer_index, explanation)
 (1, "A WhatsApp message says 'Forward to 10 people or your account will be deleted'. Main red flag?", ["Forward-chain pressure", "Good grammar", "It has a date"], 0, "Real services never ask you to chain-forward to keep your account."),
 (1, "A post says 'Doctors say this juice cures ALL diseases'. Which is the weakest part?", ["Unnamed authority + absolute claim", "It mentions juice", "It is short"], 0, "'Doctors say' without names/sources plus 'all diseases' is a classic miracle-cure pattern."),
 (1, "What should you do BEFORE forwarding a shocking message?", ["Check the original source", "Forward fast so friends are safe", "Count the emojis"], 0, "Pause and verify; speed is what misinformation depends on."),
 (2, "A link asks for Aadhaar and OTP to claim a free government scheme. Best action?", ["Check the official portal / PIB, don't enter data", "Enter details quickly, offer ends soon", "Share it first"], 0, "Unsolicited links asking for Aadhaar/OTP are phishing."),
 (2, "A meme screenshot has a news-channel logo but no date or link. This means:", ["Can be edited; trace the original", "It is automatically real", "It is automatically fake"], 0, "Screenshots are easy to fake. Find the original article or broadcast."),
 (2, "Which source is generally strongest for a health claim?", ["WHO / ICMR / peer-reviewed review", "A forwarded voice note", "An anonymous blog"], 0, "Prefer primary, accountable institutions over anonymous sources."),
 (3, "Three websites repeat the same claim word-for-word. How many independent confirmations?", ["Probably one (same origin)", "Three", "Zero, always fake"], 0, "Copies are not independent evidence; trace back to the first source."),
 (3, "A claim is partly true but leaves out key context. Label?", ["Misleading", "Supported", "False"], 0, "Misleading = true fragments used to create a wrong impression."),
 (3, "Why should a fact-checker state confidence instead of just 'true/false'?", ["Evidence can be incomplete or conflicting", "To sound smart", "To avoid answering"], 0, "Calibrated uncertainty reduces overconfidence in users."),
]

def pick(level, n=3, seed=None):
    rnd = random.Random(seed)
    pool = [q for q in BANK if q[0] == level] or BANK
    qs = rnd.sample(pool, min(n, len(pool)))
    out = []
    for lvl, q, opts, a, ex in qs:
        o = list(enumerate(opts)); rnd.shuffle(o)
        out.append(dict(level=lvl, q=q, options=[x[1] for x in o], answer=[x[0] for x in o].index(a), explain=ex))
    return out

def next_level(history):
    """Game Master: adapt difficulty to the last 6 answers."""
    if not history: return 1
    r = history[-6:]; acc = sum(r) / len(r)
    cur = min(3, 1 + len(history) // 6)
    return min(3, cur + 1) if acc >= 0.8 else (max(1, cur - 1) if acc < 0.4 else cur)

def cue_question(cues, all_cues):
    if not cues: return None
    right = cues[0]; wrong = [c for c in all_cues if c not in cues]
    random.shuffle(wrong); opts = [right] + wrong[:2]; random.shuffle(opts)
    return dict(level=2, q="Which red flag did the message you just checked contain?", options=opts, answer=opts.index(right),
                explain=f"'{right}' is a common manipulation technique.")
