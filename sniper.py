import json, os, re, sys, urllib.parse, urllib.request
from decimal import Decimal, InvalidOperation

def analyze(rows, seen):
    results = []
    for row in rows:
        try:
            url = urllib.parse.urlparse(row["url"])
            item = re.match(r"^/items/(\d+)(?:[-/]|$)", url.path)
            if url.scheme != "https" or url.hostname not in ("vinted.fr", "www.vinted.fr") or not item:
                continue
            ident = item.group(1)
            brand = row["brand"].strip().lower()
            buy, sell, fees = (Decimal(str(row[k])) for k in ("buy", "sell", "fees"))
            if not all(x.is_finite() and 0 <= x <= 100000 for x in (buy,sell,fees)):
                continue
            margin = sell-buy-fees
            if ident in seen or brand not in ("nike","asics","jordan") or buy > 50 or margin < 15:
                continue
            name = str(row["name"])[:200]
            seen.add(ident)
            results.append(dict(id=ident,name=name,url="https://www.vinted.fr/items/"+ident,buy=str(buy),sell=str(sell),fees=str(fees),margin=str(margin)))
        except (KeyError, TypeError, ValueError, AttributeError, InvalidOperation):
            continue
    return sorted(results,key=lambda x:Decimal(x["margin"]),reverse=True)

def self_test():
    base=dict(name="FICTIF Nike",brand="Nike",url="https://www.vinted.fr/items/123",buy=25,sell=65,fees=5)
    rows=[base,base,dict(base,url="https://www.vinted.fr/items/124",buy=51),dict(base,url="https://www.vinted.fr/items/125",sell=30),dict(base,url="https://www.vinted.fr/items/126",brand="Autre"),dict(base,url="https://example.com/items/127")]
    seen=set()
    out=analyze(rows,seen)
    assert len(out)==1 and out[0]["margin"]=="35"
    assert analyze(rows,seen)==[]
    print("PASS: marge, budget, marques, URL et doublons")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        self_test()
    else:
        raise SystemExit("Aucun flux autorisé configuré. Utiliser --test.")
