import os,json,urllib.request,urllib.error,time
from queue_worker import process
BASE="https://chvcdjzsjjctxprazhpa.supabase.co/functions/v1/"
def call(url,token=None,data=None):
    headers={"Content-Type":"application/json","User-Agent":"VintedHub/1.0 (GitHub Actions)"}
    if token: headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(url,headers=headers,data=None if data is None else json.dumps(data).encode())
    try:
        with urllib.request.urlopen(req,timeout=25) as r:
            raw=r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raise RuntimeError("HTTP "+str(e.code)) from None
def main():
    token=os.environ["VH_WORKER_TOKEN"]
    url=BASE+"vinted-worker?mode=test"
    ingest=os.environ["VH_INGEST_TOKEN"]
    ident="999"+str(time.time_ns())
    item=dict(name="TEST FICTIF V14.8 Nike",brand="Nike",cat="Sneakers",url="https://www.vinted.fr/items/"+ident,buy=25,sell=65,fees=5)
    assert call(BASE+"vinted-ingest",ingest,[item])["inserted"]==1
    rows=[r for r in call(url,token) if r["item_id"]==ident]
    assert len(rows)==1
    def mark(i): assert call(url,token,{"item_id":i})["updated"]==1
    def notify(msg): call(os.environ["DISCORD_WEBHOOK_URL"],data=msg)
    assert process(rows,notify,mark,True)["sent"]==1
    assert all(r["item_id"]!=ident for r in call(url,token))
    print("PASS: ingest, queue read, analysis, Discord, acknowledgement")
if __name__=="__main__": main()
