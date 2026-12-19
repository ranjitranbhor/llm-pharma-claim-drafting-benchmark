# Google Patents download + parsing (US granted patents)
import re, time
import requests
from bs4 import BeautifulSoup

UA = {"User-Agent": "Mozilla/5.0 (research; patent-claims-benchmark)"}


def gp_url(patent):
    """'12,551,461' / 'US12551461B2' -> Google Patents URL (tries B2, then B1)."""
    n = re.sub(r"[^0-9]", "", str(patent))
    return [f"https://patents.google.com/patent/US{n}{k}/en" for k in ("B2", "B1")]


def _txt(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el else ""


def parse_gp(html_text):
    s = BeautifulSoup(html_text, "lxml")
    meta = lambda n: (s.find("meta", attrs={"name": n}) or {}).get("content", "").strip()
    rec = {"title": meta("DC.title"),
           "grant_date": "", "priority_date": "", "filing_date": "",
           "abstract": _txt(s.find("section", attrs={"itemprop": "abstract"}))}
    for k, prop in (("grant_date", "publicationDate"), ("priority_date", "priorityDate"),
                    ("filing_date", "filingDate")):
        t = s.find(attrs={"itemprop": prop})
        rec[k] = (t.get("datetime") or _txt(t)) if t else ""
    # the first publicationDate on the page is the patent's own (grant) date
    # claims
    claims = []
    sec = s.find("section", attrs={"itemprop": "claims"})
    if sec:
        for c in sec.select("div.claim[num]"):
            num = int(re.match(r"\d+", c["num"]).group())
            text = _txt(c)
            text = re.sub(r"^\s*\d+\s*\.\s*", "", text)
            dep = c.find("claim-ref") is not None or bool(
                re.search(r"\b(of|according to|as claimed in|as defined in|as in) claim \d+", text[:200], re.I))
            claims.append({"num": num, "text": text, "dependent": dep})
    claims.sort(key=lambda x: x["num"])
    # de-duplicate (nested div.claim)
    seen, uniq = set(), []
    for c in claims:
        if c["num"] not in seen:
            seen.add(c["num"]); uniq.append(c)
    rec["claims"] = uniq
    # description
    d = s.find("section", attrs={"itemprop": "description"})
    paras = []
    if d:
        for el in d.find_all(["heading", "p", "div"], recursive=True):
            if el.name == "div" and el.find(["p", "div"]):
                continue
            t = _txt(el)
            if t and (not paras or t != paras[-1]):
                paras.append(t)
    rec["description"] = "\n".join(paras)
    return rec


def fetch_patent(patent, sleep=1.5, retries=4):
    """Download one US patent from Google Patents; retries on throttling (404/429/503)."""
    last = None
    for attempt in range(retries):
        for url in gp_url(patent):
            try:
                r = requests.get(url, headers=UA, timeout=40)
            except requests.RequestException as e:
                last = str(e); continue
            last = r.status_code
            if r.status_code == 200 and 'itemprop="claims"' in r.text:
                rec = parse_gp(r.content.decode("utf-8", errors="replace"))
                rec.update(patent=patent, url=url)
                time.sleep(sleep)
                return rec
            time.sleep(sleep)
        time.sleep(sleep * (3 ** attempt))      # back off: 1.5 s, 4.5 s, 13.5 s ...
    raise RuntimeError(f"{patent}: not retrieved from Google Patents (last status {last})")


STRUCTURE_IN_CLAIM = re.compile(
    r"\bformulae?\s*\([ivx0-9a-z]{1,4}\)\s*(:|and\b|or\b|,|wherein)|\bformulae?\s+[ivx]{1,4}[a-z]?\s*:"
    r"|following (chemical )?structur|structural formula\s*:|\bstructure\s*:|\bcompound\s+[ivx]+[a-z]?\s*:", re.I)


def has_structure_drawing(claim_text):
    """True if the claim refers to a drawn chemical structure that is lost in the text."""
    return bool(STRUCTURE_IN_CLAIM.search(claim_text))


def claim_type(claim_text):
    """Classify a claim by its preamble (text before 'comprising/consisting/wherein/...')."""
    t = claim_text.lower().strip()
    pre = re.split(r"\b(comprising|consisting|consists|comprises|wherein|which|characterized|that)\b|:", t, maxsplit=1)[0][:200]
    if re.search(r"^(a |an |the )?process\b", pre) or re.search(r"^(a |an |the )?method\b.*\b(prepar|mak|manufactur|produc|synthes|purif|obtain|steriliz|crystalliz)", pre):
        return "process / manufacture"
    if re.search(r"^(a |an |the )?(method|use)\b", pre):
        return "method of treatment / use"
    if re.search(r"crystalline|polymorph|solid form|\bform [a-z0-9]\b|amorphous|co-?crystal|solvate", pre):
        return "crystalline form / salt"
    if re.search(r"^(a |the )?(compound|salt)\b", pre):
        return "compound"
    if re.search(r"composition|formulation|tablet|capsule|solution|suspension|injection|dosage form|kit|emulsion|spray|vial|syringe|pen\b|product|preparation|device|lyophili|material|medicament", pre):
        return "composition / formulation"
    return "other"
