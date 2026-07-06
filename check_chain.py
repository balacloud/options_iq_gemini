import os, requests
from dotenv import load_dotenv
load_dotenv()
token = os.getenv("TRADIER_ACCESS_TOKEN")
headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
resp = requests.get("https://api.tradier.com/v1/markets/options/chains?symbol=SPCX&expiration=2026-07-17&greeks=true", headers=headers)
data = resp.json().get("options", {}).get("option", [])
for opt in data:
    bid, ask = opt.get("bid"), opt.get("ask")
    oi = opt.get("open_interest")
    delta = opt.get("greeks", {}).get("delta")
    if 0.45 <= abs(float(delta or 0)) <= 0.60:
        print(f"Type: {opt.get('option_type')}, Strike: {opt.get('strike')}, Bid: {bid}, Ask: {ask}, OI: {oi}, Delta: {delta}")
