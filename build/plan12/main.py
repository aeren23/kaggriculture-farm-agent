"""Load this agent's local settings and construct its farming policy."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

def _source_directory():
    filename = globals().get("__file__") or _source_directory.__code__.co_filename
    return Path(filename).resolve().parent

_root = _source_directory()
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))
with (_root / "settings.json").open(encoding="utf-8") as _stream:
    _settings = json.load(_stream)
_name = "_notebook_policy_" + hashlib.sha256(str(_root).encode()).hexdigest()[:16]
_spec = importlib.util.spec_from_file_location(_name, _root / "policy.py")
_policy = importlib.util.module_from_spec(_spec)
sys.modules[_name] = _policy
_spec.loader.exec_module(_policy)
_candidate = getattr(_policy, "build_agent")(_settings)
if not callable(_candidate):
    raise TypeError("The policy factory must return a callable agent")

def agent(observation, configuration=None):
    return _candidate(observation, configuration)

agent.telemetry = getattr(_candidate, "telemetry", {})


# ---------------------------------------------------------------------------
# Tape pin -- appended by tools/candidates/force_plan.py. The recorded tapes in
# actions.json are untouched; only the day-6 selection is overridden.
# ---------------------------------------------------------------------------
_FP_BASE_ENTRY = agent
_FP_PLAN = 12


class _FpPlans(dict):
    """A SHOP_PLANS that answers every draw with the pinned tape."""

    def get(self, key, default=None):
        return _FP_PLAN


def _fp_install():
    import sys as _sys

    target = None
    candidate = globals().get("_candidate")
    if candidate is not None:
        target = _sys.modules.get(getattr(candidate, "__module__", ""))
    if target is None or not hasattr(target, "SHOP_PLANS"):
        target = None
        for mod in list(_sys.modules.values()):
            if mod is not None and hasattr(mod, "SHOP_PLANS") and hasattr(mod, "ROUTE_STEP"):
                target = mod
    if target is None:
        raise RuntimeError("force_plan: no loaded module defines SHOP_PLANS")

    tapes = getattr(getattr(target, "_POLICY", None), "tapes", None)
    if tapes is None:
        tapes = getattr(target, "_INLINE_TAPES", None)
    if tapes is not None and not (0 <= _FP_PLAN < len(tapes)):
        raise RuntimeError("force_plan: plan %d out of range (package has %d tapes)"
                           % (_FP_PLAN, len(tapes)))

    target.SHOP_PLANS = _FpPlans(target.SHOP_PLANS)
    return True


_FP_INSTALLED = _fp_install()


def _fp_entry(obs, configuration=None):
    """The submitted entry point: the package, with its tape choice pinned."""
    try:
        return _FP_BASE_ENTRY(obs)
    except TypeError:
        return _FP_BASE_ENTRY(obs, configuration)
