import csv
from collections import Counter, defaultdict
import statistics as st
D = "data/external/episodes_fresh"

seat_sub, seat_rating = {}, {}
for r in csv.DictReader(open(f"{D}/episodes.csv", encoding="utf-8", errors="replace")):
    if r["type"] != "EPISODE_TYPE_PUBLIC": continue
    for s in (0, 1):
        k = (r["episode_id"], str(s))
        seat_sub[k] = r[f"sub_{s}"]
        try: seat_rating[k] = float(r[f"rating_{s}"])
        except (ValueError, TypeError): pass

COLS = ["stream_h24", "stream_h48", "stream_h100", "stream_h136",
        "stream_h200", "stream_h300", "stream_h400", "stream_h719"]
TURNS = [24, 48, 100, 136, 200, 300, 400, 719]

sub_fp = defaultdict(lambda: defaultdict(set))
sub_eps = Counter()
sub_rating = defaultdict(list)
for r in csv.DictReader(open(f"{D}/stream_hashes.csv", encoding="utf-8", errors="replace")):
    k = (r["episode_id"], r["seat"])
    sub = seat_sub.get(k)
    if sub is None: continue
    if r["turns"] != "719": continue          # only complete games
    sub_eps[sub] += 1
    if k in seat_rating: sub_rating[sub].append(seat_rating[k])
    for c in COLS:
        if r[c]: sub_fp[sub][c].add(r[c])

MIN_EPS = 8
cand = [s for s in sub_eps if sub_eps[s] >= MIN_EPS and sub_rating.get(s)]
print(f"submissions with >={MIN_EPS} complete episodes and a rating: {len(cand)}")

BANDS = [(2600, 9999, "TOP  >=2600"), (2300, 2600, "HIGH 2300-2600"),
         (2000, 2300, "MID  2000-2300"), (1600, 2000, "LOW  1600-2000"),
         (0, 1600, "BOT  <1600")]
print("\n'first divergence turn' = first horizon where a submission produced >1 distinct")
print("action stream across its OWN episodes. Higher = more scripted / less reactive.\n")
hdr = "band              n  " + "  ".join(f"t{t:<4}" for t in TURNS) + "   med.div"
print(hdr); print("-" * len(hdr))
for lo, hi, name in BANDS:
    subs = [s for s in cand if lo <= st.median(sub_rating[s]) < hi]
    if not subs: continue
    row, divs = [], []
    for c, t in zip(COLS, TURNS):
        frac = sum(1 for s in subs if len(sub_fp[s][c]) > 1) / len(subs)
        row.append(f"{frac*100:>4.0f}%")
    for s in subs:
        d = 999
        for c, t in zip(COLS, TURNS):
            if len(sub_fp[s][c]) > 1: d = t; break
        divs.append(d)
    med = st.median(divs)
    print(f"{name:<15} {len(subs):>3}  " + "  ".join(row) + f"   {med:>6.0f}")

# where do WE sit
OURS = {"55680246","55727292","55750947","55784274","55803849"}
print("\n=== our own submissions ===")
for s in sorted(OURS):
    if s not in sub_eps: print(f"  {s}: not in corpus"); continue
    d = 999
    for c, t in zip(COLS, TURNS):
        if len(sub_fp[s][c]) > 1: d = t; break
    r = st.median(sub_rating[s]) if sub_rating.get(s) else float("nan")
    print(f"  {s}: {sub_eps[s]:>3} eps, median rating {r:>7.1f}, first divergence turn {d}")
