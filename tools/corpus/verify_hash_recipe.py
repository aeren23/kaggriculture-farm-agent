import json, hashlib, glob, csv, sys
PREFIXES=(24,48,100,136,200,300,400,719)
def stream_hashes(replay):
    steps=replay["steps"]; rows=[]
    for seat in (0,1):
        h=hashlib.sha256(); row={"seat":seat,"turns":max(0,len(steps)-1)}
        for t,step in enumerate(steps):
            if not t: continue
            a=step[seat].get("action") or {}
            h.update(json.dumps(a,sort_keys=True,separators=(",",":")).encode()); h.update(b"\0")
            if t in PREFIXES: row[f"stream_h{t}"]=h.hexdigest()[:16]
        rows.append(row)
    return rows
files=sorted(glob.glob("docs/web-search/top5_replays/*/replays_raw/*.json"))[:6]
want={}
for f in files:
    eid=f.split("episode-")[1].split("-replay")[0]; want[eid]=f
truth={}
for r in csv.DictReader(open("data/external/episodes_fresh/stream_hashes.csv",encoding="utf-8",errors="replace")):
    if r["episode_id"] in want: truth[(r["episode_id"],r["seat"])]=r
ok=bad=miss=0
for eid,f in want.items():
    rep=json.load(open(f,encoding="utf-8"))
    if "steps" not in rep and isinstance(rep,dict): rep=rep.get("replay",rep)
    for row in stream_hashes(rep):
        t=truth.get((eid,str(row["seat"])))
        if not t: miss+=1; continue
        for k in ("stream_h24","stream_h100","stream_h200","stream_h400","stream_h719"):
            if t.get(k):
                if t[k]==row.get(k): ok+=1
                else: bad+=1; print(f"  MISMATCH ep{eid} seat{row['seat']} {k}: csv={t[k]} local={row.get(k)}")
print(f"\nINTEGRITY: {ok} match, {bad} mismatch, {miss} seat-rows not in csv  (episodes checked: {len(want)})")
