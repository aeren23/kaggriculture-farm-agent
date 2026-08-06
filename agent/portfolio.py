"""Layer A: economic portfolio decisions.

Runs once per day plus cheap event triggers; must be a pure function of
state so Phase 6's planner can replay it inside rollouts
(`docs/architecture/agent-design.md` section 2.1). Owns target asset counts,
land timing, hire count, the melon posture table (section 1.8), and the
endgame liquidation rules (section 2.5). Populated in Phase 4 of
`docs/project_plan.md`.
"""
