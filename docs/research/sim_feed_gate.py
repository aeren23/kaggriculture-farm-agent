"""Known Risk R1: redesign `routing.feedable_herd_growth` from a stock test to a flow test.

**Research tooling, not production code.** Nothing in `agent/` imports it; pytest does not
collect it (`sim_*.py` does not match `test_*.py`). `agent/routing.py` and
`agent/portfolio.py` are **not modified** -- every candidate is installed by monkeypatching
`routing.feedable_herd_growth` (and, for the supply-side arms, `routing._market_orders`) for
the duration of one episode. This is a planning pass.

Why this exists. Two independent findings converged on the same function:

  * `simulation-results-cow-portfolio.md` -- herd size is ~5-6 regardless of the cow target
    (12 and 20 were indistinguishable across 32 cells).
  * `simulation-results-sheep-portfolio.md` -- asks of 2/4/6/8 sheep are *byte-identical*:
    one sheep, day 27, every time, because the gate's headroom (`shed_wheat // 3 - herd`)
    is already negative from day 15 onward.

The diagnosed cause is that the gate reads a **stock** (what happens to be in the shed at
this instant) rather than a **flow** (whether daily wheat production can sustain the herd).
A transient dip in shed stock therefore blocks growth permanently.

**What this harness must be able to conclude, in either direction.** A flow test is only an
improvement if the flow it measures is *higher* than the stock test's implied ceiling. If
sustained wheat production is itself only ~5 units/day, then a correctly-written flow gate
approves the same ~5 animals the stock gate does, and the gate was never the binding
constraint -- wheat throughput was. That is a real possible outcome and the candidate set is
built to distinguish it: arms A1-A3 vary the stock parameter, A4-A6 replace it with three
different flow estimates, and A7-A8 relax the wheat *supply* itself by buying feed on the
market. If only A7/A8 move the herd, the finding is that R1's diagnosis names the right
function for the wrong reason.

**The mirror arm is decisive**, as in every prior portfolio pass here: a `pass` opponent
contests neither the wheat market nor milk, so a larger herd looks free against it.

    uv run python docs/research/sim_feed_gate.py --validate   # controls only
    uv run python docs/research/sim_feed_gate.py --trace      # per-day gate diagnostics
    uv run python docs/research/sim_feed_gate.py              # full experiment
"""

from __future__ import annotations

import os
import statistics
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make  # noqa: E402

from agent import actions, constants, market, portfolio, routing, state, telemetry  # noqa: E402
from agent.routing import RouterState  # noqa: E402
from agent.telemetry import EpisodeMetrics  # noqa: E402

SEEDS = (1, 2, 3, 4, 5, 6, 7, 8)
SEASON_DAYS = 30
TPD = constants.TURNS_PER_DAY
# CLAUDE.md rule 7 / agent-design.md section 6.8: the LIVE value, not the package default of 12.
LIVE_TOWN_CENTER_SELL_INTERVAL = 24
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

SHIPPED_BUFFER = 3          # routing._FEED_DAYS_BUFFER as shipped
SHIPPED_COW_TARGET = constants.COW_TARGET   # 16
STEADY_STATE_DAY = constants.STEADY_STATE_DAY


# --------------------------------------------------------------------------
# Per-episode ledger -- the flow candidates' only extra state.
#
# A trailing-production gate needs history, which `routing.py` deliberately does
# not keep (Layer B is stateless per turn; only `RouterState` is threaded). This
# object stands in for the field a production implementation would add to
# `RouterState`: wheat units actually harvested, bucketed by day. It is recorded
# the same way production would record it -- at the moment a WHEAT `HARVEST` is
# issued, from the tile's own `yield_units` -- not reconstructed from shed deltas,
# which same-turn HARVEST -> PLACE -> SELL makes unreliable (finding R3).
# --------------------------------------------------------------------------

class Ledger:
    """Per-player wheat-production history, plus the current day."""

    def __init__(self) -> None:
        self.produced: dict[int, int] = {}
        self.day = 0
        self.wheat_bought = 0
        self.gate_trace: list[tuple] = []

    def record(self, day: int, units: int) -> None:
        self.produced[day] = self.produced.get(day, 0) + units

    def trailing_rate(self, window: int) -> float | None:
        """Mean wheat harvested per day over the last `window` *completed* days.

        `None` while there is no completed history at all -- callers fall back to
        the stock test rather than inventing a rate from nothing.
        """
        days = [d for d in range(max(0, self.day - window), self.day) if d in self.produced]
        if not days:
            return None
        return sum(self.produced[d] for d in days) / float(self.day - max(0, self.day - window))


