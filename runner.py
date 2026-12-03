import json, os, pathlib, tempfile, urllib.request, urllib.parse
from sniper import analyze

STATE = pathlib.Path("sniper-state.json")
def save(seen):
    with tempfile.NamedTemporaryFile(mode="w",dir=STATE.parent,delete=False) as f:
        json.dump(sorted(seen),f)
    os.replace(f.name,STATE)

def request(url, payload=None):
    req=urllib.request.Request(url,data=payload,headers={"Content-Type":"application/json","User-Agent":"VintedHub/1.0"})
    try:
        with urllib.request.urlopen(req,timeout=20) as res:
            return res.read(5000001)
    except Exception:
        raise RuntimeError("Requête distante échouée") from None

def main():
    feed=os.environ.get("AUTHORIZED_FEED_URL","")
    if not feed:
        print("En attente d'un flux autorisé; aucune notification.")
        return
    p=urllib.parse.urlparse(feed)
    if p.scheme!="https" or not p.hostname or p.username or p.password or "vinted" in p.hostname.lower():
        raise SystemExit("Flux HTTPS tiers autorisé requis")
    hook=os.environ.get("DISCORD_WEBHOOK_URL","")
    h=urllib.parse.urlparse(hook)
    if h.scheme!="https" or h.hostname not in ("discord.com","discordapp.com") or not h.path.startswith("/api/webhooks/"):
        raise SystemExit("Webhook absent ou invalide")
    raw=request(feed)
    if len(raw)>5000000: raise SystemExit("Flux trop volumineux")
    rows=json.loads(raw)
    if isinstance(rows,dict): rows=rows.get("items")
    if not isinstance(rows,list) or len(rows)>5000: raise SystemExit("Format de flux invalide")
    seen=set(json.loads(STATE.read_text())) if STATE.exists() else set()
    for a in analyze(rows,set(seen))[:10]:
        payload={"username":"Vinted Hub Sniper","allowed_mentions":{"parse":[]},"embeds":[{"title":a["name"],"url":a["url"],"description":"Achat "+a["buy"]+" € | Revente estimée "+a["sell"]+" € | Frais "+a["fees"]+" € | Marge estimée "+a["margin"]+" €"}]}
        request(hook,json.dumps(payload).encode())
        seen.add(a["id"])
        save(seen)
    print("Analyse terminée")
if __name__=="__main__":
    main()
