"""Layer B: defensive action guards.

Owns every precondition check in `docs/architecture/agent-design.md` section
2.2's guard table (tile emptiness, seed/inventory availability, shed
capacity, market order limits, ...). Every rejected action increments a
named counter via `agent.telemetry` so silent no-ops are visible instead of
burning a turn unnoticed. Populated in Phase 2 of `docs/project_plan.md`.
"""
