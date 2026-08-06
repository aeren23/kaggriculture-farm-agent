"""Kaggriculture agent package.

Module layout and dependency direction are fixed in
`docs/architecture/agent-design.md` section 2.6:

    main.py -> planner -> portfolio -> routing -> actions -> market -> state -> constants

`telemetry` is importable from anywhere. No cycles.
"""
