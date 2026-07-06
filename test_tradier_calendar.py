import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()
token = os.environ.get("TRADIER_ACCESS_TOKEN")
headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
res = requests.get("https://api.tradier.com/v1/markets/fundamentals/calendars", params={"symbols": "AAPL"}, headers=headers)
print(json.dumps(res.json(), indent=2))
