import json, tempfile, pathlib, os
from unittest.mock import patch
import runner
from sniper import BRANDS, self_test

def test_chain():
    self_test()
    base = dict(name="TEST FICTIF", brand="Nike", buy=25, sell=65, fees=5, url="https://www.vinted.fr/items/123")
    rows = [base, base, dict(base, url="https://www.vinted.fr/items/124", brand="Adidas"), dict(base, url="https://www.vinted.fr/items/125", buy=51), dict(base, url="https://www.vinted.fr/items/126", sell=30), dict(base, url="https://example.com/items/127")]
    sent = []
    def fake_request(url, payload=None):
        if payload is None:
            return json.dumps({"items": rows}).encode()
        sent.append(json.loads(payload))
        return b""
    with tempfile.TemporaryDirectory() as tmp, patch.object(runner, "STATE", pathlib.Path(tmp)/"state.json"), patch.object(runner, "request", fake_request), patch.dict(os.environ, {"DISCORD_STATS_WEBHOOK_URL":"", "DISCORD_LOGS_WEBHOOK_URL":"", "AUTHORIZED_FEED_URL":"https://example.com/feed", "DISCORD_WEBHOOK_URL":"https://discord.com/api/webhooks/test/test", "SNIPER_BRANDS":"*", "SNIPER_MAX_BUY":"50", "SNIPER_MIN_MARGIN":"15"}):
        runner.main()
        assert len(sent)==2
        assert all("35" in p["embeds"][0]["description"] for p in sent)
        assert set(json.loads(runner.STATE.read_text()))=={"123","124"}
        runner.main()
        assert len(sent)==2
    print("PASS: flux, filtrage, payload Discord et doublons entre executions")
    return sent

if __name__=="__main__":
    sent=test_chain()
    if os.getenv("SEND_TEST_DISCORD")=="true":
        hook=os.environ["DISCORD_WEBHOOK_URL"]
        from urllib.parse import urlparse
        u=urlparse(hook)
        assert u.scheme=="https" and u.hostname=="discord.com" and u.path.startswith("/api/webhooks/") and not u.username and not u.password
        for p in sent:
            p["username"]="Vinted Hub - TEST V14.4"
            p["embeds"][0].pop("url",None)
            p["embeds"][0]["title"]="TEST FICTIF - aucune annonce réelle"
            runner.request(hook,json.dumps(p).encode())
        print("PASS: notifications de test envoyees")
