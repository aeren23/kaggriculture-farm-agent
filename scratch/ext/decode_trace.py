import sys, json, collections
sys.path.insert(0, "data/external/reference-agents")
import broker_bea as bb
T = bb._TRACE
print("trace steps:", len(T))
print("step0:", json.dumps(T[0])[:600])
print("step1:", json.dumps(T[1])[:600])
json.dump(T, open("scratch/ext/meta_trace.json","w"))
# market order histogram by day
byday = collections.defaultdict(collections.Counter)
for step, a in enumerate(T):
    d = step // 24
    for o in (a.get("market") or []):
        key = o[0] if o[0] not in ("BUY_SEED","BUY_ANIMAL","BUY_PRODUCT","SELL") else f"{o[0]} {o[1]}"
        byday[d][key] += (o[2] if len(o)>2 and isinstance(o[2],int) else 1)
print("\n=== market orders per day (first 12 days) ===")
for d in range(0, 12):
    print(d, dict(byday[d]))
