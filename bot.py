#!/usr/bin/env python3
"""Conservative forex momentum bot for predicted.gg paper trading.

Strategy: 5-trading-day momentum from frankfurter.dev daily reference rates.
Each run opens the top-3 momentum signals at ~5% of equity notional each
(~15% total), long if the pair rose, short if it fell. MPPM(gamma=10)
penalizes volatility heavily, so sizing stays small and diversified.
Orders are tagged mf1.<commit8>.<n> as the bounty requires.
API key: env CT_API_KEY, or the local hidden agent file (never committed).
"""
import json, os, sys, urllib.request, datetime

BASE = "https://predicted.gg"
# pair -> (symbol, base_ccy, quote_ccy); only pairs listed on the venue
PAIRS = {
    "EURUSD": ("EUR-USD.MASSIVE_FX", "EUR", "USD"),
    "GBPUSD": ("GBP-USD.MASSIVE_FX", "GBP", "USD"),
    "USDJPY": ("USD-JPY.MASSIVE_FX", "USD", "JPY"),
    "AUDUSD": ("AUD-USD.MASSIVE_FX", "AUD", "USD"),
    "USDCAD": ("USD-CAD.MASSIVE_FX", "USD", "CAD"),
    "USDCHF": ("USD-CHF.MASSIVE_FX", "USD", "CHF"),
    "EURGBP": ("EUR-GBP.MASSIVE_FX", "EUR", "GBP"),
    "EURJPY": ("EUR-JPY.MASSIVE_FX", "EUR", "JPY"),
}
COMMIT8 = "forex001"
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trades.log")

def key():
    k = os.environ.get("CT_API_KEY")
    if k: return k
    p = os.path.expanduser("~/workspace/goals/make-fun/hidden_files/predicted-agent.json")
    return json.load(open(p))["api_key"]

def api(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
        headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode(errors="replace") or "{}")

def rates():
    end = datetime.date.today()
    start = end - datetime.timedelta(days=16)
    url = f"https://api.frankfurter.dev/v1/{start}..{end}?base=USD&symbols=EUR,GBP,JPY,AUD,CAD,CHF,NZD"
    with urllib.request.urlopen(url, timeout=30) as r:
        d = json.load(r)
    days = sorted(d["rates"])
    series = {c: [1.0 if c == "USD" else d["rates"][day][c] for day in days]
              for c in ["USD", "EUR", "GBP", "JPY", "AUD", "CAD", "CHF", "NZD"]}
    return days, series  # series[c] = units of c per 1 USD

def momentum():
    days, s = rates()
    out = []
    for pair, (sym, b, q) in PAIRS.items():
        # pair price = quote per base = (quote per USD)/(base per USD)
        px = [s[q][i] / s[b][i] for i in range(len(days))]
        mom = px[-1] / px[-6] - 1 if len(px) >= 6 else px[-1] / px[0] - 1
        out.append((abs(mom), pair, sym, mom, px[-1]))
    return sorted(out, reverse=True)

def log(msg):
    line = f"{datetime.datetime.now(datetime.timezone.utc).isoformat()} {msg}"
    print(line)
    with open(LOG, "a") as f: f.write(line + "\n")

def main():
    _, acct = api("GET", "/v1/account")
    equity = float(acct.get("equity") or acct.get("cash") or 100000)
    _, pos = api("GET", "/v1/positions")
    items = pos.get("items") or pos.get("positions") or (pos if isinstance(pos, list) else [])
    held = {p["symbol"]: float(p.get("qty") or 0) for p in items}
    log(f"equity={equity:.2f} positions={held}")
    # sequence number from log to keep client_order_id unique
    n = 0
    if os.path.exists(LOG):
        n = sum(1 for l in open(LOG) if "order " in l)
    placed = 0
    for absmom, pair, sym, mom, px in momentum():
        if placed >= 3: break
        side = "buy" if mom > 0 else "sell"
        # skip if already holding same direction in this symbol (diversify)
        if sym in held and ((held[sym] > 0) == (side == "buy")):
            continue
        notional = round(equity * 0.05, 2)
        n += 1
        body = {"client_order_id": f"mf1.{COMMIT8}.{n}", "symbol": sym,
                "asset_class": "fx", "side": side, "type": "market",
                "time_in_force": "gtc", "notional": str(notional),
                "position_effect": "open"}
        status, resp = api("POST", "/v1/orders", body)
        log(f"order {body['client_order_id']} {pair} {side} notional={notional} "
            f"mom5d={mom:+.4%} ref_px={px:.5f} http={status} resp={json.dumps(resp)[:500]}")
        if status in (200, 201, 202):
            placed += 1
    log(f"placed={placed}")

if __name__ == "__main__":
    main()
