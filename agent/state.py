"""Raw observation parsing and engine-format state reconstruction.

The only module allowed to touch a raw `obs` dict (CLAUDE.md development
rule 2) -- everything downstream consumes `ParsedState`, never the raw
dict. Also builds an engine-format state that the real `interpreter()` can
be stepped on directly, which is what makes Phase 6's rollout planner cheap
(`docs/architecture/agent-design.md` section 2.3): `env.run()` costs 4.7
ms/step, entirely its own per-step deepcopy and JSON logging, against
0.129 ms/step for `interpreter()` called directly on a copied state.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agent import constants


class AttrDict(dict):
    """A dict that also supports attribute get/set.

    The real `interpreter()` reads/writes its top two structure levels via
    attribute access (`hasattr(obs0, "farms")`, `obs0.farms = farms`,
    `s.action`, `s.status = "DONE"`) -- that is what
    `kaggle_environments.utils.structify` normally provides. Everything
    *inside* farms/market/town/private is plain dict `[]` access throughout
    the engine, so only these two levels need this wrapper.

    Deliberately a minimal, stdlib-only re-implementation rather than a
    `kaggle_environments` import: `agent/planner.py` (Phase 6) needs this at
    submission inference time, where `kaggle_environments` may not be
    importable (`agent-design.md` section 6.1, unverified until the Phase 5
    canary) -- see `docs/project_plan.md`'s Global Constraints.
    """

    def __getattr__(self, key: str) -> Any:
        try:
            return self[key]
        except KeyError as exc:
            raise AttributeError(key) from exc

    def __setattr__(self, key: str, value: Any) -> None:
        self[key] = value


@dataclass
class ParsedState:
    """Clean internal view of one player's observation, built by `parse_observation`.

    `my_farm`/`opponent_farm` are both public (`agent-design.md` section
    2.1 -- the two players farm physically separate boards, but tile layout
    and money are shared/visible fields on `obs["farms"]`). `private` is
    this player's own shed/seeds/inventories only; the opponent's is never
    visible, live or locally.
    """

    player: int
    step: int
    day: int
    hour: int
    my_farm: dict[str, Any]
    opponent_farm: dict[str, Any]
    market: dict[str, Any]
    town: dict[str, Any]
    private: dict[str, Any]


def parse_observation(obs: Any) -> ParsedState:
    """Turn a raw observation (dict or `kaggle_environments` Struct) into a `ParsedState`."""
    player = obs["player"]
    farms = obs["farms"]
    opponent = 1 - player
    return ParsedState(
        player=player,
        step=obs.get("step", 0),
        day=obs["day"],
        hour=obs["hour"],
        my_farm=farms[player],
        opponent_farm=farms[opponent],
        market=obs["market"],
        town=obs["town"],
        private=obs["private"],
    )


def build_engine_state(
    farms: list[dict[str, Any]],
    market: dict[str, Any],
    town: dict[str, Any],
    privates: list[dict[str, Any]],
    actions: list[dict[str, Any]],
    step: int,
) -> list[AttrDict]:
    """Build the per-agent state list the real `interpreter()` can be stepped on directly.

    `interpreter()` mutates `farms`/`privates`/`market`/`town` in place --
    callers must deep-copy whatever must survive the call themselves before
    passing it in (`copy.deepcopy` on both full farms measured at 0.39 ms,
    per `agent-design.md` section 2.2). This function only shapes
    already-owned data into the attribute-accessible structure the engine
    expects; it does not copy anything.

    `day`/`hour` are included for completeness but are not required input:
    `interpreter()` derives its own working day from `step` and *writes*
    `day`/`hour` onto the output observation itself.
    """
    state = []
    for i in range(len(privates)):
        observation = AttrDict(
            player=i,
            step=step,
            day=step // constants.TURNS_PER_DAY,
            hour=step % constants.TURNS_PER_DAY,
            farms=farms,
            market=market,
            town=town,
            private=privates[i],
        )
        state.append(AttrDict(observation=observation, action=actions[i], status="ACTIVE", reward=0.0))
    return state
