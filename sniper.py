import json, os, re, sys, urllib.parse, urllib.request
from decimal import Decimal, InvalidOperation

BRANDS = ["Nike","Asics","Jordan","Adidas","New Balance","Puma","Reebok","Converse","Vans","Salomon","Hoka","On","Saucony","Mizuno","Under Armour","Champion","Fila","Umbro","Kappa","Lacoste","Carhartt WIP","Carhartt","Stüssy","Supreme","Palace","Bape","Patta","Obey","Dickies","HUF","Thrasher","Daily Paper","Fear of God","Essentials","Corteiz","Represent","Off-White","Stone Island","Ralph Lauren","Tommy Hilfiger","Hugo Boss","Calvin Klein","Gant","Fred Perry","Levi's","Diesel","G-Star RAW","Armani","Sandro","Maje","Ami Paris","A.P.C.","Kenzo","Maison Kitsuné","Acne Studios","COS","Uniqlo","Zara","The North Face","Patagonia","Columbia","Arc'teryx","Napapijri","Timberland","Dr. Martens","Moncler","Canada Goose","Burberry","Gucci","Prada","Dior","Louis Vuitton","Balenciaga","Givenchy","Versace","Saint Laurent"]
def settings():
    raw = os.getenv("SNIPER_BRANDS", "Nike,Asics,Jordan")
    allowed = {b.casefold() for b in BRANDS}
    selected = allowed if raw.strip() == "*" else {b.strip().casefold() for b in raw.split(",")}
    if not selected or not selected <= allowed:
        raise ValueError("Marques non reconnues")
    budget = Decimal(os.getenv("SNIPER_MAX_BUY", "50"))
    minimum = Decimal(os.getenv("SNIPER_MIN_MARGIN", "15"))
    if not all(v.is_finite() and 0 <= v <= 100000 for v in (budget, minimum)):
        raise ValueError("Critères invalides")
    return selected, budget, minimum

def normalize_feed(raw):
    rows = raw.get("items") if isinstance(raw, dict) else raw
    if not isinstance(rows, list) or len(rows) > 5000:
        raise ValueError("Format de flux invalide")
    return rows

def analyze(rows, seen, config=None):
    selected, budget, minimum = config if config is not None else settings()
    rows = normalize_feed(rows)
    results = []
    for row in rows:
        try:
            url = urllib.parse.urlparse(row["url"])
            item = re.match(r"^/items/(\d+)(?:[-/]|$)", url.path)
            if url.scheme != "https" or url.hostname not in ("vinted.fr", "www.vinted.fr") or url.username or url.password or not item:
                continue
            ident = item.group(1)
            brand = row["brand"].strip().casefold()
            buy, sell, fees = (Decimal(str(row[k])) for k in ("buy", "sell", "fees"))
            if not all(x.is_finite() and 0 <= x <= 100000 for x in (buy,sell,fees)):
                continue
            margin = sell-buy-fees
            if ident in seen or brand not in selected or buy > budget or margin < minimum:
                continue
            name = row["name"].strip()[:200]
            if not name:
                continue
            seen.add(ident)
            results.append(dict(id=ident,name=name,brand=row["brand"],url="https://www.vinted.fr/items/"+ident,buy=str(buy),sell=str(sell),fees=str(fees),margin=str(margin)))
        except (KeyError, TypeError, ValueError, AttributeError, InvalidOperation):
            continue
    return sorted(results,key=lambda x:Decimal(x["margin"]),reverse=True)

def self_test():
    base=dict(name="FICTIF Nike",brand="Nike",url="https://www.vinted.fr/items/123",buy=25,sell=65,fees=5)
    rows=[base,base,dict(base,url="https://www.vinted.fr/items/124",buy=51),dict(base,url="https://www.vinted.fr/items/125",sell=30),dict(base,url="https://www.vinted.fr/items/126",brand="Autre"),dict(base,url="https://example.com/items/127")]
    seen=set()
    config=({"nike","asics","jordan"},Decimal(50),Decimal(15))
    out=analyze(rows,seen,config)
    assert len(out)==1 and out[0]["margin"]=="35"
    assert analyze(rows,seen,config)==[]
    assert len(BRANDS)==76
    assert len(analyze({"items":[dict(base,brand="Adidas")]},set(),({"adidas"},Decimal(30),Decimal(20))))==1
    assert analyze([base],set(),({"nike"},Decimal(20),Decimal(15)))==[]
    assert analyze([base],set(),({"nike"},Decimal(50),Decimal(36)))==[]
    print("PASS: marge, budget, marques, URL et doublons")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        self_test()
    else:
        raise SystemExit("Aucun flux autorisé configuré. Utiliser --test.")