class Context:
    """Which player's ledger the patched module-level functions should read.

    `feedable_herd_growth` is patched globally, but a mirror episode routes two
    players through it. The driver sets `active` immediately before each
    `route_turn` call, so the patched gate always reads the acting player's history.
    """

    def __init__(self) -> None:
        self.ledgers = {0: Ledger(), 1: Ledger()}
        self.gates: dict[int, object] = {}
        self.topups: dict[int, object] = {0: None, 1: None}
        self.active = 0

    @property
    def ledger(self) -> Ledger:
        return self.ledgers[self.active]

    @property
    def topup(self):
        return self.topups[self.active]


def _dispatching_gate(farm, shed, wanted):
    """Installed once in place of `routing.feedable_herd_growth`; routes to the
    acting player's candidate gate.

    Per-player dispatch rather than one global gate is what makes the asymmetric
    arm honest: the ladder opponent must run the *shipped* gate while we run the
    candidate, and a single module-level patch would silently hand it ours.
    """
    return CTX.gates[CTX.active](farm, shed, wanted)


CTX = Context()


# --------------------------------------------------------------------------
# Shared helpers, matching `routing.py`'s own definitions
# --------------------------------------------------------------------------

def _herd_size(farm: dict) -> int:
    return sum(1 for row in farm["tiles"] for tile in row if routing._is_animal(tile))


def _wheat_tiles(farm: dict) -> list[dict]:
    return [
        tile for row in farm["tiles"] for tile in row
        if routing._is_plant(tile) and tile.get("crop") == "WHEAT"
    ]


def _projected_wheat_yield(tile: dict, day: int) -> int:
    """Units this standing WHEAT tile will hold once its bonus window closes.

    Engine mechanics (`kaggriculture.py` `_apply_unit_action`'s WATER branch):
    a one-time crop gains `+1` yield unit (`+2` if fertilized) for each watering
    at an age inside `[(max_yield_day + 1) // 2, max_yield_day]`, capped at
    `max_yield`. WHEAT's window is ages 2-4, and `_new_plant` seeds `yield_units`
    at 1, so a fully-watered tile finishes at **4**, not at `max_yield`'s 6.

    Counting `max_yield` is exactly the mistake `feedable_herd_growth`'s docstring
    records as already made and reverted -- it valued a tile planted seconds ago
    at 6 units. This projection is deliberately the *unfertilized* one and assumes
    only that the crew keeps watering, which is priority tier 2.
    """
    age = day - tile.get("planted_day", day)
    max_yield_day = constants.CROPS["WHEAT"]["max_yield_day"]
    remaining_waterings = max(0, max_yield_day - max(age, 1))
    return min(
        int(constants.CROPS["WHEAT"]["max_yield"]),
        tile.get("yield_units", 0) + remaining_waterings,
    )


# --------------------------------------------------------------------------
# Candidate gates. Each has the shipped signature `(farm, shed, wanted) -> int`.
# --------------------------------------------------------------------------

