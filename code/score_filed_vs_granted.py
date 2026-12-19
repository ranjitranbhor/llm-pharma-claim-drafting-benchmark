"""Automatic scoring of draft claim 1 against the filed and the granted claim 1.

Usage:  python score_filed_vs_granted.py  (run from the repository's code/ folder)
Reads:  ../data/filed_and_granted_claims_50.csv, ../data/model_inputs_50.jsonl, ../data/drafts_250.csv
Writes: ../data/auto_scores_filed_vs_granted.csv
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"

STOP = set("""a an the of to in on for with and or by as at from that which is are be being been its it this said such any one
more least than about wherein whereby comprising comprises comprise consisting essentially thereof therein selected group
consisting claim claims pharmaceutically acceptable effective amount therapeutically composition method treating treatment
patient subject need administering administered further form wherein where each""".split())
NUM = re.compile(r"\d+(?:\.\d+)?")


def toks(s):
    s = s.lower().replace("-", " ")
    return {w for w in re.findall(r"[a-z][a-z0-9]{2,}", s) if w not in STOP}


def nums(s):
    return set(NUM.findall(s))


def elements(claim):
    """Split a claim 1 into elements: preamble, then body split at ';', wherein/whereby, list markers, ', and', dose items."""
    c = re.sub(r"^\s*\d+\s*[\.\)]\s*", "", claim)
    m = re.search(r"\b(comprising|consisting essentially of|consisting of|which comprises|comprises)\b\s*:?", c, re.I)
    parts = [c[: m.start()], c[m.end():]] if m else [c]
    out = [parts[0]]
    if len(parts) > 1:
        out += re.split(
            r";|\bwherein\b|\bwhereby\b|\(\s*(?:[a-h]|i{1,3}|iv|v|vi{0,3})\s*\)|\b[a-h]\.\s|,\s*and\s+"
            r"|,\s*(?=(?:a|an|about|from about)\s)|(?<=\D)\s(?=\d+(?:\.\d+)?\s*(?:-|to)\s*\d+(?:\.\d+)?\s*mg\b)",
            parts[1], flags=re.I)
    els = [e.strip(" ,.:;") for e in out]
    return [e for e in els if len(toks(e)) >= 1 or nums(e)]


def hit(el, text_toks, text_nums, threshold=0.6):
    """An element is present when >= 60% of its content words and all of its numbers occur in the text."""
    s, n = toks(el), nums(el)
    ok = (len(s & text_toks) / len(s) >= threshold) if s else True
    return ok and n <= text_nums


def rouge_l_f1(a, b):
    a, b = re.findall(r"\w+", a.lower()), re.findall(r"\w+", b.lower())
    if not a or not b:
        return np.nan
    dp = [0] * (len(b) + 1)
    for x in a:
        prev = 0
        for j, y in enumerate(b, 1):
            cur = dp[j]
            dp[j] = prev + 1 if x == y else max(dp[j], dp[j - 1])
            prev = cur
    lcs = dp[-1]
    if lcs == 0:
        return 0.0
    p, r = lcs / len(a), lcs / len(b)
    return 2 * p * r / (p + r)


def main():
    P = pd.read_csv(DATA / "filed_and_granted_claims_50.csv", dtype=str).set_index("patent")
    inputs = pd.read_json(DATA / "model_inputs_50.jsonl", lines=True, dtype={"patent": str}).set_index("patent")
    drafts = pd.read_csv(DATA / "drafts_250.csv", dtype=str)

    ref = {}
    for pat, row in P.iterrows():
        text = inputs.loc[pat, "input_text"]
        it, inn = toks(text), nums(text)
        for kind in ("filed", "granted"):
            cl = row[f"{kind}_claim1"]
            if isinstance(cl, str) and cl.strip():
                els = elements(cl)
                ref[(pat, kind)] = (els, [hit(e, it, inn) for e in els], cl)

    recs = []
    for _, d in drafts.iterrows():
        c1 = d.draft_claim1  # claim 1 as extracted from the draft claim set
        tt, tn = toks(c1), nums(c1)
        rec = dict(Item=d["item"], patent=d.patent, model=d.model, claim1_type=d.claim1_type)
        for kind in ("filed", "granted"):
            if (d.patent, kind) not in ref:
                continue
            els, att, cl = ref[(d.patent, kind)]
            h = [hit(e, tt, tn) for e in els]
            rec[f"{kind}_n_el"] = len(els)
            rec[f"{kind}_n_att"] = sum(att)
            rec[f"{kind}_cov"] = sum(h) / len(els)
            rec[f"{kind}_cov_att"] = sum(x and a for x, a in zip(h, att)) / sum(att) if sum(att) else np.nan
            rec[f"{kind}_rougeL"] = rouge_l_f1(c1, cl)
        recs.append(rec)
    S = pd.DataFrame(recs)
    S.to_csv(DATA / "auto_scores_filed_vs_granted.csv", index=False)
    print(S.groupby("model")[["filed_cov_att", "granted_cov_att", "filed_rougeL", "granted_rougeL"]].mean().round(2))


if __name__ == "__main__":
    main()
