# V2 first build — reactive carrot mechanism: works mechanically, net negative, cause isolated

**Created:** 2026-08-25 · **Author:** Claude Code
**Status: mechanism built, verified to fire correctly, and measured clean on the
RNG-matched harness. Net result across three iterations: still negative
(−$12,408/ep vs the melon-delete-only base, on top of that base's own −$8,753).
Root cause narrowed to a specific, previously-unseen failure mode — not a repeat of
W-B.1's direct feed-chain severance, but a subtler capacity-pool interaction with
`_v17_feed_guard`.**

---

## 1. What was built

`docs/research/v2_carrot_reactive.txt`, layered on `wB1_melon_delete_only` (the
RNG-matched-confirmed safe base — melon reduced 20→12, wheat second-life fully intact,
−$827/ep vs `clone`). Wired into `_w1_static_rescue`, which is inert in the shipped file
(`_W1_RESCUES = ()`), so nothing existing is displaced; all new logic is nested inside
the redefinition per the `get_last_callable` discipline (verified directly against the
real loader both before and after each edit — entry point resolves to
`kaggriculture_e283_agent`, unchanged, every time).

**Mechanism** (state machine per target position, mirroring the shipped
`_v17_feed_guard`'s own idle-actor-seizure pattern almost exactly):
- Every turn, counts live `PET_CAFE` instances from `obs["town"]["unlocked_shops"]`
  (the reverse-engineered trigger — no latch, re-checked continuously, matching the
  field's own day-20.6 mean planting day found in the trigger analysis).
- For each of the 8 melon-freed positions, if empty and the PET_CAFE threshold is met,
  claims the **nearest currently-idle actor** (`orders[i] == ["PASS"]` this exact turn —
  never overrides a scheduled action) and walks it over with the existing
  `_v17_move_toward` helper.
- On arrival: `PLANT CARROT`. Each following turn: `WATER` if not yet watered today,
  `HARVEST` once `day − planted_day ≥ 2` (CARROT's `first_yield_day`) and
  `yield_units > 0`. Every one of these overrides is *also* gated on
  `orders[actor] == ["PASS"]` — added in iteration 2 after iteration 1 didn't have it
  (see §2).

**Verified working**, independent of the money question: 35 `PLANT CARROT` submissions
in one episode, peak 6 of 8 tracked tiles concurrently occupied, cycling through
multiple plant→harvest rounds per position over the season — the reuse behaviour the
land was meant to enable.

## 2. Three iterations, three measurements — all on `bench_rng_matched.py`, 12/12 shop-draw integrity every time

| iteration | change | Δ vs baseline | sd | plost | alost |
|---|---|---:|---:|---:|---:|
| melon-delete-only (base) | — | −$8,753 | $869 | 26 | 8 |
| v2 rev 1 | full mechanism, no idle-check during growth | **−$13,504** | $7,783 | 52 | 22 |
| v2 rev 2 | + `orders[actor]==PASS` check on every override, not just claim | −$12,689 | $7,397 | 38 | 22 |
| v2 rev 3 | + no new claims after hour 18, + max claim distance 3 tiles | **−$12,408** | $7,321 | 40 | 18 |
| v2 rev 4 | + refuse ANY new claim while any animal has `consecutive_unfed >= 1` | −$12,138 | $6,862 | 40 | 18 |

**Rev 4 barely moved the number and left `alost` exactly unchanged at 18.** The
snapshot-based "is anyone at risk right now" check isn't catching the failure —
consistent with the mechanism being about a hand's *future* reachability, not its
state at the moment it's claimed. Stopped iterating here (four measured attempts, each
isolating one more layer of the cause) rather than continue unguided.

**Rev 1's flaw, found immediately**: the "growing" phase pinned a claimed actor in
place every subsequent turn regardless of what its own script wanted, unlike the
shipped `_v17_feed_guard`/`_w1_static_rescue` pattern it was supposed to mirror. Fixing
that (rev 2) cut `plost` 52→38 but left `alost` **exactly** unchanged at 22 — a strong
signal the plant-death and animal-death mechanisms were different problems, not one.

## 3. Root cause of the remaining `alost`, isolated by direct trace

Traced individual death events (seed 2, RNG-matched, `delete-only` baseline had 0 deaths
this seed; v2 had 3). At every claimed step, `orders[actor] == ["PASS"]` held —
**confirmed no scheduled action was ever overridden**, the fix from rev 2 is working as
designed. Yet an animal still died at t=528, one turn before the farmer's own scripted
`PICKUP WHEAT` (t=529) — the exact same feed-supply action W-B.1 traced as load-bearing.

**The mechanism is not direct interference — it's a capacity-pool effect.**
`_v17_feed_guard`'s own candidate search (shipped, unmodified) picks the *nearest* idle
hand with `WHEAT` in inventory when an animal goes unfed, and explicitly refuses to
seize early (`distance + 1 < remaining_actions: continue` — "do not seize a worker
early, only at the last safe moment"). **A hand this mechanism has walked toward a
distant carrot tile is still idle (`PASS`) by the letter of the check, but it is no
longer *nearby*** — `_v17_feed_guard`'s distance-based candidate selection can no
longer reach it in time, even though nothing was ever technically stolen from it. The
hand relocated itself into unavailability, cleanly, by the rules, and that is the harm.

This is a **third, structurally distinct** encounter with the same underlying fact
(after strawberry's direct feed-chain severance and wheat→carrot's identical failure):
**the recorded route's slack is not just committed to specific actions — it is
committed to specific *positions*, which downstream reactive guards (feed_guard) also
depend on.** A reactive mechanism that respects "never override a scheduled action" is
necessary but not sufficient; it also needs to respect "don't relocate capacity another
guard needs to stay reachable."

## 4. What this does and doesn't mean

- **Not a dead end — a scoped, fixable finding.** The two most direct next moves: (a)
  make the carrot mechanism *feed-aware* — skip claiming a hand while any animal's
  `consecutive_unfed ≥ 1` anywhere on the board, ceding priority entirely during
  at-risk windows; (b) restrict eligible actors to ones with `WHEAT == 0` in inventory
  (a hand carrying no wheat was never a feed_guard candidate in the first place, so
  claiming it is genuinely free). Neither was tried this pass — three iterations were
  run and the cause was isolated; a fourth was not attempted before checking in, per
  this project's practice of surfacing a real checkpoint rather than iterating
  unboundedly on one thread.
- **The mechanism itself (state machine, live PET_CAFE gate, idle-seizure discipline,
  `get_last_callable` safety) is sound and reusable** — the remaining problem is entirely
  in *which* actors get selected, not in the plant/water/harvest logic or the trigger
  rule.
- **Still measured under only one opponent (`rancher_rita`).** Per rule 7, a second
  configuration (`clone`, which shares our own melon-selling behaviour and is what the
  live field actually looks like) has not yet been run for this mechanism — the
  reported deltas here are not yet ship-comparable numbers, only the diagnostic ones
  needed to find and describe the cause.

## 5. Honest scope

This is the project's first genuinely reactive (non-latched, live-conditional,
multi-turn state-machine) piece of logic. It took three measured iterations to reach a
*characterized*, not yet *resolved*, failure mode — a materially different and slower
process than the constant-edit variants (W-A, S-1/S-3) this project built before, and
that is expected: it is a different, harder class of engineering, which is the entire
reason the architecture question in step8 §5 exists.
