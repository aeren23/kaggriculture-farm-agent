"""Raw observation parsing and engine-format state reconstruction.

The only module allowed to touch a raw `obs` dict (CLAUDE.md development
rule 2) — everything downstream consumes the parsed state it produces.
Also responsible for building an engine-format state that the real
`interpreter()` can be stepped on directly, which is what makes Phase 6's
rollout planner cheap (`docs/architecture/agent-design.md` section 2.3).
Populated in Phase 2 of `docs/project_plan.md`.
"""