def gate_stock(buffer_days: int):
    """A0/A1/A2/A3 -- the shipped design, with `_FEED_DAYS_BUFFER` as the only knob.

    `buffer_days=3` reproduces shipped behaviour exactly and is the control arm.
    """
    def gate(farm, shed, wanted):
        herd = _herd_size(farm)
        return max(0, min(wanted, shed.get("WHEAT", 0) // buffer_days - herd))
    return gate


def gate_trailing(window: int = 3, margin: float = 1.0, floor_days: int = 1):
    """A4 -- sustainable capacity from a trailing mean of daily wheat harvest.

    Every animal eats exactly 1 wheat/day, so a mean daily harvest of `r` units
    sustains `r` animals indefinitely. `margin` scales that (1.0 = break even).
    `floor_days` is a minimal stock guard so the gate cannot approve a purchase
    while the shed is empty *today*, however healthy the trailing rate looks.
    """
    def gate(farm, shed, wanted):
        herd = _herd_size(farm)
        stock = shed.get("WHEAT", 0)
        if stock < herd * floor_days:
            return 0
        rate = CTX.ledger.trailing_rate(window)
        if rate is None:
            return max(0, min(wanted, stock // SHIPPED_BUFFER - herd))
        return max(0, min(wanted, int(rate * margin) - herd))
    return gate


def gate_projected(buffer_days: int = SHIPPED_BUFFER):
    """A5 -- section 6.5's *original* rule restored: `shed + standing_yield`.

    `feedable_herd_growth`'s docstring records dropping the `standing_wheat_yield`
    term because standing yield is not feed until a HARVEST and a DROP have
    carried it in. That is true, and it is why this arm is a **projection with a
    realistic ceiling** (`_projected_wheat_yield`, which never returns `max_yield`
    for a young tile) rather than the optimistic version that was reverted.
    """
    def gate(farm, shed, wanted):
        herd = _herd_size(farm)
        day = CTX.ledger.day
        projected = sum(_projected_wheat_yield(tile, day) for tile in _wheat_tiles(farm))
        capacity = shed.get("WHEAT", 0) + projected
        return max(0, min(wanted, capacity // buffer_days - herd))
    return gate


def gate_hybrid(window: int = 5, floor_days: int = 2, margin: float = 1.0):
    """A6 -- stock floor (the original safety intent) x flow ceiling (the fix).

    The floor answers "can we feed the herd we already have, today?" and the
    ceiling answers "can production sustain a bigger one?". Neither question is
    the other, and the shipped gate uses one number to answer both.
    """
    def gate(farm, shed, wanted):
        herd = _herd_size(farm)
        stock = shed.get("WHEAT", 0)
        if stock < herd * floor_days:
            return 0
        rate = CTX.ledger.trailing_rate(window)
        if rate is None:
            return max(0, min(wanted, stock // SHIPPED_BUFFER - herd))
        sustainable = int(rate * margin)
        # Standing yield is not feed yet, but it is the flow the trailing window
        # is about to see; a tile-poor farm should not be approved on the strength
        # of a harvest spike that has already been eaten.
        day = CTX.ledger.day
        standing_rate = len(_wheat_tiles(farm)) * WHEAT_UNITS_PER_TILE_DAY
        return max(0, min(wanted, int(min(sustainable, standing_rate)) - herd))
    return gate


# A fully-watered WHEAT tile delivers 4 units (1 at planting + 3 bonus waterings,
# `_projected_wheat_yield`) over a ~5-day plant-to-replant cycle. 0.8, not
# agent-design.md section 1.6's 1.2 -- that figure assumed `max_yield`'s 6, which
# needs fertilizer the router never applies.
WHEAT_UNITS_PER_TILE_DAY = 0.8


# --------------------------------------------------------------------------
# Supply-side arms (A7/A8): stop rationing the herd against wheat production and
# buy the shortfall instead. Not a gate redesign -- included because if the flow
# gates measure the same ~5 animals the stock gate does, the gate is a faithful
# proxy for a wheat-supply constraint and only supply can move the herd.
# --------------------------------------------------------------------------

class TopUp:
    """Sizing policy for the `BUY_PRODUCT WHEAT` feed top-up.

    `lookahead` is how many animals beyond the current herd the top-up banks feed
    for. 1 keeps the shipped gate's one-at-a-time ratchet moving; larger values
    let the gate approve several purchases per turn.

    `last_day` stops buying feed near the end of the season. A cow's
    `first_yield_day` is 8, so feed bought for a *new* animal past ~day 21 cannot
    pay back -- but feed for the herd already standing is worth buying to the end,
    and this single knob cannot distinguish the two, which is why both settings
    are measured rather than argued.
    """

    def __init__(self, lookahead: int = 1, last_day: int = 28,
                 money_fraction: float = 0.25, margin: int = 2):
        self.lookahead = lookahead
        self.last_day = last_day
        self.money_fraction = money_fraction
        # Headroom above the gate threshold, so one turn's PICKUPs cannot drop the
        # shed back under it before the next order (`_sell_orders`' same reasoning).
        self.margin = margin


_ORIGINAL_MARKET_ORDERS = routing._market_orders


def _wheat_topup_order(metrics, farm, private, market_state, intent, day):
    """One `BUY_PRODUCT WHEAT` order sized to clear the feed gate for more animals."""
    policy: TopUp = CTX.topup
    if day > policy.last_day:
        return None
    total_target = intent.geese_target + intent.sheep_target + intent.cow_target
    if total_target <= 0:
        return None
    shed = private["shed"]
    herd = _herd_size(farm)
    want = SHIPPED_BUFFER * min(herd + policy.lookahead, total_target) + policy.margin
    need = want - shed.get("WHEAT", 0)
    if need <= 0:
        return None
    unit_price = market.price("WHEAT", market_state["inventory"]["WHEAT"] - 1)
    room = constants.SHED_CAPACITY - sum(shed.values())
    budget_units = int(farm["money"] * policy.money_fraction) // max(1, unit_price)
    quantity = min(need, room, budget_units)
    if quantity <= 0:
        return None
    guarded = actions.guarded_buy_shed_item(
        metrics, "BUY_PRODUCT", "WHEAT", quantity, shed, constants.SHED_CAPACITY,
        farm["money"], unit_price,
    )
    return None if guarded == ["PASS"] else guarded


def _market_orders_with_topup(metrics, farm, private, market_state, intent, day, hour):
    """`routing._market_orders` plus a feed top-up, inserted ahead of the sells.

    Calls the shipped function rather than reimplementing it -- CLAUDE.md rule 7's
    lesson from `sim_harness.py`'s prototype router silently diverging from
    `routing.py`. Placement mirrors where a production change would go: feed
    security ranks above liquidating stock, so the order goes before the first
    `SELL`, and the whole list is re-truncated to `maxMarketOrdersPerTurn`.
    """
    orders = _ORIGINAL_MARKET_ORDERS(metrics, farm, private, market_state, intent, day, hour)
    if hour != 1 or CTX.topup is None:
        return orders
    topup = _wheat_topup_order(metrics, farm, private, market_state, intent, day)
    if topup is None:
        return orders
    first_sell = next((i for i, o in enumerate(orders) if o and o[0] == "SELL"), len(orders))
    CTX.ledger.wheat_bought += int(topup[2])
    merged = orders[:first_sell] + [topup] + orders[first_sell:]
    return actions.truncate_market_orders(metrics, merged, constants.MAX_MARKET_ORDERS_PER_TURN)


# --------------------------------------------------------------------------
# Candidates
# --------------------------------------------------------------------------

class Candidate:
    def __init__(self, label: str, gate, topup: TopUp | None = None,
                 cows: int = SHIPPED_COW_TARGET):
        self.label = label
        self.gate = gate
        self.topup = topup
        self.cows = cows

    def decide(self, parsed):
        base = portfolio.decide(parsed)
        if self.cows == SHIPPED_COW_TARGET:
            return base
        return replace(base, cow_target=0 if parsed.day < 4 else self.cows)


CANDIDATES = [
    Candidate("A0 SHIPPED      stock, buffer 3        ", gate_stock(3)),
    Candidate("A1 stock,       buffer 2 (looser)      ", gate_stock(2)),
    Candidate("A2 stock,       buffer 1 (much looser) ", gate_stock(1)),
    Candidate("A3 stock,       buffer 4 (tighter)     ", gate_stock(4)),
    Candidate("A4 FLOW trailing mean, k=3, floor 1d   ", gate_trailing(3, 1.0, 1)),
    Candidate("A5 FLOW projected standing wheat       ", gate_projected(SHIPPED_BUFFER)),
    Candidate("A6 HYBRID stock floor 2d x flow ceiling", gate_hybrid(5, 2, 1.0)),
    Candidate("A7 SUPPLY shipped gate + wheat top-up  ", gate_stock(3), topup=TopUp()),
    Candidate("A8 SUPPLY hybrid gate + wheat top-up   ", gate_hybrid(5, 2, 1.0), topup=TopUp()),
]


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------

def _issued_wheat_harvest(farm: dict, action: dict) -> int:
    """Wheat units this turn's payload is about to harvest.

    Read off the unit actions before `env.step`, which is exactly the information
    a production `RouterState` ledger would have at the moment `_guarded_op`
    issues the HARVEST.
    """
    positions = [list(farm["farmer"])] + [list(p) for p in farm["hands"]]
    units = 0
    for index, act in enumerate([action["farmer"]] + list(action["hands"])):
        if not act or act[0] != "HARVEST" or index >= len(positions):
            continue
        x, y = positions[index]
        tile = farm["tiles"][y][x]
        if routing._is_plant(tile) and tile.get("crop") == "WHEAT":
            units += tile.get("yield_units", 0)
    return units


def run(seed: int, ours: Candidate, opponent: Candidate | None, trace: bool = False) -> dict:
    """One 30-day season at the LIVE configuration. `opponent=None` means `pass`."""
    env = make("kaggriculture", configuration={
        "episodeSteps": SEASON_DAYS * TPD,
        "seed": seed,
        "townCenterSellInterval": LIVE_TOWN_CENTER_SELL_INTERVAL,
    }, debug=False)
    env.reset(2)

    CTX.ledgers = {0: Ledger(), 1: Ledger()}
    router_states = {0: RouterState(), 1: RouterState()}
    metrics = {
        0: EpisodeMetrics(strategy_tag="feed-gate", opponent="x", player_index=0),
        1: EpisodeMetrics(strategy_tag="feed-gate", opponent="x", player_index=1),
    }
    players = {0: ours, 1: opponent}

    CTX.gates = {0: ours.gate, 1: (opponent.gate if opponent else ours.gate)}
    CTX.topups = {0: ours.topup, 1: (opponent.topup if opponent else None)}
    routing.feedable_herd_growth = _dispatching_gate
    routing._market_orders = _market_orders_with_topup

    shed_wheat_by_day: dict[int, int] = {}
    herd_by_day: dict[int, int] = {}
    try:
        while not env.done:
            payloads = {}
            for index in (0, 1):
                candidate = players[index]
                if candidate is None:
                    payloads[index] = PASS_ACTION
                    continue
                # Both players run the same candidate in the mirror arm, so the gate
                # and the market-order wrapper are already installed; only the ledger
                # selection has to switch.
                CTX.active = index
                parsed = state.parse_observation(env.state[index].observation)
                CTX.ledger.day = parsed.day
                action, router_states[index] = routing.route_turn(
                    parsed, candidate.decide(parsed), metrics[index], router_states[index]
                )
                CTX.ledger.record(parsed.day, _issued_wheat_harvest(parsed.my_farm, action))
                payloads[index] = action
                if index == 0 and parsed.hour == 1:
                    shed_wheat_by_day[parsed.day] = parsed.private["shed"].get("WHEAT", 0)
                    herd_by_day[parsed.day] = _herd_size(parsed.my_farm)
                    if trace:
                        CTX.ledger.gate_trace.append((
                            parsed.day, shed_wheat_by_day[parsed.day], herd_by_day[parsed.day],
                            len(_wheat_tiles(parsed.my_farm)),
                            CTX.ledger.trailing_rate(3), CTX.ledger.wheat_bought,
                        ))
            env.step([payloads[0], payloads[1]])
    finally:
        routing.feedable_herd_growth = _ORIGINAL_GATE
        routing._market_orders = _ORIGINAL_MARKET_ORDERS

    collected = telemetry.collect_episode_metrics(env, 0, "feed-gate", "x")
    last = env.steps[-1][0].observation
    farm = last.farms[0]
    herd = {
        animal: sum(1 for row in farm["tiles"] for tile in row
                    if isinstance(tile, dict) and tile.get("animal") == animal)
        for animal in ("GOOSE", "COW", "SHEEP")
    }
    steady = [d for d in shed_wheat_by_day if d >= STEADY_STATE_DAY]
    return dict(
        money=env.state[0].reward,
        herd=herd,
        peak_herd=max(herd_by_day.values()) if herd_by_day else 0,
        animals_lost=collected.animals_lost_unfed,
        plants_lost=collected.plants_lost_unwatered,
        postcond=collected.postcondition_failures,
        discards=collected.shed_discard_events,
        wheat_bought=CTX.ledgers[0].wheat_bought,
        wheat_produced=sum(CTX.ledgers[0].produced.values()),
        shed_wheat_mean=statistics.mean([shed_wheat_by_day[d] for d in steady]) if steady else 0.0,
        shed_wheat_min=min([shed_wheat_by_day[d] for d in steady]) if steady else 0,
        shed_zero_days=sum(1 for d in steady if shed_wheat_by_day[d] == 0),
        trace=CTX.ledgers[0].gate_trace,
    )


_ORIGINAL_GATE = routing.feedable_herd_growth


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

def summarise(label: str, rows: list[dict], baseline: list[float] | None) -> list[float]:
    monies = [r["money"] for r in rows]
    mean = statistics.mean(monies)
    line = (
        f"  {label}  ${mean:>9,.0f}  sd ${statistics.pstdev(monies):>7,.0f}  "
        f"peak herd {statistics.mean([r['peak_herd'] for r in rows]):>4.1f}  "
        f"end {statistics.mean([r['herd']['COW'] for r in rows]):>4.1f}c"
        f"{statistics.mean([r['herd']['SHEEP'] for r in rows]):>4.1f}s  "
        f"lost {statistics.mean([r['animals_lost'] for r in rows]):>4.1f}a  "
        f"wheat {statistics.mean([r['wheat_produced'] for r in rows]):>5.0f}g"
        f"{statistics.mean([r['wheat_bought'] for r in rows]):>5.0f}b  "
        f"shed {statistics.mean([r['shed_wheat_mean'] for r in rows]):>5.1f}"
        f"(0 on {statistics.mean([r['shed_zero_days'] for r in rows]):>3.1f}d)"
    )
    if baseline is not None:
        better = sum(1 for m, b in zip(monies, baseline) if m > b)
        line += f"  |  {mean - statistics.mean(baseline):>+9,.0f}  {better}/{len(monies)}"
    dirty = sum(1 for r in rows if r["postcond"] or r["discards"])
    if dirty:
        line += f"  ** HEALTH GATE DIRTY on {dirty} seeds **"
    print(line)
    return monies


def validate_baseline() -> None:
    """Control A -- the A0 arm must reproduce the recorded shipped figures.

    `simulation-results-cow-portfolio.md` and `-sheep-portfolio.md` both measured the
    shipped portfolio at **$60,247 vs `pass`** and **$48,172 mirror** on these 8 seeds
    at this interval. A0 installs a gate that is *written out longhand* rather than
    imported, so this also proves the transcription is faithful; if it is not, nothing
    below it is comparable to the prior passes.
    """
    print("VALIDITY CONTROL A -- A0 (transcribed shipped gate) vs the recorded figures")
    base = CANDIDATES[0]
    for arm, opponent, expected in (("vs pass", None, 60_247), ("mirror ", base, 48_172)):
        rows = [run(seed, base, opponent) for seed in SEEDS]
        got = statistics.mean([r["money"] for r in rows])
        delta = 100 * (got - expected) / expected
        print(f"  {arm}  expected ${expected:>8,}  measured ${got:>9,.0f}  "
              f"({delta:+.1f}%)  {'OK' if abs(delta) < 2.0 else 'MISMATCH'}")
    print()


def validate_gate_is_live() -> None:
    """Control B -- prove the monkeypatch actually reaches `_animal_orders`.

    A patch that silently fails to install would make every candidate byte-identical
    to A0 and would be reported as a clean null. Rather than trust that, install a
    gate that approves nothing and confirm the herd goes to zero, then one that
    approves everything the shed can afford and confirm it does not.
    """
    print("VALIDITY CONTROL B -- the patched gate is genuinely in the call path")
    for label, gate, expect in (
        ("gate returns 0 always ", lambda farm, shed, wanted: 0, "herd must be 0"),
        ("gate = shipped        ", gate_stock(3), "herd must be > 0"),
    ):
        row = run(1, Candidate(label, gate), None)
        total = sum(row["herd"].values())
        ok = (total == 0) if "must be 0" in expect else (total > 0)
        print(f"  {label}  seed 1 end herd {total}  ({expect})  {'OK' if ok else 'MISMATCH'}"
              f"   money ${row['money']:>9,.0f}")
    print()


def validate_wheat_economics() -> None:
    """Control C -- the marginal price of bought feed, from the engine's own curve.

    agent-design.md section 1.5 rejects buying wheat, but it compares buying *all*
    500 units of a season's feed against growing all of it. The supply arms here buy
    a *marginal* top-up, so the relevant number is the marginal price against one
    animal's marginal product -- a different question, and exactly the kind of
    all-or-nothing-read-as-marginal substitution this project has now made three
    times with standing oversupply vs flow.
    """
    print("VALIDITY CONTROL C -- marginal cost of bought feed vs marginal animal product")
    i0 = constants.MARKET_I0
    prices = {drawn: market.price("WHEAT", i0 - drawn) for drawn in (0, 100, 300, 600)}
    print("  wheat marginal price after N units drawn from market inventory: "
          + ", ".join(f"{n}->${p}" for n, p in prices.items()))
    cow_feed_days = 20
    feed_cost = cow_feed_days * prices[300]
    print(f"  feeding one cow for {cow_feed_days} days at the ${prices[300]} price = ${feed_cost:,}")
    print(f"  one cow-season yields ~36 MILK; at MILK's ${constants.MARKET_PARAMS['MILK']['base']} "
          f"base that is ~${36 * constants.MARKET_PARAMS['MILK']['base']:,} gross")
    print()


def trace_gate() -> None:
    """Per-day gate diagnostics on seed 1 for the shipped gate and two candidates."""
    for candidate in (CANDIDATES[0], CANDIDATES[6], CANDIDATES[8]):
        row = run(1, candidate, None, trace=True)
        print(f"\n{candidate.label}  seed 1 vs pass  ${row['money']:,.0f}  "
              f"lost {row['animals_lost']}a  produced {row['wheat_produced']} bought {row['wheat_bought']}")
        print(f"  {'day':>4}{'shed':>6}{'herd':>6}{'wtiles':>8}{'rate3':>8}{'bought':>8}")
        for day, shed, herd, tiles, rate, bought in row["trace"]:
            if day < 3:
                continue
            print(f"  {day:>4}{shed:>6}{herd:>6}{tiles:>8}"
                  f"{'  n/a' if rate is None else f'{rate:>8.1f}'}{bought:>8}")


def target_sweep() -> None:
    """The core symptom: does raising the cow target change the realized herd yet?

    This is the defect the whole pass exists to fix, and it is a *herd* question
    before it is a money question -- a candidate that still returns the same herd at
    8, 16 and 24 cows has not fixed anything, whatever its money column says.
    """
    print("=" * 132)
    print("TARGET SENSITIVITY -- does raising `cow_target` move the realized herd?")
    print("=" * 132)
    for base in (CANDIDATES[0], CANDIDATES[6], CANDIDATES[7], CANDIDATES[8]):
        for arm, opponent_of in (("vs pass", lambda c: None), ("mirror ", lambda c: c)):
            print(f"  {base.label.strip()}  [{arm}]")
            for cows in (8, 16, 24):
                candidate = Candidate(base.label, base.gate, base.topup, cows)
                rows = [run(seed, candidate, opponent_of(candidate)) for seed in SEEDS]
                print(f"    ask {cows:>3} cows -> "
                      f"peak herd {statistics.mean([r['peak_herd'] for r in rows]):>4.1f}  "
                      f"end {statistics.mean([r['herd']['COW'] for r in rows]):>4.1f}c  "
                      f"money ${statistics.mean([r['money'] for r in rows]):>9,.0f}  "
                      f"lost {statistics.mean([r['animals_lost'] for r in rows]):>4.1f}a")
    print()


def health_detail() -> None:
    """Which counter is dirty, on which seeds -- a flag alone is not a diagnosis.

    Three candidates tripped the health gate on exactly 3 seeds of the `pass` arm and
    on none of the mirror arm, which is too regular to accept as noise: it is either a
    real behavioural difference or a shared artifact. `postcondition_failures` (an
    action our own guards approved and the engine still refused) and
    `shed_discard_events` (goods destroyed by the end-of-day drop) fail for completely
    different reasons and must not be reported as one number.
    """
    print("=" * 132)
    print("HEALTH-GATE BREAKDOWN -- postcondition failures vs shed discards, per seed")
    print("=" * 132)
    for candidate in CANDIDATES:
        for arm, mirror in (("pass  ", False), ("mirror", True)):
            rows = [run(seed, candidate, candidate if mirror else None) for seed in SEEDS]
            postcond = [r["postcond"] for r in rows]
            discards = [r["discards"] for r in rows]
            if not any(postcond) and not any(discards):
                continue
            print(f"  {candidate.label} [{arm}]  postcond {postcond}  discards {discards}")
    print("  (candidates with a clean gate in both arms are omitted)")
    print()


TOPUP_VARIANTS = [
    ("lookahead 1, to day 28 (A7 as measured)", TopUp(lookahead=1, last_day=28)),
    ("lookahead 2, to day 28                 ", TopUp(lookahead=2, last_day=28)),
    ("lookahead 4, to day 28                 ", TopUp(lookahead=4, last_day=28)),
    ("lookahead 1, to day 21                 ", TopUp(lookahead=1, last_day=21)),
    ("lookahead 4, to day 21                 ", TopUp(lookahead=4, last_day=21)),
]


def topup_sweep() -> None:
    """How far does the supply unlock go before it stops paying?

    A7 is one point in a policy space, and a single point is a hypothesis
    (CLAUDE.md rule 7). `lookahead` controls how aggressively feed is pre-bought
    and therefore how fast the shipped gate's ratchet can turn; `last_day` tests
    whether late-season feed buying is paying for animals that cannot pay back.
    """
    print("=" * 132)
    print("TOP-UP SIZING -- shipped stock gate + wheat purchase, sizing varied")
    print("=" * 132)
    for arm, mirror in (("ARM 1 -- vs `pass`", False), ("ARM 2 -- MIRROR (DECISIVE)", True)):
        print(f"  {arm}")
        baseline = None
        shipped = CANDIDATES[0]
        rows = [run(seed, shipped, shipped if mirror else None) for seed in SEEDS]
        baseline = summarise("    A0 SHIPPED (no top-up)                ", rows, None)
        for label, policy in TOPUP_VARIANTS:
            candidate = Candidate(f"    {label}", gate_stock(3), topup=policy)
            rows = [run(seed, candidate, candidate if mirror else None) for seed in SEEDS]
            summarise(candidate.label, rows, baseline)
        print()


# Asymmetric arm, same one the cow and sheep passes used: a ladder-realistic cow
# competitor (juewang1p, episode 92013878, $58,129 -- 11 cows + 7 sheep). It contests
# milk, wool and -- new here -- the wheat market the top-up buys from.
def ladder_arm() -> None:
    print("=" * 132)
    print("ARM 3 -- vs a ladder cow/wool competitor (asymmetric)")
    print("=" * 132)

    def ladder_decide(parsed):
        return replace(portfolio.decide(parsed),
                       cow_target=0 if parsed.day < 4 else 11,
                       sheep_target=0 if parsed.day < 4 else 7)

    opponent = Candidate("ladder archetype", gate_stock(3))
    opponent.decide = ladder_decide  # type: ignore[method-assign]
    baseline = None
    for candidate in (CANDIDATES[0], CANDIDATES[6], CANDIDATES[7], CANDIDATES[8]):
        rows = [run(seed, candidate, opponent) for seed in SEEDS]
        monies = summarise(candidate.label, rows, baseline)
        if baseline is None:
            baseline = monies
    print()


# The configuration this pass recommends: the shipped stock gate kept exactly as it is,
# with the wheat *supply* relaxed by a market top-up. `lookahead=4` lets the shipped
# gate's ratchet approve up to 4 animals a day instead of 1; `last_day=21` is both the
# measured optimum and the mechanism's own boundary (a cow's `first_yield_day` is 8, so
# an animal bought after day 21 cannot produce before the season ends).
RECOMMENDED = Candidate(
    "RECOMMENDED shipped gate + top-up L4/d21", gate_stock(SHIPPED_BUFFER),
    topup=TopUp(lookahead=4, last_day=21),
)


def recommendation_run() -> None:
    """The recommended candidate against all three opponents, with the health gate."""
    print("=" * 132)
    print("RECOMMENDATION -- shipped gate unchanged + wheat top-up (lookahead 4, to day 21)")
    print("=" * 132)

    def ladder_decide(parsed):
        return replace(portfolio.decide(parsed),
                       cow_target=0 if parsed.day < 4 else 11,
                       sheep_target=0 if parsed.day < 4 else 7)

    ladder = Candidate("ladder archetype", gate_stock(SHIPPED_BUFFER))
    ladder.decide = ladder_decide  # type: ignore[method-assign]

    for arm, opponent_for in (
        ("ARM 1 -- vs `pass`", lambda c: None),
        ("ARM 2 -- MIRROR (DECISIVE)", lambda c: c),
        ("ARM 3 -- vs ladder cow/wool archetype", lambda c: ladder),
    ):
        print(f"  {arm}")
        rows = [run(seed, CANDIDATES[0], opponent_for(CANDIDATES[0])) for seed in SEEDS]
        baseline = summarise("    A0 SHIPPED                           ", rows, None)
        rows = [run(seed, RECOMMENDED, opponent_for(RECOMMENDED)) for seed in SEEDS]
        summarise("    RECOMMENDED (top-up L4/d21)          ", rows, baseline)
        print(f"    health: postcond {[r['postcond'] for r in rows]}  "
              f"discards {[r['discards'] for r in rows]}  "
              f"plants lost {[r['plants_lost'] for r in rows]}")
        for cows in (8, 16, 24):
            variant = Candidate(RECOMMENDED.label, RECOMMENDED.gate, RECOMMENDED.topup, cows)
            rows = [run(seed, variant, opponent_for(variant)) for seed in SEEDS]
            print(f"      ask {cows:>3} cows -> peak herd "
                  f"{statistics.mean([r['peak_herd'] for r in rows]):>4.1f}  "
                  f"money ${statistics.mean([r['money'] for r in rows]):>9,.0f}  "
                  f"lost {statistics.mean([r['animals_lost'] for r in rows]):>4.2f}a")
        print()


def main() -> None:
    print("=" * 132)
    print("Known Risk R1 -- feed-security gate: stock test vs flow test")
    print("CLAUDE.md rule 7 -- configuration: shipped agent/portfolio.py as Layer A (cow_target")
    print("16 from day 4, 2 sheep from day 15, geese 0) driving shipped agent/routing.py, with")
    print("ONLY `feedable_herd_growth` (and, in A7/A8, `_market_orders`) replaced per candidate;")
    print(f"seeds {SEEDS}; townCenterSellInterval {LIVE_TOWN_CENTER_SELL_INTERVAL} (LIVE).")
    print("=" * 132)
    print()

    validate_wheat_economics()
    validate_gate_is_live()
    validate_baseline()
    if "--validate" in sys.argv:
        return
    if "--trace" in sys.argv:
        trace_gate()
        return
    if "--recommend" in sys.argv:
        recommendation_run()
        return
    if "--phase2" in sys.argv:
        health_detail()
        target_sweep()
        topup_sweep()
        ladder_arm()
        return

    for arm_name, mirror in (("ARM 1 -- vs `pass` (NOT decisive)", False),
                             ("ARM 2 -- MIRROR self-play (DECISIVE)", True)):
        print("=" * 132)
        print(arm_name)
        print("=" * 132)
        baseline = None
        for candidate in CANDIDATES:
            rows = [run(seed, candidate, candidate if mirror else None) for seed in SEEDS]
            monies = summarise(candidate.label, rows, baseline)
            if baseline is None:
                baseline = monies
        print()

    target_sweep()


if __name__ == "__main__":
    main()
