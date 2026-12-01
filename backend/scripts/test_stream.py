import requests
import time

start = time.time()
r = requests.post("http://localhost:3000/api/query", json={"query": "How do I run tests?"}, stream=True)

for line in r.iter_lines():
    if line:
        decoded = line.decode("utf-8")
        if any(k in decoded for k in ["event: meta", "event: done", "guardrail_status"]):
            print(f"[{round(time.time() - start, 2)}s]", decoded[:120])

print("Total elapsed:", round(time.time() - start, 2), "s")

