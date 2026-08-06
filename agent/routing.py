"""Layer B: per-unit routing and the priority-ordered decision loop.

Implements the feed -> water -> care -> harvest -> deliver -> plant/build ->
dig weeds -> pass loop from `docs/architecture/agent-design.md` section 2.2,
where loss-avoidance strictly outranks value capture. Also owns the day
0-10 opening build order (section 6.5 / Open Question 1). Populated in
Phase 3 of `docs/project_plan.md`.
"""
