#!/usr/bin/env python3
"""Run the island GA with our direct-`interpreter()` evaluator injected.

Uses the library's documented executor-agnostic seams (`compiler`, `pool_factory`,
`eval_stream`), so `scratch/ext/kaggliculture-island-ga/` stays pristine and can be
re-pulled or updated without carrying local edits.

Correctness first: `ga_fast_eval.verify()` runs before any search starts and refuses to
continue unless the fast path reproduces the engine wrapper's bank on every seed. A
search is thousands of episodes; discovering afterwards that they were all evaluated on
a subtly different world would waste the whole run (CLAUDE.md rule 6).

    ./.venv/Scripts/python.exe docs/research/ga_search_fast.py --hours 3 --out results/fast1

IMPORTANT (Windows): do NOT pipe this command's output into another process. Under
`spawn`, every worker re-imports `kaggle_environments`, which prints a large banner; with
a dozen workers filling a pipe the whole search deadlocks with the workers idle. This
cost 37 minutes of a wall-clock budget on 2026-08-27. Redirect to a file instead.
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GA_DIR = os.path.join(REPO, "scratch", "ext", "kaggliculture-island-ga")
for _p in (HERE, REPO, GA_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ga_fast_eval                                            # noqa: E402
import ga_margin_eval                                          # noqa: E402
from islandga.compiler import compile_spec                     # noqa: E402
from islandga.search import SearchConfig, run_search           # noqa: E402


def compiler_seam(genome):
    """The bundled reference executor has valves, so keep the reference profile.

    The library warns that a re-emission ladder under a valve-less executor
    double-buys; we run its executor unchanged, so `reference` is the correct profile.
    """
    return compile_spec(genome, profile="reference")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hours", type=float, default=3.0)
    parser.add_argument("--out", default=os.path.join(GA_DIR, "results", "fast1"))
    parser.add_argument("--config", default=os.path.join(GA_DIR, "config.example.json"))
    parser.add_argument("--pool-file", default=os.path.join(GA_DIR, "results", "pool.json"))
    parser.add_argument("--skip-verify", action="store_true",
                        help="skip the correctness gate (do not use for a real run)")
    parser.add_argument("--objective", choices=("bank", "margin"), default="margin",
                        help="`bank` = the library default (cash vs an idle opponent); "
                             "`margin` = our bank minus a real opponent's, which is what "
                             "the Elo-like rating actually pays for. Default margin.")
    args = parser.parse_args()

    module = ga_margin_eval if args.objective == "margin" else ga_fast_eval
    if not args.skip_verify:
        print("=== correctness gate: fast path vs the engine wrapper ===", flush=True)
        ga_fast_eval.verify()
        if args.objective == "margin":
            print(flush=True)
            ga_margin_eval.verify()
        print(flush=True)
    print(f"=== objective: {args.objective} ===", flush=True)

    cfg = SearchConfig.load(args.config)
    cfg.hours = args.hours
    cfg.pool_file = args.pool_file
    print(f"=== search: {args.hours}h  out={args.out} ===", flush=True)
    print(f"    species={cfg.species} pop={cfg.pop} seeds={cfg.seeds} "
          f"confirm={cfg.confirm_seeds}", flush=True)

    metrics = run_search(cfg, args.out,
                         compiler=compiler_seam,
                         pool_factory=module.pool_factory,
                         eval_stream=module.eval_stream)
    print("\n=== QUOTE THIS ===", flush=True)
    for key in ("best_gid", "screen_mean", "confirm_mean", "winners_curse_gap",
                "gen1_best", "improvement_vs_gen1", "generations", "games",
                "wall_hours", "island_final_bests", "restarts"):
        if key in metrics:
            print(f"  {key:22s} {metrics[key]}")


if __name__ == "__main__":
    main()
