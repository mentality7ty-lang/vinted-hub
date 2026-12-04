from sniper import analyze, settings
from runner import opportunity_payload
import re

def process(rows, notify, mark, test_mode=False):
    config=settings()
    stats={"received":len(rows),"sent":0,"ignored":0}
    for row in rows:
        ident=row["item_id"]
        if not re.fullmatch(r"[0-9]{1,24}",ident):
            raise ValueError("Invalid queue ID")
        payload=row["payload"]
        fictive=payload.get("name","").startswith("TEST FICTIF")
        if fictive != test_mode:
            continue
        result=analyze([payload],set(),config)
        if result:
            if result[0]["id"]!=ident:
                raise ValueError("Queue ID mismatch")
            msg=opportunity_payload(result[0])
            if test_mode:
                msg["embeds"][0].pop("url",None)
                msg["embeds"][0]["title"]="TEST FICTIF V14.8"
            notify(msg)
            stats["sent"]+=1
        else:
            stats["ignored"]+=1
        mark(ident)
    return stats

def self_test():
    item=dict(name="TEST FICTIF Nike",brand="Nike",url="https://www.vinted.fr/items/123",buy=25,sell=65,fees=5)
    rows=[dict(item_id="123",payload=item)]
    sent=[]; marked=[]
    assert process(rows,sent.append,marked.append,True)["sent"]==1
    assert marked==["123"] and "url" not in sent[0]["embeds"][0]
    assert process(rows,sent.append,marked.append,False)["sent"]==0
    assert len(sent)==1
    def fail(msg): raise RuntimeError("test")
    try: process(rows,fail,marked.append,True)
    except RuntimeError: pass
    else: raise AssertionError("Expected failure")
    assert marked==["123"]
    print("PASS: queue processing, test isolation, retry on send failure")

if __name__=="__main__":
    self_test()
