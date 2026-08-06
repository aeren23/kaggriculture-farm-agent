"""Price function replica, sell sizing, and opponent volume reconstruction.

Mirrors the engine's `price(inv) = base + sign * amp * f(|inv - I0|)` and
provides marginal/cumulative revenue lookups and per-product sell-batch
sizing (`docs/architecture/agent-design.md` section 1.3). Also derives the
opponent's per-item market volume from public state alone (section 2.3).
Populated in Phase 2 of `docs/project_plan.md`.
"""
