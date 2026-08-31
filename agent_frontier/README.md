# `agent_frontier/` — evelyn3976 Frontier V156, adopted whole and unmodified

**Status: APPROVED FOR THE SECOND SLOT (2026-08-31), packaged, not yet submitted.**
`agent_v48` stays in slot 1. Rank is `max(slot1, slot2)`, so this is a bet with the
downside bounded to convergence speed, not rank. Reasoning:
`docs/analyzes/adoption-ceiling-was-wrong-2026-08-31.md` — the family fingerprinted to
this package's opening holds ranks **#4 and #5** on the live board (best 2,862, top-10
cut ~2,820), which supersedes the earlier "capped near 2,372" reading (that reading used
a corpus subset that under-covers the top band).

**This is explicitly a floor, not the destination.** The user's direction after this
submission: keep working the opponent-model line (idea1/idea2/idea4 — day-8
classification, day-12 supply forecast, price-path forecasting) toward an action that
survives contact with the market, rather than treating this package as final. Top-10
remains the goal; adoption buys time and a baseline, not the answer.

Packaged: `submission.tar.gz` (23,109 bytes, `main.py` at the archive root, sha256 of the
contained file `2436d0c27891d0dab8a08f44f4e4b6fafdfedac904f34eeaf540b2dc11797222` — matches
§1). Verified three ways: extracted copy byte-identical to the source, `env.run()` from a
neutral working directory (neither the repo root nor the extraction directory) reaches
`DONE` against both `random` and `starter`, and archive size is 0.022 MiB against the 100
MiB limit.

---

## 1. Provenance

| | |
|---|---|
| Source | Kaggle notebook `evelyn3976/kaggriculture-frontier-v156-coherent-liquidity-v6` |
| Pulled | 2026-08-29 into `docs/web-search/notebooks-2026-08-29/` |
| Extracted | 2026-08-31, verbatim copy of the notebook's script — no edit of any kind |
| Size / hash | **36,355 bytes**, `sha256 2436d0c27891d0dab8a08f44f4e4b6fafdfedac904f34eeaf540b2dc11797222` |
| Self-declared | `__version__ = "Codex-Frontier-V156-Coherent-Liquidity-V6"`, `_PARENT_SOURCE_SHA256 = 78bee1ed…` |

Unlike `agent_v48`, this notebook does **not** assert its own artifact hash, so the hash
above is ours over the extracted file and is recorded for change detection only. Re-verify:

```bash
python -c "import hashlib;print(hashlib.sha256(open('agent_frontier/main.py','rb').read()).hexdigest())"
```

`.gitattributes` marks the file `-text` so line-ending conversion cannot alter it.

## 2. Rules basis

Competition rules **§6b/§6c**, publicly shared Competition Code on Kaggle's own notebooks —
the same basis under which `agent_route/` and `agent_v48/` were adopted. The
reference-agents dataset's base85 `_TRACE` blob remains **excluded** and is absent here:

| token | occurrences |
|---|---|
| `_TRACE` | 0 |
| `reference_agents` | 0 |
| `rancher_rita` / `broker_bea` / `closer_cleo` / `ledger_lena` / `slotter_silas` | 0 |

## 3. Why the WHOLE package, and not the tables

This project already carried `frontier_v156` as a **table swap** — evelyn3976's two route
tables (`_ACTIONS` + `_YARN_SECOND_ACTIONS`) dropped into our own `agent_route` executor.
That is a coherent LOW+HIGH pair from one notebook, so it is not the cell surgery CLAUDE.md
rule 10 forbids, but the tables were derived against *their* executor, which carries layers
ours does not:

`_front_run` · `_repay` · `_town_demand_now` · `_future_quantity` · `_v6_route_selector`
(with a per-seat latch) · `_enforce_three_land_boundary` · its own `_safe_action` fallback.

**Measured difference, 12 seeds × 2 seats = 24 episodes per duel, engine 1.32.7:**

| | table swap in our executor | **whole package** |
|---|---:|---:|
| margin vs `v48` | +10,712 (24-0-0) | **+10,014 (23-1-0)** |
| margin vs `agent_route` | +4,731 (21-3-0) | **+4,444 (22-2-0)** |
| our bank vs `agent_route` | 72,892 | **103,530** |
| opponent bank vs `agent_route` | 66,220 | **98,220** |

**The margins agree closely; the banks do not.** The table-swap build wins by suppressing
the opponent to $66k, the whole package wins by out-earning while leaving the opponent
healthy at $98k. So rule 10's warning is real here for *absolute economics* but did not, in
this instance, change the ordering — which is worth recording, because the eight failures
that produced rule 10 all changed the result outright.

## 4. Gates

| gate | result |
|---|---|
| compiles | **PASS** |
| imports only stdlib (`base64`, `copy`, `json`, `zlib`) | **PASS** — self-contained |
| excluded sources absent | **PASS** (§2) |
| entry point resolves | **PASS** — `agent` (also aliased `_kaggle_entrypoint`) |
| carries its own crash guard | **PASS** — `try/except` → `_safe_action`, so an exception is a PASS, not a forfeit |
| runs clean | **PASS** — `DONE` vs `agent_route` and vs `agent_v48` |
| `actTimeout` headroom | **PASS** — mean **0.15 ms**/turn, p99 **0.31 ms**, max 0.51 ms over 719 calls. At CLAUDE.md's assumed 8× Kaggle derate that is **~2 ms p99** against a 1 s budget. |
| tournament, both seats | **frontier > v48 > agent_route** (§3) |
| live family record | **inconclusive** — see below |

## 5. The live evidence, which does not yet rank it

Fingerprinting locally gives `h100 = 1150e561cee76840`. In the live corpus that family has
**54 submissions, all last seen 27–28 August** — a currently active, freshly adopted build,
taken up by teams at board ranks **22 / 127 / 196 / 277**. Only one member has enough
episodes to read: BackFiring's `55825126`, **71 episodes, median 1,591, last-5 median
1,712, still climbing**. Kaggle ratings need ~100+ games to settle.

By comparison `agent_v48`'s family has **15 submissions with ≥10 rated episodes at median
1,865 / max 2,372**, and `agent_route`'s 16 at 1,790 / 1,910.

**The live record is silent on frontier, not negative.** It cannot separate frontier from
v48 either way, which is precisely why putting it in the second slot is the cheap way to
find out: rank is `max(slot1, slot2)`, so the downside is convergence speed, not rank.

## 6. Local modifications

**None.** The file is byte-identical to the notebook's script.

**What must NOT be done to it** (CLAUDE.md rule 10): do not edit its route tables, do not
mix its routes with ours, do not substitute our `agent_route` guards into it — that last one
is exactly the table-swap build measured in §3, which is a different agent with a different
economy. The package is replaced entire or left alone.
