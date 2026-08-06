"""Layer C: rollout planning (v2).

Enumerates candidate day-intents and scores each by rolling forward through
the real `interpreter()` on copied, engine-format state
(`docs/architecture/agent-design.md` section 2.3). Sized to the *measured*
Kaggle hardware budget from Phase 5's canary submission, not the assumed
one. Populated in Phase 6 of `docs/project_plan.md`.
"""
