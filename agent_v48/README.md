# `agent_v48/` — kaitofukami v48, adopted whole and unmodified

**Status: CANDIDATE UNDER EVALUATION. Not shipped, not submitted.** The shipped submission
is still `agent_route/main.py` (the melon-20 pair). Nothing in this directory is on the
submission path until the bench in §4 returns and a GO is recorded.

---

## 1. Provenance

| | |
|---|---|
| Source | Kaggle notebook `kaitofukami/40-40-early-floor-39-46-top-10-v48-fast-routes` |
| Title | *40/40 Early Floor \| 39/46 Top-10 \| v48 Fast Routes* |
| Votes at pull | 126 (2nd-highest route notebook in the competition) |
| Last run | 2026-08-24 |
| Pulled | 2026-08-29, `kaggle kernels pull`, into `docs/web-search/notebooks-2026-08-29/` |
| Extracted by | `docs/research/scan_all_routes.py` (data-only decode; nothing is exec'd during extraction) |

**`main.py` in this directory is byte-identical to what the notebook itself produces.**
The notebook asserts its own artifact and we reproduce both assertions as an integrity gate:

```
len(agent_bytes) == 107008                                              ✓
sha256           == dadee25a9840313218384208c53b2c4752f82c3209cc654632e0b96c65e2664a  ✓
```

Re-verify at any time:

```bash
python -c "import hashlib;print(hashlib.sha256(open('agent_v48/main.py','rb').read()).hexdigest())"
```

## 2. Rules basis

Competition rules **§6b/§6c** cover publicly shared Competition Code on Kaggle's own
notebooks — the same basis under which `agent_route/` was adopted (see
`agent_route/README.md` "Rules basis"). This package is public, unmodified, and its
provenance is recorded above.

**The reference-agents dataset's base85 `_TRACE` blob remains excluded** and is not present
here. Verified by search over the decoded source:

| token | occurrences |
|---|---|
| `_TRACE` | 0 |
| `reference_agents` | 0 |
| `rancher_rita` / `broker_bea` / `closer_cleo` / `ledger_lena` / `slotter_silas` | 0 |

## 3. What it is, and why it is a candidate

`docs/analyzes/loss-anatomy-2026-08-28.md` §3 localised our losses to days 15–20, and
`route-inventory-reopened-2026-08-29.md` established that our two-table day-7 latch is the
narrowest selector in the field. v48 is the opposite end of that axis:

- **Six routes** — `default`, `farm_fast`, `yarn_fast`, `yarn_second`, `yarn_third`,
  `bakery_capital` — profiled at melon 11 / strawberry 32–41 / wheat 128–134 / carrot 12–20.
- **A progressive router**, `v48.fast_route_router` (5,490 bytes), reading
  `town.unlocked_shops`: YARN_STORE ×7, FARMERS_MARKET ×5, PET_CAFE ×2, `step` ×17.
- The routes share prefixes and diverge at steps **88 / 120 / 153 / 185 / 216** — five
  staged commitments as the town reveals itself, against our single decision at step 168.

Twelve modules are bundled and loaded via `exec(compile(...))` into `sys.modules`:
`scripts.v21_route_memory_search`, `v19_terminal`, `scripts.v19_terminal`,
`scripts.v22_market_impact`, `scripts.v22_weed_repair`, `v23.state_encoder`,
`v23.simulator`, `v23.policy_library`, `v23.planner`, `v24.market_maker`, `v44.gold_floor`,
`v48.fast_route_router`.

`frontier_v156` — the candidate that beat our shipped build in
`route-inventory-reopened-2026-08-29.md` §7 — is a **two-route** build carrying two of this
family's six profiles. What we benched there was a fragment of this system.

## 4. Gates

| gate | result |
|---|---|
| sha256 / length match the notebook's own asserts | **PASS** (§1) |
| compiles | **PASS** |
| imports only stdlib (`base64`, `json`, `sys`, `types`, `zlib`) + its own bundled modules | **PASS** — self-contained |
| excluded sources absent | **PASS** (§2) |
| entry point resolves | **PASS** — `_kaggle_submission_entrypoint` |
| runs clean | **PASS** — `DONE` on 6/6 smoke episodes vs `pass` / `random` / shipped; `plost` 5, `alost` 0 |
| `actTimeout` headroom | **PASS** — mean **0.3 ms**/turn, p99 **0.9 ms**, max 95 ms (one-time module load). At CLAUDE.md's assumed 8× Kaggle derate that is ~7 ms p99 against a 1 s budget. |
| head-to-head smoke vs shipped | v48 wins both seeds: $99,539–$93,352 and $99,378–$91,675 |
| **full field bench** | **pending** — 3 candidates × 12 opponents × 12 seeds × 2 seats = 864 episodes, RNG-matched, shop-draw integrity gate, handicap curve calibrated to the live heavy rate |

The smoke result is two seeds against one opponent — deliberately *not* treated as evidence.
A six-seed run is exactly what produced the withdrawn REJECT in
`route-inventory-reopened-2026-08-29.md` §4, so nothing here is decided below the full
protocol.

## 5. Local modifications

**None.** The file is pristine.

If this package is adopted, the only change contemplated is the outer entry-point
`try/except` that `agent_route/main.py` carries — a pure safety wrapper that converts an
uncaught exception into a `PASS` instead of an `ERROR`/forfeit for the whole episode. That
is a deployment guard, not behaviour, and it would be recorded here when applied.

**What must NOT be done to it** (CLAUDE.md rule 10, eight measured failures): do not edit
cells in its route tables, do not mix its routes with ours, do not substitute our
`agent_route/` guards into it. Its router was derived jointly with its routes; the package
is replaced entire or left alone.
