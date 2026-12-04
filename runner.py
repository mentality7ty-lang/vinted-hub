import json, os, pathlib, tempfile, urllib.request, urllib.parse
from sniper import analyze, normalize_feed
from decimal import Decimal
from datetime import datetime, timezone

def opportunity_payload(a):
    cost=Decimal(a['buy'])+Decimal(a['fees'])
    roi=f"{Decimal(a['margin'])/cost*100:.1f} %" if cost else 'Non calculable'
    fields=[{'name':k,'value':v,'inline':True} for k,v in [('Marque',a['brand'][:100]),('Achat',a['buy']+' €'),('Revente estimée',a['sell']+' €'),('Frais estimés',a['fees']+' €'),('Marge estimée',a['margin']+' €'),('ROI estimé',roi)]]
    return {'username':'Vinted Hub Sniper','allowed_mentions':{'parse':[]},'embeds':[{'title':a['name'],'url':a['url'],'color':0x56edb8,'description':'Marge estimée '+a['margin']+' € — vérifier état, authenticité et prix avant achat.','fields':fields,'timestamp':datetime.now(timezone.utc).isoformat(),'footer':{'text':'Vinted Hub • Estimations non garanties'}}]}

def report(kind, message):
    print(kind+': '+message)
    hook=os.getenv('DISCORD_'+kind.upper()+'_WEBHOOK_URL','')
    if not hook: return
    u=urllib.parse.urlparse(hook)
    if u.scheme!='https' or u.hostname!='discord.com' or u.username or u.password or not u.path.startswith('/api/webhooks/'): return
    try: request(hook,json.dumps({'username':'Vinted Hub '+kind,'content':message,'allowed_mentions':{'parse':[]}}).encode())
    except Exception: print('Rapport Discord non transmis')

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
    rows=normalize_feed(rows)
    seen=set(json.loads(STATE.read_text())) if STATE.exists() else set()
    candidates=analyze(rows,set(seen))
    sent=0
    for a in candidates[:10]:
        payload=opportunity_payload(a)
        request(hook,json.dumps(payload).encode())
        seen.add(a["id"])
        save(seen)
        sent+=1
    report("stats",f"Analyse : {len(rows)} lignes reçues | {len(candidates)} opportunités inédites | {sent} alertes envoyées | {len(rows)-len(candidates)} lignes non retenues (doublons inclus) | {len(candidates)-sent} en attente")
if __name__=="__main__":
    try: main()
    except Exception:
        report("logs","Échec de l’analyse. Consulter GitHub Actions.")
        raise
