import requests
import json
res = requests.get("http://localhost:5002/scan/universal")
print(json.dumps(res.json(), indent=2))
