"""Download a Google Patents page and print its first independent claim that is not cancelled.

Usage:  python fetch_claims.py US2019012345A1 [US10918595B2 ...]
The pre-grant publication numbers used in the study are listed in ../data/filed_and_granted_claims_50.csv.
Google Patents throttles requests; the script retries with back-off and pauses between pages.
"""
import re
import sys
import time

import requests

from gp_parse import parse_gp

UA = {"User-Agent": "Mozilla/5.0 (research; patent-claims-benchmark)"}


def get(url, tries=6):
    wait = 5
    for k in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            if r.status_code == 200 and len(r.content) > 20000:
                return r.text
            if r.status_code == 404 and k >= 1:
                return None
        except requests.RequestException:
            pass
        time.sleep(wait)
        wait = min(wait * 2, 90)
    return None


def first_live_independent(html):
    claims = parse_gp(html)["claims"]
    live = [c for c in claims if not re.search(r"cancel", c["text"][:80], re.I) and not c["dependent"] and len(c["text"]) > 40]
    return (live[0]["num"], live[0]["text"]) if live else (None, None)


if __name__ == "__main__":
    for pub in sys.argv[1:]:
        html = get(f"https://patents.google.com/patent/{pub}/en")
        if html is None:
            print(pub, "FAILED")
        else:
            num, text = first_live_independent(html)
            print(f"{pub}\tclaim {num}\t{text}")
        time.sleep(3)
