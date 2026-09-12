#!/usr/bin/env python3
"""Drive the engine directly for tape-vs-tape episodes, and prove it matches env.run.

Route search needs thousands of episodes, and `env.run` costs about 10 seconds each: it
validates every action against the state schema, deep-copies the schema properties once per
step, and accumulates all 720 states for the replay log. None of that is needed to score a
route.

A recorded tape is **open-loop** -- a fixed list of 719 actions -- so scoring one needs no
observation and no agent at all. This sets `state[i].action` and calls `interpreter()` directly,
which is the fast path CLAUDE.md's benchmark section describes (0.129 ms/step full board against
4.7 ms/step through `env.run`).

**The whole file is worthless unless it reproduces `env.run` exactly**, so `verify()` is the
entry point that matters: it plays the same two tapes both ways and compares final banks to the
dollar. Rule 6's both-sided check -- a fast path that is fast because it skipped the work is the
failure mode here, and it would look like a speedup.

    python fast_eval.py verify <package dir> [seed ...]
    python fast_eval.py bench  <package dir> [seed]
"""
import copy
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from kaggle_environments import make                      # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7 -- run with .venv/Scripts/python.exe")

EPISODE_STEPS = 720


def load_tapes(package_dir):
    import json
    with open(os.path.join(package_dir, "actions.json"), encoding="utf-8") as fh:
        return json.load(fh)


PASS_ACTION = {'farmer': ['PASS'], 'hands': [], 'market': []}


def play_fast(tape_left, tape_right, seed):
    """One episode, tape against tape, driving `interpreter()` with no agent in the loop.

    The step counter is ours to advance. `interpreter()` reads `obs.step` but never writes
    it -- the framework does, in `__loop_through_interpreter`:
        new_state[0].observation.step = 0 if self.done else len(self.steps)
    Skip that and the engine reprocesses turn 0 forever, the reward (assigned only at
    `step >= episodeSteps - 2`) never fires, and every episode scores $0. Which is what the
    first version of this function did.
    """
    env = make('kaggriculture',
               configuration={'episodeSteps': EPISODE_STEPS, 'seed': int(seed)})
    env.reset(2)
    state = env.state
    tapes = (tape_left, tape_right)
    for step in range(EPISODE_STEPS - 1):
        state[0].observation.step = step
        for i in (0, 1):
            tape = tapes[i]
            state[i].action = (copy.deepcopy(tape[step]) if step < len(tape)
                               else copy.deepcopy(PASS_ACTION))
        kg.interpreter(state, env)
        if env.done:
            break
    return float(state[0].reward or 0), float(state[1].reward or 0)


#: `__file__` is not always defined for an agent loaded by kaggle_environments -- the
#: package's own main.py carries the same fallback, and without it this control arm
#: raises at step 1 and both seats score zero. Which is what happened, and the first
#: version of verify() below reported that agreement as a match.
_REPLAY_SOURCE = """import json, os
def _dir():
    name = globals().get('__file__') or _dir.__code__.co_filename
    return os.path.dirname(os.path.abspath(name))
_T = json.load(open(os.path.join(_dir(), 'actions.json'), encoding='utf-8'))[%d]
_PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def agent(observation, configuration=None):
    step = int(observation['step'])
    return _T[step] if step < len(_T) else _PASS
"""


def _replay_agent_source(tape_index):
    """A minimal agent file that replays one tape verbatim -- the env.run control arm."""
    return _REPLAY_SOURCE % tape_index


