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
# V219 gate relaxation -- appended by tools/candidates/v219_gate_relax.py.
# Rebinds the router's own eligibility test with looser thresholds. Nothing in
# actions.json is touched.
# ---------------------------------------------------------------------------
_GR_BASE_ENTRY = agent

_GR_MIN_SHOPS = 1
_GR_MIN_TOMATO = 70
_GR_MIN_MONEY = 12000

#: the two gate lines this stands in for. If either has moved, the rebind would be
#: measuring the unpatched package while claiming to measure a relaxed one.
_GR_MARKERS = (
    "if farm['money'] < 12000 or obs['market']['prices']['TOMATO'] < 70:",
    "if sum(s in ('PIZZA_SHOP','FARMERS_MARKET') for s in obs['town']['unlocked_shops']) < 3:",
)
_GR_SHOPS = ('PIZZA_SHOP', 'FARMERS_MARKET')


def _gr_install():
    """Rebind `_v219_qualifies` in THIS package's router module.

    Resolving it by scanning `sys.modules` for the first module that defines the symbol is
    wrong and fails silently. Both seats load a copy of the package, each building its own
    router instance (`policy.build_agent` names them `<policy>_router_<n>`), so the scan can
    patch the opponent's router and leave ours untouched -- measured 2026-09-12: the same
    build fired when loaded as a callable and did not fire when loaded by file path, which
    reads exactly like "the change had no effect".

    `main.py` binds `_candidate` to the router module's own `agent`, so its `__module__` names
    our instance exactly. The scan is kept only as a fallback for a package shaped differently.
    """
    import inspect
    import sys as _sys

    target = None
    candidate = globals().get("_candidate")
    if candidate is not None:
        target = _sys.modules.get(getattr(candidate, "__module__", ""))
    if target is None or not hasattr(target, "_v219_qualifies"):
        target = None
        for mod in list(_sys.modules.values()):
            if mod is None:
                continue
            if hasattr(mod, "_v219_qualifies") and hasattr(mod, "_v219_native_day"):
                target = mod
    if target is None:
        raise RuntimeError("v219_gate_relax: no loaded module defines _v219_qualifies")

    source = inspect.getsource(target._v219_qualifies)
    for marker in _GR_MARKERS:
        if marker not in source:
            raise RuntimeError(
                "v219_gate_relax: the gate being rewritten has moved: %r" % (marker,))

    native_day = target._v219_native_day

    def _gr_qualifies(obs, native):
        farm = obs['farms'][obs['player']]
        if len(farm['tiles']) != 10 or set(farm['unlocked_quadrants']) != {'NW', 'NE', 'SW'}:
            return False
        if farm['money'] < _GR_MIN_MONEY or obs['market']['prices']['TOMATO'] < _GR_MIN_TOMATO:
            return False
        if sum(s in _GR_SHOPS for s in obs['town']['unlocked_shops']) < _GR_MIN_SHOPS:
            return False
        if any(farm['tiles'][y][x] != 'LOCKED' for y in (5, 6) for x in range(5, 10)):
            return False
        if obs['private']['seeds'].get('TOMATO', 0) or obs['private']['shed'].get('TOMATO', 0):
            return False
        if any(isinstance(t, dict) and t.get('crop') == 'TOMATO'
               for row in farm['tiles'] for t in row):
            return False
        # unchanged: never take over a native tomato or land obligation
        for day in range(18, 30):
            for a in native_day(native, day):
                if any(o and o[0] == 'BUY_LAND' for o in a.get('market', [])):
                    return False
                if any(c == ['PLANT', 'TOMATO'] for c in [a.get('farmer')] + a.get('hands', [])):
                    return False
        return True

    target._v219_qualifies = _gr_qualifies
    return True


_GR_INSTALLED = _gr_install()


def _gr_entry(obs, configuration=None):
    """The submitted entry point: the package, with its SE gate relaxed."""
    try:
        return _GR_BASE_ENTRY(obs)
    except TypeError:
        return _GR_BASE_ENTRY(obs, configuration)
