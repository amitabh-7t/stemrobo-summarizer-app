"""Extractive TextRank summariser (TF-IDF cosine graph + PageRank). Pure Python, no model."""
from __future__ import annotations
import math, re
from collections import Counter
from .wordcap import wc, split_sentences

_STOP = set("a an the and or but if of to in on at by for with from as is was were be been are it its this that these those "
            "he she they them his her their i me my we our you your not no so do did does had has have will would can could "
            "there here what which who when where why how all any each more most other some such only than too very into over "
            "under again once upon out up down off about one".split())

def textrank_summary(text: str, max_words: int, damping=0.85, iters=40) -> str:
    sents = split_sentences(text)
    if not sents:
        return ""
    tok = [[w for w in (t.lower() for t in re.findall(r"[a-zA-Z\u0900-\u097F']+", s)) if w not in _STOP and len(w) > 2] for s in sents]
    n, df = len(sents), Counter(w for t in tok for w in set(t))
    vecs = []
    for t in tok:
        tf = Counter(t)
        v = {w: c / len(t) * math.log(1 + n / df[w]) for w, c in tf.items()} if t else {}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({w: x / norm for w, x in v.items()})
    inv = {}
    for i, v in enumerate(vecs):
        for w in v: inv.setdefault(w, []).append(i)
    sim = [dict() for _ in range(n)]
    for w, ids in inv.items():
        if n > 10 and len(ids) > n / 2: continue
        for a in ids:
            for b in ids:
                if a != b: sim[a][b] = sim[a].get(b, 0.0) + vecs[a][w] * vecs[b][w]
    outs = [sum(r.values()) or 1.0 for r in sim]
    sc = [1.0 / n] * n
    for _ in range(iters):
        sc = [(1 - damping) / n + damping * sum(sc[j] * sim[j][i] / outs[j] for j in sim[i]) for i in range(n)]
    rank = sorted(range(n), key=lambda i: sc[i] * (1 + .3 * (1 - i / n)) * (1 if 6 <= wc(sents[i]) <= 60 else .3), reverse=True)
    chosen, used = [], 0
    for i in rank:
        w = wc(sents[i])
        if used + w <= max_words:
            chosen.append(i); used += w
        if used >= max_words * .9: break
    return " ".join(sents[i] for i in sorted(chosen))