def play_env_run(package_dir, left_index, right_index, seed, scratch):
    """The same two tapes through `env.run`, as plain replay agents."""
    import shutil
    paths = []
    for slot, index in (("L", left_index), ("R", right_index)):
        out = os.path.join(scratch, "replay_%s" % slot)
        os.makedirs(out, exist_ok=True)
        shutil.copy2(os.path.join(package_dir, "actions.json"),
                     os.path.join(out, "actions.json"))
        with open(os.path.join(out, "main.py"), "w", encoding="utf-8", newline="") as fh:
            fh.write(_replay_agent_source(index))
        paths.append(os.path.join(out, "main.py"))

    env = make("kaggriculture",
               configuration={"episodeSteps": EPISODE_STEPS, "seed": int(seed)})
    env.reset(2)
    env.run(paths)
    return float(env.state[0].reward or 0), float(env.state[1].reward or 0)


#: A tape-vs-tape episode that scores below this did not really play. The presubmit gate
#: uses the same floor, and every healthy episode this project has measured banks far
#: above it.
PLAUSIBLE_BANK = 25_000


def verify(package_dir, seeds, scratch):
    """Play the same tapes both ways and compare, against an absolute floor as well.

    Agreement between the two arms is NOT sufficient and the first version of this
    function proved it: the control agent raised at step 1 because `__file__` was not
    defined, both arms returned $0, and it printed 'match'. Two arms that both did
    nothing agree perfectly. So a plausibility floor is checked first, and only then
    does agreement mean anything.
    """
    tapes = load_tapes(package_dir)
    print('package: %s  (%d tapes)' % (package_dir, len(tapes)))
    print()
    print('%-8s%-10s%14s%14s%14s%14s%10s'
          % ('seed', 'tapes', 'fast L', 'run L', 'fast R', 'run R', 'verdict'))
    allok = True
    for seed in seeds:
        for li, ri in ((0, 0), (0, 5)):
            fl, fr = play_fast(tapes[li], tapes[ri], seed)
            rl, rr = play_env_run(package_dir, li, ri, seed, scratch)
            agree = abs(fl - rl) < 0.5 and abs(fr - rr) < 0.5
            played = min(fl, fr, rl, rr) >= PLAUSIBLE_BANK
            verdict = 'match' if (agree and played) else (
                'DEAD' if not played else 'DIFFER')
            allok = allok and agree and played
            print('%-8d%-10s%14s%14s%14s%14s%10s'
                  % (seed, '%d vs %d' % (li, ri), format(fl, ',.0f'), format(rl, ',.0f'),
                     format(fr, ',.0f'), format(rr, ',.0f'), verdict))
    print()
    if allok:
        print('the fast path reproduces env.run exactly -- safe to search with')
    else:
        print('*** DO NOT SEARCH WITH THIS. DEAD means an episode scored under $%s and'
              % format(PLAUSIBLE_BANK, ',d'))
        print('    therefore never really played -- agreement between two dead arms is not')
        print('    evidence. DIFFER means the fast path is a different computation.')
    return 0 if allok else 1


def bench(package_dir, seed, scratch):
    tapes = load_tapes(package_dir)
    t0 = time.perf_counter()
    play_fast(tapes[0], tapes[5], seed)
    fast = time.perf_counter() - t0
    t0 = time.perf_counter()
    play_env_run(package_dir, 0, 5, seed, scratch)
    slow = time.perf_counter() - t0
    print("fast path : %6.2f s/episode  (%5.2f ms/step)" % (fast, fast * 1000 / EPISODE_STEPS))
    print("env.run   : %6.2f s/episode  (%5.2f ms/step)" % (slow, slow * 1000 / EPISODE_STEPS))
    print("speedup   : %6.1fx" % (slow / max(fast, 1e-9)))
    return 0


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    mode, package_dir = sys.argv[1], sys.argv[2]
    seeds = [int(s) for s in sys.argv[3:]] or [4000, 4001]
    scratch = os.path.join(REPO, "build", "_fast_eval_scratch")
    os.makedirs(scratch, exist_ok=True)
    if mode == "verify":
        return verify(package_dir, seeds, scratch)
    if mode == "bench":
        return bench(package_dir, seeds[0], scratch)
    raise SystemExit("mode must be verify or bench")


if __name__ == "__main__":
    raise SystemExit(main())
