import requests
import time

q = "how to improve latency of spring boot application"
start = time.time()
r = requests.post("http://localhost:3000/api/query", json={"query": q}, stream=True)

answer_tokens = []
sources = []

for line in r.iter_lines():
    if line:
        decoded = line.decode("utf-8")
        if decoded.startswith("event: meta"):
            print(f"[{round(time.time() - start, 2)}s] Metadata ready")
        elif decoded.startswith("data:"):
            payload_str = decoded.replace("data:", "").strip()
            if payload_str.startswith("{"):
                import json
                try:
                    data = json.loads(payload_str)
                    if "sources" in data and not sources:
                        sources = data["sources"]
                    if "text" in data:
                        answer_tokens.append(data["text"])
                except:
                    pass

full_answer = "".join(answer_tokens)
print(f"Total time: {round(time.time() - start, 2)}s")
print("\n--- SOURCES RETRIEVED ---")
for s in sources:
    print(f"[{s.get('label')}] {s.get('title')} ({s.get('source_type')}) -> {s.get('url')}")

print("\n--- ANSWER ---")
print(full_answer[:500] + ("..." if len(full_answer) > 500 else ""))

